"""Anchored walk-forward validation on 1H MEXC klines (180 days).

Same strategy and scoring as run_walk_forward.py, but with 1H bars:
- bars_per_day=24 keeps the 90d train / 30d test folds identical in time;
- lookbacks 120/240/360/480 bars preserve the 4H model's 5/10/15/20-day
  horizons so the comparison is economic, not just bar-count based.

Klines are cached at $BT_CACHE/{symbol}_180_1h.csv (default /tmp).
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import walk_forward as wf
from pair_screen import PAIRS, SYMBOLS

CACHE = os.environ.get("BT_CACHE", "/tmp")
DAYS = 180
CANDIDATES = dict(lookbacks=(120, 240, 360, 480), entries=(1.8, 2.0, 2.2, 2.4))
FIXED = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0, require_reversion=True)


def load(symbol):
    path = os.path.join(CACHE, f"{symbol}_{DAYS}_1h.csv")
    if os.path.exists(path):
        return pd.read_csv(path, index_col=0, parse_dates=True)
    df = backtest.fetch_mexc_klines(
        symbol, days_back=DAYS, interval="Min60", step_sec=3600
    )
    df.to_csv(path)
    return df


def main():
    data = {s: load(s) for s in SYMBOLS}
    for s in SYMBOLS:
        print(f"bars {s}: {len(data[s])} {data[s].index[0]} .. {data[s].index[-1]}", flush=True)
    rows = []
    for a, b in PAIRS:
        folds, agg, _ = wf.walk_forward(
            data[a], data[b], bars_per_day=24, **CANDIDATES, **FIXED
        )
        full_best = wf.in_sample_best(data[a], data[b], **CANDIDATES, **FIXED)
        rows.append((f"{a} / {b}", folds, agg, full_best))
        print(
            f"{a}/{b}: OOS net {agg['oos_net']:.2f} DD {agg['oos_max_dd']:.2f} "
            f"trades {agg['oos_trades']} folds {len(folds)}",
            flush=True,
        )
    path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "WALK_FORWARD_1H.md"
    )
    wf.write_report(path, rows)
    with open(path, "a") as f:
        f.write("\n1H bars (MEXC `Min60`), 180 days, anchored 90d train / 30d test, "
                "24 bars/day.\n")
        f.write("Lookbacks 120/240/360/480 bars = 5/10/15/20 days, matching the 4H "
                "model's 30/60/90/120-bar horizons.\n")
        f.write("No fees; 2 bps slippage per leg. MEXC closes, not executable "
                "prices.\n")
    print("Report written to", path)


if __name__ == "__main__":
    main()
