package spread

import (
	"context"
	"encoding/json"
	"net/http"
	"testing"
	"time"
)

type fixtureQuote struct {
	ts   int64
	askA float64
	askB float64
}

// fixtureStore derives extremes from a fixed in-memory dataset using the same
// ask/ask and earliest-tie-break rules as the SQL query. It makes the nested-
// window invariants testable without a database or a live collector.
type fixtureStore struct {
	fakeStore
	quotes []fixtureQuote
}

func (f *fixtureStore) Extremes(_ context.Context, _ Pair, _ Preset, from, to time.Time) (int64, *Point, *Point, error) {
	lo, hi := from.Unix(), to.Unix()
	var minP, maxP *Point
	var n int64
	for _, q := range f.quotes {
		if q.ts < lo || q.ts >= hi {
			continue
		}
		ratio := q.askA / q.askB
		n++
		p := &Point{T: q.ts, N: 1, Ratio: ratio, AskA: q.askA, AskB: q.askB}
		if minP == nil || ratio < minP.Ratio || (ratio == minP.Ratio && p.T < minP.T) {
			minP = p
		}
		if maxP == nil || ratio > maxP.Ratio || (ratio == maxP.Ratio && p.T < maxP.T) {
			maxP = p
		}
	}
	return n, minP, maxP, nil
}

func TestNestedWindowsAreConsistent(t *testing.T) {
	now := time.Date(2026, 11, 28, 12, 0, 0, 0, time.UTC)
	const (
		minLongTS = 1795860000 // now - 2h, ratio 80
		maxLongTS = 1795861800 // now - 90m, ratio 90
		min1hTS   = 1795865400 // now - 30m, ratio 82 (tie with now - 20m)
		tie1hTS   = 1795866000 // now - 20m, ratio 82
		max1hTS   = 1795866600 // now - 10m, ratio 85 (tie with now - 4m)
		tieMaxTS  = 1795866960 // now - 4m, ratio 85
	)
	store := &fixtureStore{quotes: []fixtureQuote{
		{ts: minLongTS, askA: 4000, askB: 50}, // 80
		{ts: maxLongTS, askA: 4500, askB: 50}, // 90
		{ts: min1hTS, askA: 4100, askB: 50},   // 82
		{ts: tie1hTS, askA: 4100, askB: 50},   // 82, later
		{ts: max1hTS, askA: 4250, askB: 50},   // 85
		{ts: tieMaxTS, askA: 4250, askB: 50},  // 85, later
	}}
	_, mux := newTestHandler(store, &now)

	order := []string{"1h", "8h", "1d", "7d", "45d"}
	var prev *ExtremesResponse
	for _, rangeID := range order {
		rec := request(t, mux, http.MethodGet,
			"/api/v1/spread/extremes/fresh?pair=XAU-XAG&range="+rangeID)
		if rec.Code != http.StatusOK {
			t.Fatalf("%s: %d %s", rangeID, rec.Code, rec.Body.String())
		}
		var got ExtremesResponse
		if err := json.Unmarshal(rec.Body.Bytes(), &got); err != nil {
			t.Fatalf("%s: %v", rangeID, err)
		}
		if got.Min == nil || got.Max == nil {
			t.Fatalf("%s: missing extremes", rangeID)
		}
		preset, err := ParsePreset(rangeID)
		if err != nil {
			t.Fatal(err)
		}
		from, to := now.Add(-preset.Window).Unix(), now.Unix()
		for _, p := range []*ExtremesPoint{got.Min, got.Max} {
			if p.TS < from || p.TS >= to {
				t.Errorf("%s: ts %d outside [%d,%d)", rangeID, p.TS, from, to)
			}
			if ratio := p.PriceA / p.PriceB; ratio != p.Ratio {
				t.Errorf("%s: ratio %v != price ratio %v", rangeID, p.Ratio, ratio)
			}
		}
		if prev != nil {
			if got.Min.Ratio > prev.Min.Ratio || got.Max.Ratio < prev.Max.Ratio ||
				got.RangePct < prev.RangePct || got.Points < prev.Points {
				t.Errorf("%s drifted vs previous window: %+v -> %+v", rangeID, prev, got)
			}
		}
		if rangeID == "1h" {
			if got.Min.TS != min1hTS || got.Max.TS != max1hTS {
				t.Errorf("1h tie-break: min=%d max=%d", got.Min.TS, got.Max.TS)
			}
		}
		copy := got
		prev = &copy
	}
}
