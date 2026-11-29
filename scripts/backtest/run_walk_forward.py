"""Run anchored walk-forward validation for all supported pairs."""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import walk_forward as wf
from pair_screen import DAYS, PAIRS, SYMBOLS, load

CACHE = os.environ.get("BT_CACHE", "/tmp")
CANDIDATES = dict(lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4))
FIXED = dict(
    fee_bps_per_leg=0.0,
    slippage_bps_per_leg=2.0,
    require_reversion=True,
)


def main():
    data = {s: load(s) for s in SYMBOLS}
    rows = []
    for a, b in PAIRS:
        folds, agg, _ = wf.walk_forward(data[a], data[b], **CANDIDATES, **FIXED)
        full_best = wf.in_sample_best(data[a], data[b], **CANDIDATES, **FIXED)
        label = f"{a} / {b}"
        rows.append((label, folds, agg, full_best))
        print(
            label,
            "OOS",
            agg["oos_net"],
            "DD",
            agg["oos_max_dd"],
            "trades",
            agg["oos_trades"],
            "full best",
            full_best["lookback"],
            full_best["entry_z"],
            full_best["summary"]["total_pnl_usdt"],
        )
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "WALK_FORWARD.md")
    wf.write_report(path, rows)
    print("Report written to", path)


if __name__ == "__main__":
    main()
