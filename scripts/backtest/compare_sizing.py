"""Compare beta-sized vs equal-dollar legs on the live pairs (Binance 4H).

Beta sizing (current): leg A gets $50, leg B gets beta * $50, using the
lagged rolling hedge beta. Equal-dollar: each leg gets $50, so PnL is the
raw 1:1 ratio return. Entries, exits and z-scores are identical in both arms;
only position sizing changes.

Writes SIZING_COMPARISON.md values to stdout. Uses Binance USDT-M 4H klines
and the anchored walk-forward grid in walk_forward.py.
"""

import itertools
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import backtest
import validate_binance as vb
import walk_forward as wf

FEE_BPS = 0.0
SLIP_BPS = 2.0
NOTIONAL = 50.0
STOP_Z = 3.5
EXIT_Z = 0.0
COST_RATE = (FEE_BPS + SLIP_BPS) / 10000.0

PAIR_CONFIGS = [
    ("XPT-XPD", "XPTUSDT", "XPDUSDT", 30, 2.2),
    ("OP-AVAX", "OPUSDT", "AVAXUSDT", 90, 2.4),
    ("OP-APT", "OPUSDT", "APTUSDT", 30, 2.0),
    ("OP-NEAR", "OPUSDT", "NEARUSDT", 90, 2.0),
]


def load_pair(a, b):
    da = vb.fetch(a, days=365)
    db = vb.fetch(b, days=365)
    idx = da.index.intersection(db.index).sort_values()
    cut = pd.Timestamp.now(tz="UTC").floor("4h")  # exclude forming bucket
    idx = idx[idx < cut]
    return da.loc[idx], db.loc[idx]


def sizing_pnl(out, sizing):
    """Return pnl, gross and cost series for the requested sizing."""
    if sizing == "beta":
        return out["pnl"], out["gross_pnl"], out["costs"]
    prev_pos = out["position"].shift(1).fillna(0.0)
    turnover = prev_pos.diff().abs().fillna(0.0)
    gross = prev_pos * NOTIONAL * (out["ret_a"] - out["ret_b"])
    costs = turnover * COST_RATE * (2.0 * NOTIONAL)
    return gross - costs, gross, costs


def run_bt(da, db, lookback, entry_z, sizing):
    out, summary = backtest.backtest_zscore_mean_reversion(
        da, db,
        lookback=lookback,
        entry_z=entry_z,
        exit_z=EXIT_Z,
        stop_z=STOP_Z,
        notional_per_leg=NOTIONAL,
        require_reversion=True,
        fee_bps_per_leg=FEE_BPS,
        slippage_bps_per_leg=SLIP_BPS,
    )
    pnl, gross, costs = sizing_pnl(out, sizing)
    out = out.copy()
    out["_pnl"] = pnl
    out["_gross"] = gross
    out["_costs"] = costs
    return out, summary


def segment(out, start, end):
    seg = out.iloc[start:end]
    pnl = seg["_pnl"]
    cum = pnl.cumsum()
    dd = cum - cum.cummax()
    pos = seg["position"].fillna(0)
    prev = pos.shift(1).fillna(0)
    entries = int(((pos != 0) & (pos != prev)).sum())
    return {
        "net": round(float(pnl.sum()), 2),
        "gross": round(float(seg["_gross"].sum()), 2),
        "costs": round(float(seg["_costs"].sum()), 2),
        "dd": round(float(dd.min()), 2),
        "trades": entries,
        "bars": int(len(seg)),
    }


def full_metrics(out):
    return segment(out, 0, len(out))


def walk_forward_sizing(da, db, sizing):
    n = min(len(da), len(db))
    folds = wf.fold_windows(n, 90, 30, 6)
    fold_rows = []
    oos_parts = []
    for fold_idx, (train_end, test_end) in enumerate(folds, 1):
        best = None
        for lb, ez in itertools.product(wf.LOOKBACKS, wf.ENTRIES):
            out, _ = run_bt(da.iloc[:train_end], db.iloc[:train_end], lb, ez, sizing)
            m = full_metrics(out)
            score = m["net"] / max(abs(m["dd"]), wf.MIN_DD_FLOOR_USDT)
            cand = {"lookback": lb, "entry_z": ez, "train_score": score, "train": m}
            if best is None or cand["train_score"] > best["train_score"]:
                best = cand
        out, _ = run_bt(da, db, best["lookback"], best["entry_z"], sizing)
        oos_parts.append(out["_pnl"].iloc[train_end:test_end])
        fold_rows.append({
            "fold": fold_idx,
            "lookback": best["lookback"],
            "entry_z": best["entry_z"],
            "train_score": best["train_score"],
            "train_net": best["train"]["net"],
            "test": segment(out, train_end, test_end),
        })
    oos = pd.concat(oos_parts) if oos_parts else pd.Series(dtype=float)
    cum = oos.cumsum()
    dd = cum - cum.cummax()
    agg = {
        "oos_net": round(float(oos.sum()), 2),
        "oos_dd": round(float(dd.min()), 2),
        "oos_trades": sum(f["test"]["trades"] for f in fold_rows),
        "folds": len(fold_rows),
        "positive_folds": sum(1 for f in fold_rows if f["test"]["net"] > 0),
        "worst_fold": round(min((f["test"]["net"] for f in fold_rows), default=0.0), 2),
    }
    return fold_rows, agg


def main():
    print(f"Cost model: fee={FEE_BPS}bps/leg, slip={SLIP_BPS}bps/leg, "
          f"${NOTIONAL}/leg, stop={STOP_Z}, exit={EXIT_Z}")
    print(f"Generated at {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
    data = {}
    for pair, a, b, lb, ez in PAIR_CONFIGS:
        da, db = load_pair(a, b)
        data[pair] = (da, db)
        print(f"DATA {pair}: {len(da)} aligned bars {da.index[0]} -> {da.index[-1]}")

    for pair, a, b, lb, ez in PAIR_CONFIGS:
        da, db = data[pair]
        print(f"\n=== {pair} live config {lb}/{ez} ===")
        for sizing in ("beta", "equal"):
            t0 = time.time()
            out, _ = run_bt(da, db, lb, ez, sizing)
            full = full_metrics(out)
            last_ts = out.index[-1]
            recent = {}
            for days in (60, 30):
                start_idx = int(out.index.searchsorted(
                    last_ts - pd.Timedelta(days=days), side="left"))
                recent[days] = segment(out, start_idx, len(out))
            folds, agg = walk_forward_sizing(da, db, sizing)
            print(
                f"  {sizing:5s} FULL net={full['net']:+.2f} gross={full['gross']:+.2f} "
                f"costs={full['costs']:.2f} dd={full['dd']:+.2f} trades={full['trades']} | "
                f"60d net={recent[60]['net']:+.2f} dd={recent[60]['dd']:+.2f} | "
                f"30d net={recent[30]['net']:+.2f} | "
                f"WF OOS net={agg['oos_net']:+.2f} dd={agg['oos_dd']:+.2f} "
                f"trades={agg['oos_trades']} folds={agg['positive_folds']}/{agg['folds']} "
                f"worst={agg['worst_fold']:+.2f} ({time.time()-t0:.1f}s)"
            )
            for f in folds:
                t = f["test"]
                print(
                    f"      fold {f['fold']}: {f['lookback']}/{f['entry_z']} "
                    f"train_net={f['train_net']:+.2f} test_net={t['net']:+.2f} "
                    f"dd={t['dd']:+.2f} trades={t['trades']}"
                )


if __name__ == "__main__":
    main()
