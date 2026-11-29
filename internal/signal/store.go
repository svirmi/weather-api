package signal

import (
	"context"
	"fmt"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

const barsSQL = `
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS t,
       symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1]::double precision AS ask
FROM book_l1
WHERE symbol = ANY($1) AND ts_sec >= $2
GROUP BY 1, 2
ORDER BY 1
`

// FetchBars resamples the collected 1 Hz rows into 4H ask closes.
func FetchBars(ctx context.Context, pool *pgxpool.Pool, symbols []string, from time.Time) (map[string][]Bar, error) {
	ctx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()
	rows, err := pool.Query(ctx, barsSQL, symbols, from)
	if err != nil {
		return nil, fmt.Errorf("query bars: %w", err)
	}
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
