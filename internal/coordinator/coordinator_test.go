package coordinator

import (
	"io"
	"log/slog"
	"testing"
	"time"

	"metals-collector/internal/binance"
	"metals-collector/internal/config"
	"metals-collector/internal/model"
	"metals-collector/internal/ops"
)

func quietLogger() *slog.Logger {
	return slog.New(slog.NewTextHandler(io.Discard, nil))
}

// A leg whose exchange timestamp is well behind the cycle boundary must be
// dropped at ingest. Downstream spread joins on ts_sec, so publishing a stale
// second would silently corrupt every pair that uses this symbol.
func TestPublishDropsStaleLegs(t *testing.T) {
	fresh := int64(1_700_000_000_000)
	stale := fresh - 30_000 // 30 s behind, far past SKEW_MAX_MS
	ts := time.UnixMilli(fresh).UTC().Truncate(time.Second)

	results := []*binance.BookTicker{
		{Symbol: "XAUUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: fresh},
		{Symbol: "XAGUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: stale},
	}
	doneAt := []time.Time{ts, ts}
	cfg := &config.Config{Symbols: []string{"XAUUSDT", "XAGUSDT"}, SkewMaxMS: 250}
	out := make(chan model.Row, 8)
	c := New(cfg, nil, out, ops.NewRegistry(), quietLogger())

	c.publish(results, []error{nil, nil}, doneAt, ts)

	close(out)
	var got []string
	for row := range out {
		got = append(got, row.Symbol)
	}
	if len(got) != 1 || got[0] != "XAUUSDT" {
		t.Fatalf("published %v, want [XAUUSDT]", got)
	}
}

// SKEW_MAX_MS=0 disables enforcement: stale legs are counted in
// stale_ticks_total but still published, so no data is deleted while the
// drop threshold is being calibrated. Zero means "observe only" per the
// config validation, which rejects only negative values.
func TestPublishZeroSkewDisablesGate(t *testing.T) {
	fresh := int64(1_700_000_000_000)
	ts := time.UnixMilli(fresh).UTC().Truncate(time.Second)
	results := []*binance.BookTicker{
		{Symbol: "XAUUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: fresh - 60_000},
	}
	cfg := &config.Config{Symbols: []string{"XAUUSDT"}, SkewMaxMS: 0}
	out := make(chan model.Row, 4)
	reg := ops.NewRegistry()
	c := New(cfg, nil, out, reg, quietLogger())

	c.publish(results, []error{nil}, []time.Time{ts}, ts)

	close(out)
	if n := count(out); n != 1 {
		t.Fatalf("published %d rows with the gate disabled, want 1", n)
	}
	if got := reg.Counter("stale_ticks_total", map[string]string{"symbol": "XAUUSDT"}).Get(); got != 1 {
		t.Fatalf("stale_ticks_total = %d, want 1 (observe-only counting)", got)
	}
}

// A positive SKEW_MAX_MS still drops legs past the limit: with the gate
// enabled the stale leg is counted and removed, the fresh leg is kept.
func TestPublishEnabledGateDropsAndCounts(t *testing.T) {
	fresh := int64(1_700_000_000_000)
	ts := time.UnixMilli(fresh).UTC().Truncate(time.Second)
	results := []*binance.BookTicker{
		{Symbol: "XAUUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: fresh},
		{Symbol: "XPTUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: fresh - 60_000},
	}
	cfg := &config.Config{Symbols: []string{"XAUUSDT", "XPTUSDT"}, SkewMaxMS: 5000}
	out := make(chan model.Row, 8)
	reg := ops.NewRegistry()
	c := New(cfg, nil, out, reg, quietLogger())

	c.publish(results, []error{nil, nil}, []time.Time{ts, ts}, ts)

	close(out)
	var got []string
	for row := range out {
		got = append(got, row.Symbol)
	}
	if len(got) != 1 || got[0] != "XAUUSDT" {
		t.Fatalf("published %v, want [XAUUSDT]", got)
	}
	if n := reg.Counter("stale_ticks_total", map[string]string{"symbol": "XPTUSDT"}).Get(); n != 1 {
		t.Fatalf("stale_ticks_total{XPTUSDT} = %d, want 1", n)
	}
}

// A ban in any leg drops the whole cycle: a partial set would silently delete
// that second for every pair that uses the missing symbol.
func TestPublishBanDropsWholeCycle(t *testing.T) {
	fresh := int64(1_700_000_000_000)
	ts := time.UnixMilli(fresh).UTC().Truncate(time.Second)
	results := []*binance.BookTicker{
		{Symbol: "XAUUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: fresh},
		{Symbol: "XAGUSDT", BidPrice: "1", BidQty: "1", AskPrice: "1", AskQty: "1", TimeMS: fresh},
	}
	errs := []error{nil, &binance.APIError{Kind: binance.KindBan, Symbol: "XAGUSDT"}}
	cfg := &config.Config{Symbols: []string{"XAUUSDT", "XAGUSDT"}, SkewMaxMS: 250}
	out := make(chan model.Row, 4)
	c := New(cfg, nil, out, ops.NewRegistry(), quietLogger())

	c.publish(results, errs, []time.Time{ts, ts}, ts)

	close(out)
	if n := count(out); n != 0 {
		t.Fatalf("published %d rows on a banned cycle, want 0", n)
	}
}

func count(ch chan model.Row) int {
	n := 0
	for range ch {
		n++
	}
	return n
}
