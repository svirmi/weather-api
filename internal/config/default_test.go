package config

import (
	"os"
	"testing"
)

func TestDefaultSymbolsIncludeCandidates(t *testing.T) {
	os.Unsetenv("SYMBOLS")
	c, err := Load(false)
	if err != nil {
		t.Fatalf("Load: %v", err)
	}
	if len(c.Symbols) != 9 {
		t.Fatalf("got %d symbols: %v", len(c.Symbols), c.Symbols)
	}
	want := map[string]bool{"XAUUSDT": true, "XAGUSDT": true, "XPTUSDT": true, "XPDUSDT": true, "OPUSDT": true, "AVAXUSDT": true, "APTUSDT": true, "ARBUSDT": true, "NEARUSDT": true}
	for _, s := range c.Symbols {
		if !want[s] {
			t.Fatalf("unexpected symbol %q", s)
		}
	}
}
