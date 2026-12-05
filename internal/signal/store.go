package signal

import (
	"context"
	"fmt"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// barsSQL resamples collected 1 Hz rows into closed 4H ask buckets.
//
// The upper bound excludes the currently forming bucket. Including it made the
// newest bar's "close" a mid-bucket snapshot (the max ts_sec seen so far), so
// the z-score and any entry decision moved within the 4H window and could
// flicker in and out on partial data. Only completed buckets are tradable.
const barsSQL = `
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS t,
       symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1]::double precision AS ask
FROM book_l1
WHERE symbol = ANY($1) AND ts_sec >= $2
  AND ts_sec < date_bin('4 hours', now(), to_timestamp(0))
GROUP BY 1, 2
ORDER BY 1
`

const barsWindowSQL = `
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS t,
       symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1]::double precision AS ask
FROM book_l1
WHERE symbol = ANY($1) AND ts_sec >= $2 AND ts_sec < $3
GROUP BY 1, 2
ORDER BY 1
`

// IncrementalOverlap re-fetches this much history on every refresh so the
// still-forming bucket (and any late rows) converge instead of freezing.
const IncrementalOverlap = 8 * time.Hour

// scanBars decodes one bars query result.
func scanBars(rows interface {
	Next() bool
	Scan(dest ...any) error
	Err() error
	Close()
}, symbols []string) (map[string][]Bar, error) {
	defer rows.Close()
	out := make(map[string][]Bar, len(symbols))
	for _, s := range symbols {
		out[s] = []Bar{}
	}
	for rows.Next() {
		var t int64
		var symbol string
		var ask float64
		if err := rows.Scan(&t, &symbol, &ask); err != nil {
			return nil, err
		}
		if _, ok := out[symbol]; !ok {
			continue
		}
		out[symbol] = append(out[symbol], Bar{T: t, Ask: ask})
	}
	return out, rows.Err()
}

// FetchBars resamples the collected 1 Hz rows into 4H ask closes (full load).
func FetchBars(ctx context.Context, pool *pgxpool.Pool, symbols []string, from time.Time) (map[string][]Bar, error) {
	ctx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()
	rows, err := pool.Query(ctx, barsSQL, symbols, from)
	if err != nil {
		return nil, fmt.Errorf("query bars: %w", err)
	}
	return scanBars(rows, symbols)
}

// FetchBarsWindow resamples a bounded window (incremental refresh path).
func FetchBarsWindow(ctx context.Context, pool *pgxpool.Pool, symbols []string, from, to time.Time) (map[string][]Bar, error) {
	ctx, cancel := context.WithTimeout(ctx, 10*time.Second)
	defer cancel()
	rows, err := pool.Query(ctx, barsWindowSQL, symbols, from, to)
	if err != nil {
		return nil, fmt.Errorf("query bars window: %w", err)
	}
	return scanBars(rows, symbols)
}

// MergeBars folds an incremental window into the cached set: buckets present
// in src overwrite dst, new buckets are appended, then everything older than
// cutoff is dropped. It keeps each symbol sorted by bucket start.
func MergeBars(dst, src map[string][]Bar, cutoff time.Time) map[string][]Bar {
	cut := cutoff.Unix()
	out := make(map[string][]Bar, len(dst))
	for symbol, bars := range dst {
		byT := make(map[int64]float64, len(bars))
		for _, b := range bars {
			byT[b.T] = b.Ask
		}
		for _, b := range src[symbol] {
			byT[b.T] = b.Ask
		}
		merged := make([]Bar, 0, len(byT))
		for t, ask := range byT {
			if t >= cut {
				merged = append(merged, Bar{T: t, Ask: ask})
			}
		}
		sortBars(merged)
		out[symbol] = merged
	}
	for symbol := range src {
		if _, ok := out[symbol]; !ok {
			merged := make([]Bar, 0, len(src[symbol]))
			for _, b := range src[symbol] {
				if b.T >= cut {
					merged = append(merged, b)
				}
			}
			sortBars(merged)
			out[symbol] = merged
		}
	}
	return out
}

func sortBars(bars []Bar) {
	for i := 1; i < len(bars); i++ {
		for j := i; j > 0 && bars[j-1].T > bars[j].T; j-- {
			bars[j-1], bars[j] = bars[j], bars[j-1]
		}
	}
}
