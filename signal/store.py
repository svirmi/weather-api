"""Read-only 4H bar store for the Python signal service."""

from datetime import datetime, timedelta, timezone

import pandas as pd
import psycopg

from .strategy import PAIRS

BARS_SQL = """
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS t,
       symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1]::double precision AS ask
FROM book_l1
WHERE symbol = ANY(%s) AND ts_sec >= %s
GROUP BY 1, 2
ORDER BY 1
"""


def all_symbols():
    out = []
    for cfg in PAIRS:
        for s in (cfg["num"], cfg["den"]):
            if s not in out:
                out.append(s)
    return out


def fetch_bars(dsn: str, days: int = 35):
    """Resample collected 1 Hz asks into 4H last-ask bars."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(BARS_SQL, (all_symbols(), since))
            rows = cur.fetchall()
    df = pd.DataFrame(rows, columns=["ts", "symbol", "ask"])
    out = {}
    for symbol in all_symbols():
        part = df[df["symbol"] == symbol][["ts", "ask"]].copy()
        part["ts"] = part["ts"].astype("int64")
        out[symbol] = part.set_index("ts").sort_index()
    return out
