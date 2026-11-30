// Command signalengine emits read-only pair signals from collected L1 data.
// It never writes to the database and does not place orders.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"

	pairsignal "metals-collector/internal/signal"
)

const (
	defaultAddr     = ":9093"
	shutdownTimeout = 5 * time.Second
	serviceName     = "signal-engine"
	version         = "0.2.0-signals"
	historyDays     = 35 // >= 2 * max lookback (90 4H bars = 15 days)
	cacheTTL        = 60 * time.Second
)

type config struct {
	Addr string
	DSN  string
}

func loadConfig() (config, error) {
	dsn := os.Getenv("DB_DSN")
	if dsn == "" {
		dsn = os.Getenv("DATABASE_URL")
	}
	if dsn == "" {
		return config{}, errors.New("DB_DSN (or DATABASE_URL) is required")
	}
	addr := os.Getenv("SIGNAL_ADDR")
	if addr == "" {
		addr = defaultAddr
	}
	return config{Addr: addr, DSN: dsn}, nil
}

func newLogger() *slog.Logger {
	return slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
}

type info struct {
	Service string `json:"service"`
	Version string `json:"version"`
	Purpose string `json:"purpose"`
}

type engine struct {
	pool        *pgxpool.Pool
	mu          sync.Mutex
	cached      pairsignal.Response
	cachedBars  map[string][]pairsignal.Bar
	cachedAt    time.Time
	lastQueryMS atomic.Int64
}

func newEngine(pool *pgxpool.Pool) *engine { return &engine{pool: pool} }

func (e *engine) load(ctx context.Context) (pairsignal.Response, map[string][]pairsignal.Bar, error) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if !e.cachedAt.IsZero() && time.Since(e.cachedAt) < cacheTTL {
		return e.cached, e.cachedBars, nil
	}
	start := time.Now()
	now := time.Now().UTC()
	if e.cachedAt.IsZero() || len(e.cachedBars) == 0 {
		bars, err := pairsignal.FetchBars(ctx, e.pool, allSymbols(), now.AddDate(0, 0, -historyDays))
		if err != nil {
			// Cold start with no cache: nothing stale to serve.
			return pairsignal.Response{}, nil, err
		}
		e.lastQueryMS.Store(time.Since(start).Milliseconds())
		resp := pairsignal.Response{
			AsOf:    now.Unix(),
			Symbols: allSymbols(),
			Signals: pairsignal.All(bars),
		}
		e.cached, e.cachedBars, e.cachedAt = resp, bars, time.Now()
		return resp, bars, nil
	}
	// Incremental refresh: re-scan only the overlap window plus new rows.
	// On failure the previous snapshot is served stale (logged by the caller
	// via the error counter) instead of failing every request behind the lock.
	from := e.cachedAt.Add(-pairsignal.IncrementalOverlap)
	delta, err := pairsignal.FetchBarsWindow(ctx, e.pool, allSymbols(), from, now)
	if err != nil {
		return e.cached, e.cachedBars, errStale{err: err}
	}
	e.lastQueryMS.Store(time.Since(start).Milliseconds())
	bars := pairsignal.MergeBars(e.cachedBars, delta, now.AddDate(0, 0, -historyDays))
	resp := pairsignal.Response{
		AsOf:    time.Now().UTC().Unix(),
		Symbols: allSymbols(),
		Signals: pairsignal.All(bars),
	}
	e.cached, e.cachedBars, e.cachedAt = resp, bars, time.Now()
	return resp, bars, nil
}

func (e *engine) snapshot(ctx context.Context) (pairsignal.Response, error) {
	resp, _, err := e.load(ctx)
	return resp, err
}

// errStale wraps a refresh failure when a previous snapshot exists. Callers
// serve the stale snapshot with HTTP 200 and count the incident instead of
// failing every request behind the lock.
type errStale struct{ err error }

func (e errStale) Error() string { return "serving stale snapshot: " + e.err.Error() }
func (e errStale) Unwrap() error { return e.err }

func isStale(err error) bool {
	var s errStale
	return errors.As(err, &s)
}

func allSymbols() []string {
	out := make([]string, 0)
	for _, c := range pairsignal.Configs {
		out = append(out, c.Num, c.Den)
	}
	seen := make(map[string]bool, len(out))
	unique := out[:0]
	for _, s := range out {
		if !seen[s] {
			seen[s] = true
			unique = append(unique, s)
		}
	}
	return unique
}

type httpState struct {
	requests    atomic.Int64
	errors      atomic.Int64
	lastQueryMS *atomic.Int64
}

