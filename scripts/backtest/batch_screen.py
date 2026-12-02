"""Batch-screen untested pairs from cached 4H MEXC klines.

Uses the same in-sample grid and walk-forward validation as screen_pair.py.
Does not fetch: run screen_pair.py once for a symbol if its cache file is missing.
"""

import itertools
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import coint_gate
import walk_forward as wf

CACHE = os.environ.get("BT_CACHE", "/tmp")
DAYS = 180
DEFAULT_PAIRS = [
    ("XAU_USDT", "XPT_USDT"),
    ("XAU_USDT", "XPD_USDT"),
    ("SILVER_USDT", "XPT_USDT"),
    ("SILVER_USDT", "XPD_USDT"),
    ("ARB_USDT", "AVAX_USDT"),
    ("ARB_USDT", "NEAR_USDT"),
    ("OP_USDT", "AVAX_USDT"),
    ("OP_USDT", "NEAR_USDT"),
    ("APT_USDT", "NEAR_USDT"),
    ("AAVE_USDT", "NEAR_USDT"),
]
CANDIDATES = dict(lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4))
FIXED = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0, require_reversion=True)


def load(symbol):
    path = os.path.join(CACHE, f"{symbol}_{DAYS}.csv")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"missing cached data for {symbol}: {path}; run screen_pair.py first"
        )
    return pd.read_csv(path, index_col=0, parse_dates=True)


def main(pairs):
    data = {}
    rows = []
    for a, b in pairs:
        for s in (a, b):
            if s not in data:
                data[s] = load(s)
        da, db = data[a], data[b]
        n = min(len(da), len(db))
        best_in = None
        for lb, entry in itertools.product((30, 60, 120), (2.0, 2.4)):
            _, s = backtest.backtest_zscore_mean_reversion(
                da, db, lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
                notional_per_leg=50.0, require_reversion=True,
                fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0,
            )
            cand = (s["total_pnl_usdt"], lb, entry, s["max_drawdown_usdt"])
            if best_in is None or cand[0] > best_in[0]:
                best_in = cand
        folds, agg, _ = wf.walk_forward(da, db, **CANDIDATES, **FIXED)
        full = wf.in_sample_best(da, db, **CANDIDATES, **FIXED)
        full_out, _ = backtest.backtest_zscore_mean_reversion(
            da, db, lookback=full["lookback"], entry_z=full["entry_z"],
            exit_z=0.0, stop_z=3.5, notional_per_leg=50.0,
            require_reversion=True, fee_bps_per_leg=0.0,
            slippage_bps_per_leg=2.0)
        gate = coint_gate.evaluate(
            full_out["spread"].to_numpy(), float(full_out["std"].mean()),
            float(full_out["hedge_beta"].mean()),
            adf_stat_fn=backtest.adf_stat)
        rows.append({
            "pair": f"{a}/{b}", "bars": n,
            "ins_net": best_in[0], "ins_params": f"{best_in[1]}/{best_in[2]}",
            "oos_net": agg["oos_net"], "oos_dd": agg["oos_max_dd"],
            "oos_trades": agg["oos_trades"],
            "full": f"{full['lookback']}/{full['entry_z']}",
            "full_net": full["summary"]["total_pnl_usdt"],
            "chosen": sorted({f"{f['lookback']}/{f['entry_z']}" for f in folds}),
            "gate": "PASS" if gate["pass"] else "FAIL",
        })
        print(rows[-1])

    lines = [
        "# Batch pair screen (untested assets, cached 4H data)", "",
        "Same strategy: rolling OLS hedge-ratio residual, entry |z|>2.0 with "
        "crossing-back, exit z=0, stop ±3.5, no fees, 2 bps slippage. "
        "In-sample grid: lookback 30/60/120 × entry 2.0/2.4.",
        "Walk-forward: 90d train / 30d test, grid lookback 30/60/90/120 × entry 1.8/2.0/2.2/2.4.",
        "The already selected pairs XPT/XPD and XAU/SILVER were not re-tested.", "",
        "| Pair | Bars | Best in-sample (net @ params) | Gate | OOS net | OOS DD | OOS trades | Full-sample best | Params chosen by folds |",
        "|---|---:|---|:---|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['pair']} | {r['bars']} | {r['ins_net']:.2f} @ {r['ins_params']} | {r['gate']} | "
            f"{r['oos_net']:.2f} | {r['oos_dd']:.2f} | {r['oos_trades']} | "
            f"{r['full']} ({r['full_net']:.2f}) | {', '.join(r['chosen'])} |"
        )
    lines += ["", "## Verdict", ""]
    for r in sorted(rows, key=lambda x: x["oos_net"], reverse=True):
        verdict = "candidate" if r["oos_net"] > 0 else "reject"
        lines.append(f"- **{r['pair']}**: {verdict} — OOS {r['oos_net']:.2f}, DD {r['oos_dd']:.2f}")
    lines.append("")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "UNTESTED_PAIRS_SCREEN.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("Report written to", path)


if __name__ == "__main__":
    main(DEFAULT_PAIRS)
