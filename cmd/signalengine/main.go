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
	version         = "0.2.1-signals"
	historyDays     = 35 // >= 2 * max lookback (90 4H bars = 15 days)
	cacheTTL        = 60 * time.Second
	// refreshInterval is how often the background loop rebuilds the snapshot.
	// It matches cacheTTL: refreshing faster would be a wasted query, slower
	// would let the served payload exceed TTL without a retry attempt.
	refreshInterval = cacheTTL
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
	pool *pgxpool.Pool
	// mu guards only the cached snapshot. DB work must never happen while it is
	// held: a slow query would otherwise block every concurrent reader behind
	// the lock instead of letting them serve the previous snapshot.
	mu         sync.RWMutex
	cached     pairsignal.Response
	cachedBars map[string][]pairsignal.Bar
	cachedAt   time.Time
	// refreshMu serialises refreshes so a burst of requests runs one query, not
	// one query per request.
	refreshMu   sync.Mutex
	lastQueryMS atomic.Int64
}

func newEngine(pool *pgxpool.Pool) *engine { return &engine{pool: pool} }

// snapshot returns the current cached snapshot and whether it must be treated
// as stale. Callers refresh explicitly via refresh.
func (e *engine) snapshot() (pairsignal.Response, bool) {
	e.mu.RLock()
	defer e.mu.RUnlock()
	resp := e.cached
	resp.Stale = !e.cachedAt.IsZero() && time.Since(e.cachedAt) > cacheTTL
	resp.DataAsOf = e.cachedAt.Unix()
	return resp, resp.Stale
}

func (e *engine) bars() map[string][]pairsignal.Bar {
	e.mu.RLock()
	defer e.mu.RUnlock()
	return e.cachedBars
}

// refresh reloads the bars and installs a new snapshot. It performs the query
// outside the read lock. A failure leaves the previous snapshot intact and
// returns the error so the caller can mark the response stale.
func (e *engine) refresh(ctx context.Context) error {
	e.refreshMu.Lock()
	defer e.refreshMu.Unlock()

	e.mu.RLock()
	fresh := !e.cachedAt.IsZero() && time.Since(e.cachedAt) < cacheTTL
	haveBars := len(e.cachedBars) > 0
	cachedAt := e.cachedAt
	e.mu.RUnlock()
	if fresh {
		return nil
	}

	start := time.Now()
	now := time.Now().UTC()
	var (
		bars map[string][]pairsignal.Bar
		err  error
	)
	if !haveBars {
		bars, err = pairsignal.FetchBars(ctx, e.pool, allSymbols(), now.AddDate(0, 0, -historyDays))
	} else {
		// Incremental refresh: re-scan only the overlap window plus new rows.
		from := cachedAt.Add(-pairsignal.IncrementalOverlap)
		var delta map[string][]pairsignal.Bar
		delta, err = pairsignal.FetchBarsWindow(ctx, e.pool, allSymbols(), from, now)
		if err == nil {
			e.mu.RLock()
			bars = pairsignal.MergeBars(e.cachedBars, delta, now.AddDate(0, 0, -historyDays))
			e.mu.RUnlock()
		}
	}
	if err != nil {
		return err
	}
	e.lastQueryMS.Store(time.Since(start).Milliseconds())

	resp := pairsignal.Response{
		AsOf:     time.Now().UTC().Unix(),
		Symbols:  allSymbols(),
		Signals:  pairsignal.All(bars),
		DataAsOf: now.Unix(),
	}
	e.mu.Lock()
	e.cached, e.cachedBars, e.cachedAt = resp, bars, time.Now()
	e.mu.Unlock()
	return nil
}

func allSymbols() []string {
	out := make([]string, 0, len(pairsignal.Configs)*2)
	for _, c := range pairsignal.Configs {
		out = append(out, c.Num, c.Den)
	}
	// Dedupe into a second slice rather than reusing out[:0]: the in-place trick
	// works only because the write index never exceeds the read index, which is
	// easy to break in a later edit and gives no benefit at this size.
	seen := make(map[string]bool, len(out))
	unique := make([]string, 0, len(out))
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
			Purpose: "read-only pair signals for the four configured pairs"})
	})
	mux.HandleFunc("/api/v1/signals", func(w http.ResponseWriter, r *http.Request) {
		// Refresh in the request path only when there is nothing cached yet;
		// otherwise serve the snapshot and let the background loop refresh it.
		// This keeps a 25 s query off the request latency path.
		resp, stale := eng.snapshot()
		if resp.Symbols == nil {
			if err := eng.refresh(r.Context()); err != nil {
				st.errors.Add(1)
				writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": err.Error()})
				return
			}
			resp, stale = eng.snapshot()
		}
		if stale {
			st.errors.Add(1)
		}
		writeJSON(w, http.StatusOK, resp)
	})
	mux.HandleFunc("/api/v1/cointegration", func(w http.ResponseWriter, r *http.Request) {
		resp, stale := eng.snapshot()
		if resp.Symbols == nil {
			if err := eng.refresh(r.Context()); err != nil {
				st.errors.Add(1)
				writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": err.Error()})
				return
			}
			resp, stale = eng.snapshot()
		}
		if stale {
			st.errors.Add(1)
		}
		all := pairsignal.DiagnoseAll(eng.bars())
		requested := r.URL.Query().Get("pair")
		if requested != "" {
			all = filterDiagnostics(all, requested)
			if len(all) == 0 {
				writeJSON(w, http.StatusBadRequest, map[string]string{"error": "unknown pair"})
				return
			}
		}
		writeJSON(w, http.StatusOK, struct {
			AsOf     int64                      `json:"as_of"`
			DataAsOf int64                      `json:"data_as_of"`
			Stale    bool                       `json:"stale"`
			Pairs    []pairsignal.Cointegration `json:"pairs"`
		}{AsOf: time.Now().UTC().Unix(), DataAsOf: resp.DataAsOf, Stale: stale, Pairs: all})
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
	srv := &http.Server{
		Addr:              cfg.Addr,
		Handler:           newHandler(eng, st),
		ReadHeaderTimeout: 2 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	ln, err := net.Listen("tcp", cfg.Addr)
	if err != nil {
		return fmt.Errorf("listen: %w", err)
	}

	// Prime the cache before serving so the first request is not the one that
	// pays for a cold 35-day scan.
	primeCtx, cancelPrime := context.WithTimeout(ctx, 60*time.Second)
	if err := eng.refresh(primeCtx); err != nil {
		log.Warn("initial snapshot failed; will retry in background", "err", err)
	}
	cancelPrime()

	// Background refresher: keeps request latency independent of query time and
	// lets a failed refresh surface as stale=true rather than as a request
	// error. The goroutine exits when ctx is cancelled.
	go func() {
		t := time.NewTicker(refreshInterval)
		defer t.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-t.C:
				rctx, cancel := context.WithTimeout(ctx, 60*time.Second)
				if err := eng.refresh(rctx); err != nil {
					st.errors.Add(1)
					log.Warn("background refresh failed; serving last snapshot", "err", err)
				}
				cancel()
			}
		}
	}()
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
