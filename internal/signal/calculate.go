package signal

import (
	"math"
	"sort"
)

func isFinite(v float64) bool {
	return !math.IsNaN(v) && !math.IsInf(v, 0)
}

func mean(xs []float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	s := 0.0
	for _, x := range xs {
		s += x
	}
	return s / float64(len(xs))
}

func stddev(xs []float64, avg float64) float64 {
	if len(xs) < 2 {
		return 0
	}
	s := 0.0
	for _, x := range xs {
		d := x - avg
		s += d * d
	}
	return math.Sqrt(s / float64(len(xs)-1))
}

// Calculate computes the current signal for one pair from aligned 4H bars.
// It mirrors the validated backtest: rolling OLS residual of log(A) on log(B),
// z-score of that residual, crossing-back entries, zero-cross exits, ±stop.
func Calculate(cfg PairConfig, barsA, barsB []Bar) Signal {
	sig := Signal{
		Pair:   cfg.ID,
		State:  "FLAT",
		Reason: "insufficient data",
		EntryZ: cfg.EntryZ,
		ExitZ:  cfg.ExitZ,
		StopZ:  cfg.StopZ,
	}
	if len(barsA) == 0 || len(barsB) == 0 {
		return sig
	}

	byT := make(map[int64]float64, len(barsB))
	for _, b := range barsB {
		if b.Ask > 0 {
			byT[b.T] = b.Ask
		}
	}
	type aligned struct {
		t, askA, askB float64
	}
	var series []aligned
	for _, a := range barsA {
		if a.Ask <= 0 {
			continue
		}
		if b, ok := byT[a.T]; ok {
			series = append(series, aligned{t: float64(a.T), askA: a.Ask, askB: b})
		}
	}
	sort.Slice(series, func(i, j int) bool { return series[i].t < series[j].t })
	if len(series) < 2*cfg.Lookback {
		return sig
	}

	logA := make([]float64, len(series))
	logB := make([]float64, len(series))
	for i, p := range series {
		logA[i] = math.Log(p.askA)
		logB[i] = math.Log(p.askB)
	}

	// Step 1: rolling OLS residual of log(A) on log(B). Invalid windows stay
	// NaN so they never contaminate a later z-window (no sentinel zeros).
	resid := make([]float64, len(series))
	betaAt := make([]float64, len(series))
	for i := range resid {
		resid[i] = math.NaN()
		betaAt[i] = math.NaN()
	}
	for i := cfg.Lookback - 1; i < len(series); i++ {
		lo := i - cfg.Lookback + 1
		wa := logA[lo : i+1]
		wb := logB[lo : i+1]
		ma, mb := mean(wa), mean(wb)
		cov, varB := 0.0, 0.0
		for j := range wa {
			cov += (wa[j] - ma) * (wb[j] - mb)
			d := wb[j] - mb
			varB += d * d
		}
		if varB == 0 {
			continue
		}
		beta := cov / varB
		if beta <= 0 {
			continue // no usable positive hedge for this window
		}
		alpha := ma - beta*mb
		resid[i] = logA[i] - (alpha + beta*logB[i])
		betaAt[i] = beta
	}

	// Step 2: z-score of the residual over the same rolling window.
	type point struct {
		idx                    int
		t, z, beta, askA, askB float64
	}
	var zseries []point
	for i := 2*cfg.Lookback - 1; i < len(series); i++ {
		lo := i - cfg.Lookback + 1
		window := resid[lo : i+1]
		valid := true
		for _, v := range window {
			if !isFinite(v) {
				valid = false
				break
			}
		}
		if !valid {
			continue
		}
		avg := mean(window)
		sd := stddev(window, avg)
		if sd == 0 || !isFinite(betaAt[i]) || betaAt[i] <= 0 || !isFinite(resid[i]) {
			continue
		}
		zseries = append(zseries, point{
			idx: i, t: series[i].t, z: (resid[i] - avg) / sd, beta: betaAt[i],
			askA: series[i].askA, askB: series[i].askB,
		})
	}
	if len(zseries) == 0 {
		return sig
	}

	pos := 0
	var prevZ float64 = math.NaN()
	var prevT int64 = -1
	guardBlocked := false
	const barStep = int64(14400) // 4H bars: entries need consecutive finite bars
	for _, p := range zseries {
		if !isFinite(p.z) {
			continue
		}
		prevPos := pos
		nextPos, nextZ, nextT := stepState(pos, prevZ, prevT, int64(p.t), p.z, cfg, barStep)
		blocked := false
		// Turbulence guard: check every fresh entry, not just the newest bar.
		if prevPos == 0 && nextPos != 0 {
			tstat := math.NaN()
			if p.idx >= cfg.Lookback-1 {
				tstat = residTStat(resid[p.idx-cfg.Lookback+1 : p.idx+1])
			}
			if guardBlocksEntry(tstat) {
				nextPos = 0
				blocked = true
			}
		}
		pos, prevZ, prevT = nextPos, nextZ, nextT
		guardBlocked = blocked
	}

	last := zseries[len(zseries)-1]
	sig.TS = int64(last.t)
	sig.Z = last.z
	sig.HedgeBeta = last.beta
	sig.AskA = last.askA
	sig.AskB = last.askB
	sig.NotionalA = DefaultNotional
	sig.NotionalB = DefaultNotional * last.beta
	if cfg.Lookback <= len(resid) {
		if tstat := residTStat(resid[len(resid)-cfg.Lookback:]); isFinite(tstat) {
			sig.AdfStat = tstat
		}
	}
	sig.GuardBlocked = guardBlocked
	sig.Position = pos
	switch pos {
	case 1:
		sig.State = "LONG_A_SHORT_B"
	case -1:
		sig.State = "SHORT_A_LONG_B"
	default:
		sig.State = "FLAT"
		if sig.GuardBlocked {
			sig.Reason = "cointegration guard: residual non-stationary"
		} else {
			sig.Reason = "no active signal"
		}
	}
	return sig
}

