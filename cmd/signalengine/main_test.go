package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"

	pairsignal "metals-collector/internal/signal"
)

func TestLoadConfig(t *testing.T) {
	t.Setenv("DB_DSN", "postgres://user@example/db")
	t.Setenv("SIGNAL_ADDR", "")
	cfg, err := loadConfig()
	if err != nil {
		t.Fatalf("loadConfig: %v", err)
	}
	if cfg.Addr != defaultAddr || cfg.DSN == "" {
		t.Errorf("cfg = %+v", cfg)
	}
}

func TestLoadConfigRequiresDSN(t *testing.T) {
	t.Setenv("DB_DSN", "")
	t.Setenv("DATABASE_URL", "")
	if _, err := loadConfig(); err == nil {
		t.Error("accepted missing DSN")
	}
}

func TestFilterDiagnostics(t *testing.T) {
	in := []pairsignal.Cointegration{{Pair: "XPT-XPD"}, {Pair: "OP-AVAX"}}
	out := filterDiagnostics(in, "OP-AVAX")
	if len(out) != 1 || out[0].Pair != "OP-AVAX" {
		t.Errorf("filter = %+v", out)
	}
}

func TestScaffoldEndpoints(t *testing.T) {
	var last atomic.Int64
	st := &httpState{lastQueryMS: &last}
	h := newHandler(newEngine(nil), st)

	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/healthz", nil))
	if rec.Code != http.StatusOK || rec.Body.String() != "ok\n" {
		t.Errorf("healthz = %d %q", rec.Code, rec.Body.String())
	}

	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/api/v1/info", nil))
	var got info
	if err := json.Unmarshal(rec.Body.Bytes(), &got); err != nil {
		t.Fatalf("info: %v", err)
	}
	if got.Service != serviceName || got.Version != version {
		t.Errorf("info = %+v", got)
	}

	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/metrics", nil))
	if !strings.Contains(rec.Body.String(), "signalengine_requests_total 3") {
		t.Errorf("metrics = %q", rec.Body.String())
	}
}