func newHandler(eng *engine, st *httpState) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("ok\n"))
	})
	mux.HandleFunc("/api/v1/info", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, info{Service: serviceName, Version: version,
			Purpose: "read-only pair signals for the four collected pairs"})
	})
	mux.HandleFunc("/api/v1/signals", func(w http.ResponseWriter, r *http.Request) {
		resp, err := eng.snapshot(r.Context())
		if err != nil {
			st.errors.Add(1)
			if isStale(err) {
				writeJSON(w, http.StatusOK, resp)
				return
			}
			writeJSON(w, http.StatusInternalServerError, map[string]string{"error": err.Error()})
			return
		}
		writeJSON(w, http.StatusOK, resp)
	})
	mux.HandleFunc("/api/v1/cointegration", func(w http.ResponseWriter, r *http.Request) {
		_, bars, err := eng.load(r.Context())
		if err != nil {
			st.errors.Add(1)
			if !isStale(err) {
				writeJSON(w, http.StatusInternalServerError, map[string]string{"error": err.Error()})
				return
			}
			// Fall through with stale bars.
		}
		all := pairsignal.DiagnoseAll(bars)
		requested := r.URL.Query().Get("pair")
		if requested != "" {
			all = filterDiagnostics(all, requested)
			if len(all) == 0 {
				writeJSON(w, http.StatusBadRequest, map[string]string{"error": "unknown pair"})
				return
			}
		}
		writeJSON(w, http.StatusOK, struct {
			AsOf  int64                      `json:"as_of"`
			Pairs []pairsignal.Cointegration `json:"pairs"`
		}{AsOf: time.Now().UTC().Unix(), Pairs: all})
	})
	mux.HandleFunc("/metrics", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
		fmt.Fprintln(w, "# TYPE signalengine_requests_total counter")
		fmt.Fprintf(w, "signalengine_requests_total %d\n", st.requests.Load())
		fmt.Fprintln(w, "# TYPE signalengine_errors_total counter")
		fmt.Fprintf(w, "signalengine_errors_total %d\n", st.errors.Load())
		fmt.Fprintln(w, "# TYPE signalengine_last_query_ms gauge")
		fmt.Fprintf(w, "signalengine_last_query_ms %d\n", st.lastQueryMS.Load())
	})
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		st.requests.Add(1)
		mux.ServeHTTP(w, r)
	})
}

func filterDiagnostics(in []pairsignal.Cointegration, pair string) []pairsignal.Cointegration {
	out := make([]pairsignal.Cointegration, 0, 1)
	for _, d := range in {
		if d.Pair == pair {
			out = append(out, d)
		}
	}
	return out
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func healthcheckCommand() error {
	addr := os.Getenv("SIGNAL_ADDR")
	if addr == "" {
		addr = defaultAddr
	}
	host, port, err := net.SplitHostPort(addr)
	if err != nil {
		return fmt.Errorf("SIGNAL_ADDR %q: %w", addr, err)
	}
	if host == "" || host == "0.0.0.0" {
		host = "127.0.0.1"
	}
	resp, err := (&http.Client{Timeout: 2 * time.Second}).Get("http://" + net.JoinHostPort(host, port) + "/healthz")
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("healthz returned %d", resp.StatusCode)
	}
	return nil
}

func run() error {
	log := newLogger()
	cfg, err := loadConfig()
	if err != nil {
		return err
	}
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	poolCfg, err := pgxpool.ParseConfig(cfg.DSN)
	if err != nil {
		return fmt.Errorf("parse DSN: %w", err)
	}
	poolCfg.MaxConns = 2
	poolCfg.MinConns = 0
	pool, err := pgxpool.NewWithConfig(ctx, poolCfg)
	if err != nil {
		return fmt.Errorf("connect pool: %w", err)
	}
	defer pool.Close()
	pingCtx, cancelPing := context.WithTimeout(ctx, 5*time.Second)
	defer cancelPing()
	if err := pool.Ping(pingCtx); err != nil {
		return fmt.Errorf("ping database: %w", err)
	}

	st := &httpState{lastQueryMS: &atomic.Int64{}}
	eng := newEngine(pool)
	srv := &http.Server{Addr: cfg.Addr, Handler: newHandler(eng, st), ReadHeaderTimeout: 2 * time.Second}
	ln, err := net.Listen("tcp", cfg.Addr)
	if err != nil {
		return fmt.Errorf("listen: %w", err)
	}
	log.Info("signal engine listening", "addr", cfg.Addr, "version", version, "pairs", len(pairsignal.Configs))
	go func() {
		if err := srv.Serve(ln); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Error("server failed", "err", err)
		}
	}()

	<-ctx.Done()
	log.Info("shutdown: stopping signal engine")
	shutdownCtx, cancel := context.WithTimeout(context.Background(), shutdownTimeout)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil {
		log.Error("shutdown failed", "err", err)
	}
	return nil
}

func main() {
	cmd := "run"
	if len(os.Args) > 1 {
		cmd = strings.ToLower(os.Args[1])
	}
	var err error
	switch cmd {
	case "run":
		err = run()
	case "healthcheck":
		err = healthcheckCommand()
	default:
		err = fmt.Errorf("unknown subcommand %q (want run|healthcheck)", cmd)
	}
	if err != nil {
		newLogger().Error("command failed", "command", cmd, "err", err)
		os.Exit(1)
	}
}
