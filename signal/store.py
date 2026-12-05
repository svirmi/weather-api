"""Read-only 4H bar store for the Python signal service."""

from datetime import datetime, timedelta, timezone

import pandas as pd
import psycopg

from .strategy import PAIRS

# BARS_SQL resamples collected 1 Hz rows into CLOSED 4H ask buckets.
#
# The upper bound excludes the currently forming bucket. Including it made the
# newest bar's "close" a mid-bucket snapshot, so the z-score and any entry
# decision drifted within the 4H window and could flicker in and out on
# partial data. Only completed buckets are tradable.
BARS_SQL = """
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS t,
       symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1]::double precision AS ask
FROM book_l1
WHERE symbol = ANY(%s) AND ts_sec >= %s
  AND ts_sec < date_bin('4 hours', now(), to_timestamp(0))
GROUP BY 1, 2
ORDER BY 1
"""

BARS_WINDOW_SQL = """
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS t,
       symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1]::double precision AS ask
FROM book_l1
WHERE symbol = ANY(%s) AND ts_sec >= %s AND ts_sec < %s
  AND ts_sec < date_bin('4 hours', now(), to_timestamp(0))
GROUP BY 1, 2
ORDER BY 1
"""

# Overlap re-fetched on every refresh so the latest closed bucket converges.
INCREMENTAL_OVERLAP = timedelta(hours=8)


def all_symbols():
    out = []
    for cfg in PAIRS:
        for s in (cfg["num"], cfg["den"]):
            if s not in out:
                out.append(s)
    return out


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


def fetch_bars(dsn: str, days: int = 35):
    """Resample collected 1 Hz asks into 4H last-ask bars (full load)."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(BARS_SQL, (all_symbols(), since))
            rows = cur.fetchall()
    return _frame(rows)


def fetch_bars_window(dsn: str, since, until=None):
    """Resample a bounded window (incremental refresh path, 10s timeout)."""
    if until is None:
        until = datetime.now(timezone.utc)
    with psycopg.connect(dsn, connect_timeout=10, options="-c statement_timeout=10000") as conn:
        with conn.cursor() as cur:
            cur.execute(BARS_WINDOW_SQL, (all_symbols(), since, until))
            rows = cur.fetchall()
    return _frame(rows)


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
