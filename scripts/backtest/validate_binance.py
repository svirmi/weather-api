"""Validate the 4H mean-reversion strategy on Binance USDT-M klines (same venue as live).

Fetches public 4H klines (no auth), aligns each pair by timestamp, then runs
anchored walk-forward validation (90d train / 30d test, full parameter grid).
Writes BINANCE_VALIDATION.md next to this file.

Differences vs MEXC-based screens: kline CLOSE is used (no bid/ask in klines),
and histories start when each contract listed (XPT/XPD ~Jan-30, XAG ~Jan-07).
"""
import argparse
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

import walk_forward as wf

BASE = "https://fapi.binance.com"
CACHE = os.environ.get("BT_CACHE", "/tmp")
PAIRS = [
    ("XAUUSDT", "XAGUSDT"),
    ("XPTUSDT", "XPDUSDT"),
    ("XAGUSDT", "XPTUSDT"),
    ("OPUSDT", "AVAXUSDT"),
]


def fetch(symbol, interval="4h", days=365):
    path = os.path.join(CACHE, f"BIN_{symbol}_{interval}_{days}.csv")
    if os.path.exists(path):
        return pd.read_csv(path, index_col=0, parse_dates=True)
    end = int(time.time() * 1000)
    start = end - days * 86400 * 1000
    rows, cursor = [], start
    while cursor < end:
        url = (f"{BASE}/fapi/v1/klines?symbol={symbol}&interval={interval}"
               f"&startTime={cursor}&endTime={end}&limit=1000")
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
        if not data:
            break
        rows.extend(data)
        cursor = data[-1][0] + 1
        time.sleep(0.2)
    df = pd.DataFrame(rows, columns=["ot", "o", "h", "l", "c", "v", "ct",
                                     "qv", "n", "tbv", "tbq", "x"])
    df["timestamp"] = pd.to_datetime(df["ot"], unit="ms", utc=True)
    df = df.set_index("timestamp").sort_index()
    out = pd.DataFrame({"close": df["c"].astype(float)})
    out.to_csv(path)
    return out


def frame(df):
    cols = ["close", "open", "high", "low"]
    return pd.DataFrame({c: df["close"] for c in cols})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--pairs", default=",".join(f"{a}/{b}" for a, b in PAIRS))
    args = parser.parse_args()

    data = {}
    for a, b in [p.split("/") for p in args.pairs.split(",")]:
        for s in (a, b):
            if s not in data:
                data[s] = fetch(s, days=args.days)
                print(s, len(data[s]), data[s].index[0].date(),
                      "->", data[s].index[-1].date(), flush=True)

    rows = []
    for a, b in [p.split("/") for p in args.pairs.split(",")]:
        idx = data[a].index.intersection(data[b].index).sort_values()
        fa = frame(data[a].loc[idx])
        fb = frame(data[b].loc[idx])
        print(f"{a}/{b}: aligned bars={len(fa)} from {fa.index[0].date()} "
              f"to {fa.index[-1].date()}", flush=True)
        folds, agg, _ = wf.walk_forward(
            fa, fb, lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4),
            fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0, require_reversion=True)
        print(f"{a}/{b}: OOS net={agg['oos_net']:.2f} dd={agg['oos_max_dd']:.2f} "
              f"trades={agg['oos_trades']} folds={agg['folds']}", flush=True)
        for f in folds:
            print(f"   fold{f['fold']}: {f['lookback']}/{f['entry_z']} "
                  f"train={f['train_net']:.2f} test={f['test']['net_pnl']:.2f} "
                  f"dd={f['test']['max_dd']:.2f} n={f['test']['trades']}", flush=True)
        rows.append((f"{a} / {b}", folds, agg))

    lines = [
        "# Binance-venue validation (public 4H klines, $50/trade, 2bps slip)",
        "",
        "Same strategy and walk-forward harness as the MEXC screens, but on "
        "Binance USDT-M data — the venue the live engine trades. Kline closes "
        "stand in for asks (klines carry no bid/ask). Contract listing dates "
        "bound history length (XPT/XPD ~Jan-30, XAG ~Jan-07).",
        "",
        "| Pair | Aligned bars | OOS net | OOS DD | OOS trades | Folds |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label, folds, agg in rows:
        n = sum(f["test"]["bars"] for f in folds)
        lines.append(f"| {label} | {n} | {agg['oos_net']:.2f} | "
                     f"{agg['oos_max_dd']:.2f} | {agg['oos_trades']} | {agg['folds']} |")
    lines += ["", "## Per-fold detail", ""]
    for label, folds, agg in rows:
        lines.append(f"### {label}")
        lines.append("| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |")
        lines.append("|---:|---:|---:|---:|---:|---:|---:|")
        for f in folds:
            t = f["test"]
            lines.append(f"| {f['fold']} | {f['lookback']} | {f['entry_z']} | "
                         f"{f['train_net']:.2f} | {t['net_pnl']:.2f} | {t['max_dd']:.2f} | {t['trades']} |")
        lines.append("")
    lines += ["Caveats: kline closes, not asks; no funding; OOS trade counts are "
              "small (1-22 per pair).", ""]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "BINANCE_VALIDATION.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("Report written to", path)


if __name__ == "__main__":
    main()
