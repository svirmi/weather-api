package signal

import (
	"testing"
	"time"
)

func TestMergeBars(t *testing.T) {
	cutoff := time.Unix(1000, 0)
	dst := map[string][]Bar{
		"S": {{T: 1000, Ask: 1}, {T: 2000, Ask: 2}, {T: 3000, Ask: 3}},
	}
	src := map[string][]Bar{
		"S": {{T: 3000, Ask: 30}, {T: 4000, Ask: 4}},
	}
	out := MergeBars(dst, src, cutoff)
	got := out["S"]
	if len(got) != 4 || got[0].T != 1000 || got[3].T != 4000 {
		t.Fatalf("timestamps = %+v", got)
	}
	if got[2].Ask != 30 {
		t.Fatalf("overlapping bucket not overwritten: %+v", got)
	}

	// Old buckets are trimmed.
	out = MergeBars(out, map[string][]Bar{}, time.Unix(3000, 0))
	if len(out["S"]) != 2 || out["S"][0].T != 3000 {
		t.Fatalf("trimmed = %+v", out["S"])
	}

	// Unknown symbols in src are preserved.
	out = MergeBars(map[string][]Bar{}, map[string][]Bar{"N": {{T: 5000, Ask: 5}}}, cutoff)
	if len(out["N"]) != 1 {
		t.Fatalf("new symbol dropped: %+v", out)
	}
}
