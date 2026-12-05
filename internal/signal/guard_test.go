package signal

import (
	"math"
	"testing"
)

func TestGuardBlocksEntryThresholds(t *testing.T) {
	if !guardBlocksEntry(-0.5) || !guardBlocksEntry(100) {
		t.Errorf("guard should block clearly non-stationary windows")
	}
	for _, v := range []float64{-1.0, -2.0, -5.0, math.NaN()} {
		if guardBlocksEntry(v) {
			t.Errorf("guard should allow adf=%v", v)
		}
	}
}

func TestAdfStatStationaryVsTrend(t *testing.T) {
	// Stationary AR(1): strongly negative.
	rng := make([]float64, 60)
	x := 0.0
	for i := range rng {
		x = 0.5*x + math.Sin(float64(i))*0.1
		rng[i] = x
	}
	if a := residTStat(rng); !(a < -2.0) {
		t.Errorf("stationary AR(1) adf = %v, want < -2", a)
	}
	// Linear trend: unit-root-like, near zero or positive.
	trend := make([]float64, 60)
	for i := range trend {
		trend[i] = float64(i) * 0.01
	}
	if a := residTStat(trend); !(a > -1.0) {
		t.Errorf("trend adf = %v, want > -1", a)
	}
	if a := residTStat([]float64{1, 2}); !math.IsNaN(a) {
		t.Errorf("short window adf = %v, want NaN", a)
	}
}

func TestCalculateExposesAdfAndGuardFields(t *testing.T) {
	cfg := PairConfig{ID: "T", Lookback: 10, EntryZ: 2, ExitZ: 0, StopZ: 3.5}
	askA := make([]float64, 60)
	askB := make([]float64, 60)
	for i := range askA {
		askA[i] = 100 + math.Sin(float64(i)/4)*8 + float64(i)*0.05
		askB[i] = 10 + math.Sin(float64(i)/5)*2 + float64(i)*0.01
	}
	a, b := bars(askA, askB)
	s := Calculate(cfg, a, b)
	if math.IsNaN(s.AdfStat) && !s.GuardBlocked {
		// NaN adf with no block is only valid on insufficient history;
		// this fixture has 60 bars for lookback 10.
		t.Errorf("expected finite adf on full fixture, signal = %+v", s)
	}
}
