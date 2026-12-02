"""Pin leader baseline: in-sample + walk-forward + gate metrics at live params.

Leaders and live params (signal/strategy.py):
  XAU_USDT/SILVER_USDT 60/2.0 | XPT_USDT/XPD_USDT 30/2.2 | OP_USDT/AVAX_USDT 90/2.4
Writes LEADERS_BASELINE.md. Commit + tag the output to pin it.
"""
import datetime
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import walk_forward as wf

CACHE = os.environ.get("BT_CACHE", "/tmp")
FEE_BPS, SLIP_BPS = 0.0, 2.0
LEADERS = [
    ("XAU_USDT", "SILVER_USDT", 60, 2.0),
    ("XPT_USDT", "XPD_USDT", 30, 2.2),
    ("OP_USDT", "AVAX_USDT", 90, 2.4),
]
CANDIDATES = dict(lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4))
FIXED = dict(fee_bps_per_leg=FEE_BPS, slippage_bps_per_leg=SLIP_BPS, require_reversion=True)


def load(symbol):
    path = os.path.join(CACHE, f"{symbol}_180.csv")
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def gate_metrics(out, summary):
    resid = out["spread"].dropna().to_numpy()
    adf = backtest.adf_stat(resid)
    x, y = resid[:-1], resid[1:]
    xv = x - x.mean()
    denom = float((xv ** 2).sum())
    ar1 = float((xv * (y - y.mean())).sum() / denom) if denom > 0 else math.nan
    hl = -math.log(2) / math.log(ar1) if 0 < ar1 < 1 else math.nan
    resid_std_bps = float(out["std"].mean() * 1e4)
    beta = summary.get("mean_hedge_beta", 1.0)
    rt_bps = 2 * (FEE_BPS + SLIP_BPS) * (1 + beta)
    return {"adf": adf, "hl": hl, "resid_bps": resid_std_bps,
            "rt_bps": rt_bps, "ratio": resid_std_bps / rt_bps}


def main():
    data = {}
    for a, b, _, _ in LEADERS:
        for s in (a, b):
            if s not in data:
                data[s] = load(s)
    today = datetime.date.today().isoformat()
    lines = [f"# Leader baseline (pinned {today}, MEXC 4H, $50/trade, 0 fee + 2bps slip)",
             "", "Live params from signal/strategy.py. Walk-forward 90d/30d. "
             "Gate v1: PASS iff 1.5 <= half-life bars <= 12 and resid/ratio >= 6.",
             "", "| Pair | LB/Entry | Data window | Bars | In-sample net | Trades | MaxDD | "
             "OOS net | OOS DD | OOS trades | ADF(full) | HL(bars) | Resid/cost | Gate |",
             "|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for a, b, lb, entry in LEADERS:
        idx = data[a].index.intersection(data[b].index).sort_values()
        fa, fb = data[a].loc[idx], data[b].loc[idx]
        out, s = backtest.backtest_zscore_mean_reversion(
            fa, fb, lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
            notional_per_leg=50.0, require_reversion=True,
            fee_bps_per_leg=FEE_BPS, slippage_bps_per_leg=SLIP_BPS)
        folds, agg, _ = wf.walk_forward(fa, fb, **CANDIDATES, **FIXED)
        g = gate_metrics(out, s)
        gate = "PASS" if (1.5 <= g["hl"] <= 12 and g["ratio"] >= 6) else "FAIL"
        lines.append(
            f"| {a}/{b} | {lb}/{entry} | {idx[0].date()}->{idx[-1].date()} | {len(idx)} | "
            f"{s['total_pnl_usdt']:.2f} | {s['completed_trades_est']} | {s['max_drawdown_usdt']:.2f} | "
            f"{agg['oos_net']:.2f} | {agg['oos_max_dd']:.2f} | {agg['oos_trades']} | "
            f"{g['adf']:.2f} | {g['hl']:.1f} | {g['ratio']:.1f} | {gate} |")
        print(lines[-1], flush=True)
    lines += ["", "Pinned: re-run this script after engine/screen changes and diff the table.", ""]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "LEADERS_BASELINE.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("written to", path)


if __name__ == "__main__":
    main()
