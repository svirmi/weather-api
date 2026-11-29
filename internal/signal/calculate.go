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

	// Step 1: rolling OLS residual of log(A) on log(B).
	resid := make([]float64, len(series))
	betaAt := make([]float64, len(series))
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
		t, z, beta, askA, askB float64
	}
	var zseries []point
	for i := 2*cfg.Lookback - 1; i < len(series); i++ {
		lo := i - cfg.Lookback + 1
		window := resid[lo : i+1]
		avg := mean(window)
		sd := stddev(window, avg)
		if sd == 0 || betaAt[i] <= 0 || !isFinite(resid[i]) {
			continue
		}
		zseries = append(zseries, point{
			t: series[i].t, z: (resid[i] - avg) / sd, beta: betaAt[i],
			askA: series[i].askA, askB: series[i].askB,
		})
	}
	if len(zseries) == 0 {
		return sig
	}

	pos := 0
	prevZ := math.NaN()
	for _, p := range zseries {
		if !isFinite(p.z) {
			continue
		}
		crossingBack := isFinite(prevZ)
		if pos == 0 {
			if p.z >= cfg.EntryZ && crossingBack && p.z < prevZ {
				pos = -1
			} else if p.z <= -cfg.EntryZ && crossingBack && p.z > prevZ {
				pos = 1
			}
		} else if pos == -1 {
			if p.z <= cfg.ExitZ || p.z >= cfg.StopZ {
				pos = 0
			}
		} else if pos == 1 {
			if p.z >= -cfg.ExitZ || p.z <= -cfg.StopZ {
				pos = 0
			}
		}
		prevZ = p.z
	}

	last := zseries[len(zseries)-1]
	sig.TS = int64(last.t)
	sig.Z = last.z
	sig.HedgeBeta = last.beta
	sig.AskA = last.askA
	sig.AskB = last.askB
	sig.Position = pos
	switch pos {
	case 1:
		sig.State = "LONG_A_SHORT_B"
	case -1:
		sig.State = "SHORT_A_LONG_B"
	default:
		sig.State = "FLAT"
		sig.Reason = "no active signal"
	}
	return sig
}

// All computes signals for every configured pair.
func All(bars map[string][]Bar) []Signal {
	out := make([]Signal, 0, len(Configs))
	for _, cfg := range Configs {
		out = append(out, Calculate(cfg, bars[cfg.Num], bars[cfg.Den]))
	}
	return out
}
