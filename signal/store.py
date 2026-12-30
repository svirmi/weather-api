"""Read-only 4H bar store for the Python signal service."""

from datetime import datetime, timedelta, timezone

import pandas as pd
import psycopg

from .strategy import PAIRS

# Bars are the last ask in each CLOSED 4H bucket. Each bucket is fetched with
# an index-backed `ORDER BY ts_sec DESC LIMIT 1` lookup (PK (ts_sec, symbol))
# instead of aggregating and sorting the entire 35-day 1 Hz table.
#
# The upper bound excludes the currently forming bucket. Including it made the
# newest bar's "close" a mid-bucket snapshot, so the z-score and any entry
# decision drifted within the 4H window and could flicker in and out on
# partial data. Only completed buckets are tradable.
BUCKET_SECONDS = 4 * 60 * 60
BUCKET = timedelta(seconds=BUCKET_SECONDS)

LAST_ASK_SQL = """
SELECT s.symbol, picked.ask::double precision AS ask
FROM unnest(%s::text[]) AS s(symbol)
CROSS JOIN LATERAL (
    SELECT ask
    FROM book_l1
    WHERE ts_sec >= %s AND ts_sec < %s
      AND symbol = s.symbol
    ORDER BY ts_sec DESC
    LIMIT 1
) AS picked
ORDER BY s.symbol
"""

# Overlap re-fetched on every refresh so the latest closed bucket converges.
INCREMENTAL_OVERLAP = timedelta(hours=8)
QUERY_OPTIONS = "-c statement_timeout=10000"


def all_symbols():
    out = []
    for cfg in PAIRS:
        for s in (cfg["num"], cfg["den"]):
            if s not in out:
                out.append(s)
    return out


def _floor_bucket(ts: datetime) -> datetime:
    secs = int(ts.timestamp())
    return datetime.fromtimestamp((secs // BUCKET_SECONDS) * BUCKET_SECONDS, timezone.utc)


def _bucket_windows(lo: datetime, hi: datetime):
    """Yield (bucket_start, query_lo, query_hi) clipped to [lo, hi)."""
    if lo >= hi:
        return
    start = _floor_bucket(lo)
    while start < hi:
        end = start + BUCKET
        query_lo = max(start, lo)
        query_hi = min(end, hi)
        if query_lo < query_hi:
            yield start, query_lo, query_hi
        start = end


def _frame(rows):
    df = pd.DataFrame(rows, columns=["ts", "symbol", "ask"])
    out = {}
    for symbol in all_symbols():
        part = df[df["symbol"] == symbol][["ts", "ask"]].copy()
        if part.empty:
            out[symbol] = part.set_index(pd.Index([], dtype="int64", name="ts")).sort_index()
            continue
        part["ts"] = part["ts"].astype("int64")
        out[symbol] = part.set_index("ts").sort_index()
    return out


def _last_asks(dsn: str, lo: datetime, hi: datetime):
    windows = list(_bucket_windows(lo, hi))
    if not windows:
        return []
    rows = []
    with psycopg.connect(dsn, connect_timeout=10, options=QUERY_OPTIONS) as conn:
        with conn.cursor() as cur:
            for start, query_lo, query_hi in windows:
                cur.execute(LAST_ASK_SQL, (all_symbols(), query_lo, query_hi))
                t = int(start.timestamp())
                rows.extend((t, symbol, ask) for symbol, ask in cur.fetchall())
    return rows


def fetch_bars(dsn: str, days: int = 35):
    """Resample collected 1 Hz asks into 4H last-ask bars (full load)."""
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    upper = _floor_bucket(now)
    return _frame(_last_asks(dsn, since, upper))


def fetch_bars_window(dsn: str, since, until=None):
    """Resample a bounded window (incremental refresh path, 10s timeout)."""
    now = datetime.now(timezone.utc)
    if until is None:
        until = now
    upper = min(until, _floor_bucket(now))
    return _frame(_last_asks(dsn, since, upper))


def merge_bars(cached: dict, delta: dict, cutoff) -> dict:
    """Fold an incremental window into the cache, keyed by bucket start."""
    out = {}
    symbols = list(dict.fromkeys(all_symbols() + list(cached or {}) + list(delta or {})))
    for symbol in symbols:
        base = cached.get(symbol)
        new = delta.get(symbol)
        if base is None or base.empty:
            merged = new
        elif new is None or new.empty:
            merged = base
        else:
            merged = pd.concat([base[~base.index.isin(new.index)], new]).sort_index()
        if merged is None or merged.empty:
            out[symbol] = merged
            continue
        out[symbol] = merged[merged.index >= int(cutoff.timestamp())]
    return out
