// Command signalengine is a minimal second service scaffold. It intentionally
// does no analysis yet: its purpose is to verify that Northflank can build and
// run two services from the same repository before real work is added.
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
	"sync/atomic"
	"syscall"
	"time"
)

const (
	defaultAddr     = ":9093"
	shutdownTimeout = 5 * time.Second
	serviceName     = "signal-engine"
	version         = "0.1.0-scaffold"
)

type config struct {
	Addr string
}

func loadConfig() (config, error) {
	addr := os.Getenv("SIGNAL_ADDR")
	if addr == "" {
		addr = defaultAddr
	}
	return config{Addr: addr}, nil
}

func newLogger() *slog.Logger {
	return slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
}

type info struct {
	Service string `json:"service"`
	Version string `json:"version"`
	Purpose string `json:"purpose"`
}

func newHandler(requests *atomic.Int64) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("ok\n"))
	})
	mux.HandleFunc("/api/v1/info", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(info{
			Service: serviceName,
			Version: version,
			Purpose: "scaffold for two-service Northflank test; no analysis yet",
		})
	})
	mux.HandleFunc("/metrics", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
		fmt.Fprintln(w, "# TYPE signalengine_requests_total counter")
		fmt.Fprintf(w, "signalengine_requests_total %d\n", requests.Load())
	})
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests.Add(1)
		mux.ServeHTTP(w, r)
	})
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

	var requests atomic.Int64
	srv := &http.Server{Addr: cfg.Addr, Handler: newHandler(&requests), ReadHeaderTimeout: 2 * time.Second}
	ln, err := net.Listen("tcp", cfg.Addr)
	if err != nil {
		return fmt.Errorf("listen: %w", err)
	}
	log.Info("signal engine listening", "addr", cfg.Addr, "version", version)
	go func() {
		if err := srv.Serve(ln); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Error("signal engine server failed", "err", err)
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
