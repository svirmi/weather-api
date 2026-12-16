package signal

import (
	"math"
	"testing"
)

func bars(askA, askB []float64) ([]Bar, []Bar) {
	a := make([]Bar, len(askA))
	b := make([]Bar, len(askB))
	for i := range a {
		a[i] = Bar{T: int64(i) * 14400, Ask: askA[i]}
		b[i] = Bar{T: int64(i) * 14400, Ask: askB[i]}
	}
	return a, b
}

func TestCalculateInsufficientData(t *testing.T) {
	cfg := PairConfig{ID: "T", Lookback: 10, EntryZ: 2, ExitZ: 0, StopZ: 3.5}
	a, b := bars([]float64{100, 101, 102}, []float64{10, 10, 10})
	s := Calculate(cfg, a, b)
	if s.State != "FLAT" || s.Reason != "insufficient data" {
		t.Errorf("signal = %+v", s)
	}
}

func TestCalculateFlatOnConstantRatio(t *testing.T) {
	cfg := PairConfig{ID: "T", Lookback: 10, EntryZ: 2, ExitZ: 0, StopZ: 3.5}
	askA := make([]float64, 40)
	askB := make([]float64, 40)
	for i := range askA {
		askA[i] = 100
		askB[i] = 10
	}
	a, b := bars(askA, askB)
	s := Calculate(cfg, a, b)
	if s.State != "FLAT" {
		t.Errorf("state = %s, want FLAT", s.State)
	}
}

func TestCalculateProducesFiniteFields(t *testing.T) {
	cfg := PairConfig{ID: "T", Lookback: 10, EntryZ: 2, ExitZ: 0, StopZ: 3.5}
	askA := make([]float64, 60)
	askB := make([]float64, 60)
	for i := range askA {
		askA[i] = 100 + math.Sin(float64(i)/4)*8 + float64(i)*0.05
		askB[i] = 10 + math.Sin(float64(i)/5)*2 + float64(i)*0.01
	}
	a, b := bars(askA, askB)
	s := Calculate(cfg, a, b)
	if s.TS == 0 || math.IsNaN(s.Z) || math.IsInf(s.Z, 0) || math.IsNaN(s.HedgeBeta) || math.IsInf(s.HedgeBeta, 0) || s.HedgeBeta <= 0 {
		t.Errorf("signal = %+v", s)
	}
	if s.State != "FLAT" && s.State != "LONG_A_SHORT_B" && s.State != "SHORT_A_LONG_B" {
		t.Errorf("state = %s", s.State)
	}
}

func TestDiagnoseOutputsCointegrationMetrics(t *testing.T) {
	cfg := PairConfig{ID: "T", Lookback: 20, EntryZ: 2, ExitZ: 0, StopZ: 3.5}
	askA := make([]float64, 60)
	askB := make([]float64, 60)
	for i := range askA {
		askB[i] = 10 + float64(i)*0.02
		askA[i] = 2 * askB[i] * (1 + 0.01*math.Sin(float64(i)/5))
	}
	a, b := bars(askA, askB)
	d := Diagnose(cfg, a, b)
	if d.Reason != "" || d.Beta <= 0 || d.Corr < 0.5 || d.AR1 <= 0 || d.ADFStat == 0 {
		t.Errorf("diagnostics = %+v", d)
	}
}

func TestAllReturnsFourPairs(t *testing.T) {
	if len(Configs) != 4 {
		t.Fatalf("len(Configs) = %d, want 4", len(Configs))
	}
	want := map[string]bool{"XPT-XPD": true, "OP-AVAX": true, "OP-APT": true, "OP-NEAR": true}
	for _, c := range Configs {
		if !want[c.ID] {
			t.Errorf("unexpected live pair %q", c.ID)
		}
		delete(want, c.ID)
	}
	if len(want) != 0 {
		t.Errorf("missing live pairs: %v", want)
	}
	out := All(map[string][]Bar{})
	if len(out) != 4 {
		t.Fatalf("All() returned %d signals, want 4", len(out))
	}
	for _, s := range out {
		if s.State != "FLAT" {
			t.Errorf("%s = %s with no data", s.Pair, s.State)
		}
	}
}
