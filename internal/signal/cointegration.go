package signal

import (
	"math"
	"sort"
)

// Cointegration is a realtime diagnostic for one pair, computed from the same
// cached 4H bars used by the signal state machine.
//
// ResidTStat is a t-statistic from a one-lag AR(1) fit on the residual
// (r_t = c + phi*r_{t-1}), i.e. (phi-1)/se(phi). It is NOT an augmented
// Dickey-Fuller statistic: it has no lagged difference terms, no trend term and
// no lag selection, so the Dickey-Fuller critical values do not apply to it.
// Treat it as an ordinal turbulence score only.
type Cointegration struct {
	Pair       string  `json:"pair"`
	From       int64   `json:"from"`
	To         int64   `json:"to"`
	Bars       int     `json:"bars"`
	Beta       float64 `json:"hedge_beta"`
	Alpha      float64 `json:"alpha"`
	Residual   float64 `json:"residual"`
	Z          float64 `json:"z"`
	Corr       float64 `json:"correlation"`
	AR1        float64 `json:"ar1"`
	HalfLife   float64 `json:"half_life_bars"`
	ResidTStat float64 `json:"resid_tstat"`
	// Deprecated: retained so existing dashboards keep rendering. Use
	// ResidTStat; the name "adf" claimed a rigor this estimator does not have.
	ADFStat float64 `json:"adf_stat"`
	Reason  string  `json:"reason,omitempty"`
}

// Diagnose computes rolling OLS/cointegration diagnostics for one pair.
func Diagnose(cfg PairConfig, barsA, barsB []Bar) Cointegration {
	out := Cointegration{Pair: cfg.ID, Reason: "insufficient data"}
	if len(barsA) == 0 || len(barsB) == 0 {
		return out
	}
	byT := make(map[int64]float64, len(barsB))
	for _, b := range barsB {
		if b.Ask > 0 {
			byT[b.T] = b.Ask
		}
	}
	type aligned struct {
		t    int64
		a, b float64
	}
	var rows []aligned
	for _, a := range barsA {
		if a.Ask <= 0 {
			continue
		}
		if b, ok := byT[a.T]; ok {
			rows = append(rows, aligned{t: a.T, a: a.Ask, b: b})
		}
	}
	sort.Slice(rows, func(i, j int) bool { return rows[i].t < rows[j].t })
	if len(rows) < cfg.Lookback+2 {
		return out
	}

	la := make([]float64, len(rows))
	lb := make([]float64, len(rows))
	for i, r := range rows {
		la[i], lb[i] = math.Log(r.a), math.Log(r.b)
	}
	from := rows[len(rows)-cfg.Lookback]
	to := rows[len(rows)-1]

	windowA := la[len(la)-cfg.Lookback:]
	windowB := lb[len(lb)-cfg.Lookback:]
	ma, mb := mean(windowA), mean(windowB)
	covAB, varB, varA := 0.0, 0.0, 0.0
	for i := range windowA {
		da, db := windowA[i]-ma, windowB[i]-mb
		covAB += da * db
		varA += da * da
		varB += db * db
	}
	if varB == 0 || varA == 0 {
		out.Reason = "zero variance"
		return out
	}
	beta := covAB / varB
	if beta <= 0 {
		out.Reason = "no positive hedge ratio"
		return out
	}
	alpha := ma - beta*mb
	residual := la[len(la)-1] - (alpha + beta*lb[len(lb)-1])
	out.Beta, out.Alpha, out.Residual = beta, alpha, residual
	out.From, out.To, out.Bars = from.t, to.t, len(rows)
	out.Corr = covAB / math.Sqrt(varA*varB)

	// Residual history for AR(1)/ADF and z-score.
	res := make([]float64, 0, cfg.Lookback)
	for i := len(rows) - cfg.Lookback; i < len(rows); i++ {
		// Recompute a trailing regression for each point; this is small (<=90 bars).
		lo := i - cfg.Lookback + 1
		if lo < 0 {
			lo = 0
		}
		wa, wb := la[lo:i+1], lb[lo:i+1]
		ma2, mb2 := mean(wa), mean(wb)
		c, v := 0.0, 0.0
		for j := range wa {
			c += (wa[j] - ma2) * (wb[j] - mb2)
			d := wb[j] - mb2
			v += d * d
		}
		if v == 0 {
			continue
		}
		b2 := c / v
		if b2 <= 0 {
			continue
		}
		res = append(res, la[i]-(ma2-b2*mb2+b2*lb[i]))
	}
	if len(res) < 3 {
		out.Reason = "insufficient residual history"
		return out
	}
	avg := mean(res)
	sd := stddev(res, avg)
	if sd > 0 {
		out.Z = (residual - avg) / sd
	}

	// AR(1) on residual: r_t = c + ar1 * r_{t-1}.
	x := res[:len(res)-1]
	y := res[1:]
	mx, my := mean(x), mean(y)
	cov, varX := 0.0, 0.0
	for i := range x {
		cov += (x[i] - mx) * (y[i] - my)
		d := x[i] - mx
		varX += d * d
	}
	if varX > 0 {
		ar1 := cov / varX
		out.AR1 = ar1
		if ar1 > 0 && ar1 < 1 {
			out.HalfLife = -math.Log(2) / math.Log(ar1)
		}
		varRes := 0.0
		for i := range x {
			pred := my + ar1*(x[i]-mx)
			varRes += (y[i] - pred) * (y[i] - pred)
		}
		se := math.Sqrt((varRes / float64(len(x)-2)) / varX)
		if se > 0 {
			tstat := (ar1 - 1) / se
			out.ResidTStat = tstat
			out.ADFStat = tstat // deprecated alias
		}
	}
	out.Reason = ""
	return out
}

// DiagnoseAll returns diagnostics for all configured pairs.
func DiagnoseAll(bars map[string][]Bar) []Cointegration {
	out := make([]Cointegration, 0, len(Configs))
	for _, cfg := range Configs {
		out = append(out, Diagnose(cfg, bars[cfg.Num], bars[cfg.Den]))
	}
	return out
}
