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
VERSION = "0.4.0-python"
GIT_SHA = os.environ.get("GIT_SHA", "unknown")
CACHE_TTL = 60.0
HISTORY_DAYS = 35


class Engine:
    def __init__(self, dsn):
        self.dsn = dsn
        self.lock = threading.Lock()
        self.cached = None
        self.cached_at = 0.0
        self.last_query_ms = 0.0

    def load(self):
        from datetime import datetime, timedelta, timezone

        with self.lock:
            now = time.time()
            if self.cached is not None and now - self.cached_at < CACHE_TTL:
                return self.cached
            start = time.time()
            now_dt = datetime.now(timezone.utc)
            try:
                if self.cached is None:
                    bars = store.fetch_bars(self.dsn, HISTORY_DAYS)
                else:
                    since = datetime.fromtimestamp(self.cached_at, timezone.utc) - store.INCREMENTAL_OVERLAP
                    delta = store.fetch_bars_window(self.dsn, since, now_dt)
                    bars = store.merge_bars(
                        self.cached["bars"], delta,
                        now_dt - timedelta(days=HISTORY_DAYS),
                    )
            except Exception:
                # Serve the previous snapshot stale instead of failing
                # every request behind the lock.
                if self.cached is not None:
                    raise _Stale(self.cached)
                raise
            signals = [calculate_signal(bars.get(c["num"]), bars.get(c["den"]), c) for c in PAIRS]
            diagnostics = [diagnose_pair(bars.get(c["num"]), bars.get(c["den"]), c) for c in PAIRS]
            self.cached = {
                "signals": {"as_of": int(time.time()), "symbols": store.all_symbols(), "signals": signals},
                "diagnostics": {"as_of": int(time.time()), "pairs": diagnostics},
                "bars": bars,
            }
            self.cached_at = time.time()
            self.last_query_ms = (time.time() - start) * 1000
            return self.cached


class _Stale(Exception):
    def __init__(self, cached):
        super().__init__("serving stale snapshot")
        self.cached = cached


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
                        "purpose": "read-only pair signals for the four collected pairs",
                    })
                elif path == "/api/v1/signals":
                    try:
                        self.send_json(200, engine.load()["signals"])
                    except _Stale as s:
                        self.send_json(200, s.cached["signals"])
                elif path == "/api/v1/cointegration":
                    try:
                        data = engine.load()["diagnostics"]
                    except _Stale as s:
                        data = s.cached["diagnostics"]
                    requested = parse_qs(parsed.query).get("pair", [None])[0]
                    if requested:
                        pairs = [p for p in data["pairs"] if p["pair"] == requested]
                        if not pairs:
                            metrics.error()
                            self.send_json(400, {"error": "unknown pair"})
                            return
                        data = dict(data, pairs=pairs)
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
    server = ThreadingHTTPServer((host, int(port)), make_handler(engine, metrics))
    print(f"{SERVICE} {VERSION} listening on {host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