// GuardResidTStatMax is the turbulence guard: fresh entries are suppressed when
// the trailing residual t-stat exceeds it.
//
// This is a tuned heuristic, not a stationarity test. The threshold was fitted
// on the same sample used to select the pairs, so it must not be read as
// "residual is stationary" — the repo's own test (guard_test.go) asserts that
// the diagnostic -2.86 bar is failed by these same leaders ~85% of the time,
// while this laxer bar passes ~92-95%. It is a cooldown gate, not evidence.
// Exits always run.
const GuardResidTStatMax = -1.0

// Deprecated: the value named it an ADF statistic. Kept for callers that
// reference it; behaviour is identical to GuardResidTStatMax.
const GuardADFMax = GuardResidTStatMax

func guardBlocksEntry(tstat float64) bool {
	return isFinite(tstat) && tstat > GuardResidTStatMax
}

// residTStat is the one-lag residual t-statistic (slope-1)/se from a regression
// of r_t on r_{t-1}. It mirrors the Python engine and research backtest, but it
// is not an augmented Dickey-Fuller test: no lagged differences, no trend, no
// lag selection, so Dickey-Fuller critical values do not apply. Callers must
// treat it as an ordinal score.
func residTStat(res []float64) float64 {
	if len(res) < 4 {
		return math.NaN()
	}
	for _, v := range res {
		if !isFinite(v) {
			return math.NaN()
		}
	}
	x, y := res[:len(res)-1], res[1:]
	mx, my := mean(x), mean(y)
	sxx, sxy := 0.0, 0.0
	for i := range x {
		dx := x[i] - mx
		sxx += dx * dx
		sxy += dx * (y[i] - my)
	}
	if sxx == 0 {
		return math.NaN()
	}
	slope := sxy / sxx
	intercept := my - slope*mx
	var sse float64
	for i := range x {
		e := y[i] - (intercept + slope*x[i])
		sse += e * e
	}
	dof := float64(len(y) - 2)
	if dof < 1 {
		dof = 1
	}
	se := math.Sqrt((sse / dof) / sxx)
	if se <= 0 || !isFinite(se) {
		return math.NaN()
	}
	return (slope - 1) / se
}

// stepState advances the position state machine for one finite z value.
// prevT is the timestamp of the previous finite z; entries require the
// previous bar to be exactly one barStep earlier (no gap-bridging).
func stepState(pos int, prevZ float64, prevT, t int64, z float64, cfg PairConfig, barStep int64) (int, float64, int64) {
	crossingBack := isFinite(prevZ) && prevT >= 0 && t-prevT == barStep
	if pos == 0 {
		if z >= cfg.EntryZ && crossingBack && z < prevZ {
			pos = -1
		} else if z <= -cfg.EntryZ && crossingBack && z > prevZ {
			pos = 1
		}
	} else if pos == -1 {
		if z <= cfg.ExitZ || z >= cfg.StopZ {
			pos = 0
		}
	} else if pos == 1 {
		if z >= -cfg.ExitZ || z <= -cfg.StopZ {
			pos = 0
		}
	}
	return pos, z, t
}

// All computes signals for every configured pair.
func All(bars map[string][]Bar) []Signal {
	out := make([]Signal, 0, len(Configs))
	for _, cfg := range Configs {
		out = append(out, Calculate(cfg, bars[cfg.Num], bars[cfg.Den]))
	}
	return out
}
