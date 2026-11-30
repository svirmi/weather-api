package signal

import (
	"math"
	"testing"
)

func TestStepStateGoldenPaths(t *testing.T) {
	cfg := PairConfig{ID: "T", Lookback: 10, EntryZ: 2, ExitZ: 0, StopZ: 3.5}
	const step = int64(14400)
	t0 := int64(1_000_000)

	// SHORT_A_LONG_B: cross above entry then turn back down.
	pos, pz, pt := 0, math.NaN(), int64(-1)
	pos, pz, pt = stepState(pos, pz, pt, t0, 2.5, cfg, step)
	if pos != 0 {
		t.Fatalf("peak bar must not enter without a prior bar, got %d", pos)
	}
	pos, pz, pt = stepState(pos, pz, pt, t0+step, 2.2, cfg, step)
	if pos != -1 {
		t.Fatalf("crossing back below +entry should enter SHORT, got %d", pos)
	}
	// Still short while z stays positive but below entry.
	pos, pz, pt = stepState(pos, pz, pt, t0+2*step, 1.0, cfg, step)
	if pos != -1 {
		t.Fatalf("should hold SHORT above exit, got %d", pos)
	}
	// Zero-cross exits.
	pos, _, _ = stepState(pos, pz, pt, t0+3*step, -0.1, cfg, step)
	if pos != 0 {
		t.Fatalf("zero-cross should exit SHORT, got %d", pos)
	}

	// LONG_A_SHORT_B: mirror path.
	pos, pz, pt = 0, math.NaN(), int64(-1)
	pos, pz, pt = stepState(pos, pz, pt, t0, -2.5, cfg, step)
	pos, pz, pt = stepState(pos, pz, pt, t0+step, -2.2, cfg, step)
	if pos != 1 {
		t.Fatalf("crossing back above -entry should enter LONG, got %d", pos)
	}
	pos, _, _ = stepState(pos, pz, pt, t0+2*step, 0.1, cfg, step)
	if pos != 0 {
		t.Fatalf("zero-cross should exit LONG, got %d", pos)
	}

	// Stop: spike through +stop exits immediately.
	pos, pz, pt = 0, math.NaN(), int64(-1)
	pos, pz, pt = stepState(pos, pz, pt, t0, 2.5, cfg, step)
	pos, pz, pt = stepState(pos, pz, pt, t0+step, 2.2, cfg, step)
	if pos != -1 {
		t.Fatalf("setup failed, got %d", pos)
	}
	pos, _, _ = stepState(pos, pz, pt, t0+2*step, 3.6, cfg, step)
	if pos != 0 {
		t.Fatalf("stop breach should exit, got %d", pos)
	}

	// Gap bridging blocked: prev timestamp two steps back must not allow entry.
	pos, pz, pt = 0, math.NaN(), int64(-1)
	pos, pz, pt = stepState(pos, pz, pt, t0, 2.5, cfg, step)
	pos, _, _ = stepState(pos, pz, pt, t0+2*step, 2.2, cfg, step)
	if pos != 0 {
		t.Fatalf("gap-bridged entry must be blocked, got %d", pos)
	}

	// Peak without crossing back: rising through entry must not enter.
	pos, pz, pt = 0, math.NaN(), int64(-1)
	pos, pz, pt = stepState(pos, pz, pt, t0, 1.5, cfg, step)
	pos, _, _ = stepState(pos, pz, pt, t0+step, 2.5, cfg, step)
	if pos != 0 {
		t.Fatalf("rising through entry without turn must not enter, got %d", pos)
	}
}
