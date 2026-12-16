"""HTTP service exposing live pair signals and cointegration diagnostics."""

import json
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import store
from .strategy import PAIRS, calculate_signal, diagnose_pair

SERVICE = "signal-engine"
VERSION = "0.4.2-python"
GIT_SHA = os.environ.get("GIT_SHA", "unknown")
CACHE_TTL = 60.0
REFRESH_INTERVAL = CACHE_TTL
HISTORY_DAYS = 35


class Engine:
    def __init__(self, dsn):
        self.dsn = dsn
        # mu guards only the cached snapshot. DB work must never happen while
        # it is held: a slow query would otherwise block every concurrent
        # reader behind the lock instead of letting them serve the previous
        # snapshot.
        self.mu = threading.RLock()
        self.cached = None
        self.cached_at = 0.0
        self.last_query_ms = 0.0
        # Serialises refreshes so a burst of requests runs one query, not one
        # query per request.
        self.refresh_mu = threading.Lock()

    def snapshot(self):
        """Return the current snapshot and whether it must be treated as stale."""
        with self.mu:
            if self.cached is None:
                return None, True
            resp = self.cached
            stale = (time.time() - self.cached_at) > CACHE_TTL
            return resp, stale

    def data_as_of(self):
        with self.mu:
            return int(self.cached_at)

    def refresh(self, timeout=55.0):
        """Reload the bars and install a new snapshot.

        The query runs outside the snapshot lock; a failure leaves the
        previous snapshot intact and returns the error so the caller can mark
        the response stale.
        """
        from datetime import datetime, timedelta, timezone

        if not self.refresh_mu.acquire(blocking=False):
            return None  # another thread is already refreshing
        try:
            with self.mu:
                fresh = self.cached is not None and (time.time() - self.cached_at) < CACHE_TTL
                have_bars = self.cached is not None and self.cached.get("bars")
                cached_at = self.cached_at
            if fresh:
                return None
            start = time.time()
            now_dt = datetime.now(timezone.utc)
            if not have_bars:
                bars = store.fetch_bars(self.dsn, HISTORY_DAYS)
            else:
                since = datetime.fromtimestamp(cached_at, timezone.utc) - store.INCREMENTAL_OVERLAP
                delta = store.fetch_bars_window(self.dsn, since, now_dt)
                with self.mu:
                    old_bars = self.cached["bars"] if self.cached else None
                bars = store.merge_bars(
                    old_bars, delta, now_dt - timedelta(days=HISTORY_DAYS),
                )
            signals = [calculate_signal(bars.get(c["num"]), bars.get(c["den"]), c) for c in PAIRS]
            diagnostics = [diagnose_pair(bars.get(c["num"]), bars.get(c["den"]), c) for c in PAIRS]
            snapshot = {
                "signals": {"as_of": int(time.time()), "symbols": store.all_symbols(),
                            "signals": signals, "stale": False, "data_as_of": int(now_dt.timestamp())},
                "diagnostics": {"as_of": int(time.time()), "pairs": diagnostics,
                                "stale": False, "data_as_of": int(now_dt.timestamp())},
                "bars": bars,
            }
            with self.mu:
                self.cached = snapshot
                self.cached_at = time.time()
                self.last_query_ms = (time.time() - start) * 1000
            return None
        except Exception as exc:
            return exc
        finally:
            self.refresh_mu.release()

    def refresh_loop(self, stop):
        """Background loop: rebuild the snapshot every REFRESH_INTERVAL."""
        while not stop.wait(REFRESH_INTERVAL):
            self.refresh()


class Metrics:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = 0
        self.errors = 0

    def request(self):
        with self.lock:
            self.requests += 1

    def error(self):
        with self.lock:
            self.errors += 1

    def render(self, engine):
        with self.lock:
            req, err = self.requests, self.errors
        return (
            "# TYPE signalengine_requests_total counter\n"
            f"signalengine_requests_total {req}\n"
            "# TYPE signalengine_errors_total counter\n"
            f"signalengine_errors_total {err}\n"
            "# TYPE signalengine_last_query_ms gauge\n"
            f"signalengine_last_query_ms {engine.last_query_ms:.1f}\n"
        )


def make_handler(engine, metrics):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            pass

        def send_json(self, status, payload):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            metrics.request()
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                if path == "/healthz":
                    body = b"ok\n"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif path == "/api/v1/info":
                    self.send_json(200, {
                        "service": SERVICE, "version": VERSION, "git_sha": GIT_SHA,
                        "purpose": "read-only pair signals for the four configured pairs",
                    })
                elif path == "/api/v1/signals":
                    # Refresh in the request path only when there is nothing cached
                    # yet; otherwise serve the snapshot and let the background
                    # loop refresh it. This keeps a slow query off the request
                    # latency path.
                    resp, stale = engine.snapshot()
                    if resp is None:
                        err = engine.refresh()
                        if err is not None:
                            metrics.error()
                            self.send_json(503, {"error": str(err)})
                            return
                        resp, stale = engine.snapshot()
                    if stale:
                        metrics.error()
                    out = dict(resp["signals"])
                    out["stale"] = stale
                    out["data_as_of"] = engine.data_as_of()
                    self.send_json(200, out)
                elif path == "/api/v1/cointegration":
                    resp, stale = engine.snapshot()
                    if resp is None:
                        err = engine.refresh()
                        if err is not None:
                            metrics.error()
                            self.send_json(503, {"error": str(err)})
                            return
                        resp, stale = engine.snapshot()
                    if stale:
                        metrics.error()
                    data = dict(resp["diagnostics"])
                    requested = parse_qs(parsed.query).get("pair", [None])[0]
                    if requested:
                        pairs = [p for p in data["pairs"] if p["pair"] == requested]
                        if not pairs:
                            metrics.error()
                            self.send_json(400, {"error": "unknown pair"})
                            return
                        data = dict(data, pairs=pairs)
                    data["stale"] = stale
                    data["data_as_of"] = engine.data_as_of()
                    self.send_json(200, data)
                elif path == "/metrics":
                    body = metrics.render(engine).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    metrics.error()
                    self.send_json(404, {"error": "not found"})
            except Exception as exc:
                metrics.error()
                self.send_json(500, {"error": str(exc)})

    return Handler


def main():
    dsn = os.environ.get("DB_DSN") or os.environ.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("DB_DSN (or DATABASE_URL) is required")
    addr = os.environ.get("SIGNAL_ADDR", ":9093")
    host, port = addr.split(":", 1) if addr.startswith(":") else addr.rsplit(":", 1)
    host = host or "0.0.0.0"
    engine = Engine(dsn)
    metrics = Metrics()
    # Prime the cache before serving so the first request is not the one that
    # pays for a cold 35-day scan. If the prime fails, the service still
    # starts; endpoints return 503 until the background loop succeeds.
    prime_err = engine.refresh()
    if prime_err is not None:
        print(f"warning: cold prime failed ({prime_err}); serving 503 until refresh succeeds",
              flush=True)
    stop = threading.Event()
    refresher = threading.Thread(target=engine.refresh_loop, args=(stop,), daemon=True)
    refresher.start()
    server = ThreadingHTTPServer((host, int(port)), make_handler(engine, metrics))
    print(f"{SERVICE} {VERSION} listening on {host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == "__main__":
    main()
