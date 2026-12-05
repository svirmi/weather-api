// Package signal computes per-pair states from collected 1 Hz L1 data.
// It is read-only and does not place orders or change the collector.
package signal

// PairConfig fixes the validated per-pair strategy parameters. Lookbacks are
// in 4H bars, matching the backtests.
type PairConfig struct {
	ID       string
	Num      string
	Den      string
	Lookback int
	EntryZ   float64
	ExitZ    float64
	StopZ    float64
}

// Configs is the v1 surface: exactly the pairs the collector stores.
var Configs = []PairConfig{
	{ID: "XPT-XPD", Num: "XPTUSDT", Den: "XPDUSDT", Lookback: 30, EntryZ: 2.2, ExitZ: 0, StopZ: 3.5},
	{ID: "XAU-XAG", Num: "XAUUSDT", Den: "XAGUSDT", Lookback: 60, EntryZ: 2.0, ExitZ: 0, StopZ: 3.5},
	{ID: "XAG-XPT", Num: "XAGUSDT", Den: "XPTUSDT", Lookback: 90, EntryZ: 2.2, ExitZ: 0, StopZ: 3.5},
	{ID: "OP-AVAX", Num: "OPUSDT", Den: "AVAXUSDT", Lookback: 90, EntryZ: 2.4, ExitZ: 0, StopZ: 3.5},
}

// Bar is one resampled 4H close (last ask in the bucket).
type Bar struct {
	T   int64
	Ask float64
}

// DefaultNotional is the standard per-trade size in USDT. Leg B is scaled by
// the hedge beta: notionalB = DefaultNotional * beta.
const DefaultNotional = 50.0

// Signal is the current state for one pair.
type Signal struct {
	Pair         string  `json:"pair"`
	State        string  `json:"state"`
	Position     int     `json:"position"`
	TS           int64   `json:"ts"`
	Z            float64 `json:"z"`
	HedgeBeta    float64 `json:"hedge_beta"`
	AskA         float64 `json:"ask_a"`
	AskB         float64 `json:"ask_b"`
	NotionalA    float64 `json:"notional_a"`
	NotionalB    float64 `json:"notional_b"`
	EntryZ       float64 `json:"entry_z"`
	ExitZ        float64 `json:"exit_z"`
	StopZ        float64 `json:"stop_z"`
	AdfStat      float64 `json:"adf_stat"`
	GuardBlocked bool    `json:"guard_blocked"`
	Reason       string  `json:"reason,omitempty"`
}

// Response is the /api/v1/signals payload.
type Response struct {
	AsOf    int64    `json:"as_of"`
	Symbols []string `json:"symbols"`
	Signals []Signal `json:"signals"`
	// Stale is true when the newest refresh failed and this payload is the last
	// good snapshot. It is explicit so a consumer can refuse to trade on it
	// instead of having to infer freshness from as_of against its own clock.
	Stale bool `json:"stale"`
	// DataAsOf is the timestamp of the newest successfully loaded snapshot.
	// AsOf is the time this response was assembled.
	DataAsOf int64 `json:"data_as_of"`
}
