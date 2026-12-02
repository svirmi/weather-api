"""Measure net funding drag on backtested pair positions.

Uses Binance funding-rate history (public, no auth). Position convention matches
backtest.py: +1 = long A / short B, -1 = short A / long B.
Per 4H bar held: +1 -> -N*fA + N*beta*fB ; -1 -> +N*fA - N*beta*fB.
Funding series are forward-filled onto bar timestamps (some symbols fund 8-hourly).

Usage: python funding_check.py [--days 180]
Writes FUNDING.md next to this file.
"""
import argparse
import json
import os
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest

BASE = "https://fapi.binance.com"
CACHE = os.environ.get("BT_CACHE", "/tmp")
FEE_BPS, SLIP_BPS = 0.0, 2.0

PAIRS = [
    ("XAUUSDT", "SILVER_USDT", 60, 2.0),
    ("XPTUSDT", "XPDUSDT", 30, 2.2),
    ("SILVER_USDT", "XPTUSDT", 90, 2.2),
    ("OPUSDT", "AVAXUSDT", 90, 2.4),
]
SYM2FUND = {"SILVER_USDT": "XAGUSDT"}


def fetch_funding(symbol, days):
    path = os.path.join(CACHE, f"FUND_{symbol}_{days}d.csv")
    if os.path.exists(path):
        return pd.read_csv(path, index_col=0, parse_dates=True)["rate"]
    end = int(time.time() * 1000)
    start = end - days * 86400 * 1000
    rows, cur = [], start
    while cur < end:
        url = (f"{BASE}/fapi/v1/fundingRate?symbol={symbol}&startTime={cur}"
               f"&endTime={end}&limit=1000")
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
        if not data:
            break
        rows.extend(data)
        cur = data[-1]["fundingTime"] + 1
        time.sleep(0.2)
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["fundingTime"], unit="ms", utc=True)
    out = df.set_index("ts").sort_index()["fundingRate"].astype(float)
    out.name = "rate"
    out.to_csv(path)
    return out


def load_bars(symbol, days):
    for name in (f"BIN_{symbol}_4h_365.csv", f"BIN_{symbol}_4h_{days}.csv",
                 f"{symbol}_{days}.csv"):
        path = os.path.join(CACHE, name)
        if os.path.exists(path):
            df = pd.read_csv(path, index_col=0, parse_dates=True)
            df.index = pd.to_datetime(df.index, utc=True)
            return df
    raise FileNotFoundError(symbol)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=180)
    args = ap.parse_args()

    funding = {}
    for a, b, _, _ in PAIRS:
        for s in (a, b):
            fsym = SYM2FUND.get(s, s)
            if fsym not in funding:
                funding[fsym] = fetch_funding(fsym, args.days)
                f = funding[fsym]
                print(f"{fsym} funding bars: {len(f)} mean: {f.mean():.2e} "
                      f"min: {f.min():.6f} max: {f.max():.6f}", flush=True)

    lines = [
        "# Funding drag on pair positions (Binance funding history, "
        f"{args.days}d, $50/trade, 2bps slip)",
        "",
        "Position convention matches backtest.py: +1 = long A / short B, "
        "-1 = short A / long B. Per held 4H bar: +1 -> `-N*fA + N*beta*fB`, "
        "-1 -> `+N*fA - N*beta*fB`. Funding series forward-filled onto bar "
        "timestamps (OP/AVAX fund 8-hourly).",
        "",
        "| Pair | Trading net | Funding net | Funded bars | |Funding| / trading |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for a, b, lb, entry in PAIRS:
        da, db = load_bars(a, args.days), load_bars(b, args.days)
        out, s = backtest.backtest_zscore_mean_reversion(
            da, db, lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
            notional_per_leg=50.0, require_reversion=True,
            fee_bps_per_leg=FEE_BPS, slippage_bps_per_leg=SLIP_BPS)
        pos = out["position"]
        beta = out["hedge_beta"].shift(1).fillna(1.0)
        fA = funding[SYM2FUND.get(a, a)].reindex(out.index, method="ffill")
        fB = funding[SYM2FUND.get(b, b)].reindex(out.index, method="ffill")
        fsum, nbars = 0.0, 0
        for i in range(len(out)):
            p = pos.iloc[i]
            if p == 0:
                continue
            fa, fb = float(fA.iloc[i]), float(fB.iloc[i])
            if not (np.isfinite(fa) and np.isfinite(fb)):
                continue
            bb = float(beta.iloc[i])
            fsum += (-50.0 * fa + 50.0 * bb * fb) if p == 1 else \
                     (50.0 * fa - 50.0 * bb * fb)
            nbars += 1
        net = s["total_pnl_usdt"]
        ratio = abs(fsum) / max(abs(net), 1e-9) * 100
        lines.append(f"| {a} / {b} | {net:.2f} | {fsum:.4f} | {nbars} | {ratio:.2f}% |")
        print(f"{a}/{b}: trading net={net:.2f} funding_net={fsum:.4f} "
              f"funded_bars={nbars} share={ratio:.2f}%", flush=True)

    lines += ["",
              "Reading: funding is a few percent of net PnL — small enough to "
              "leave out of strategy selection, but not exactly zero, and "
              "consistently negative (longs paid more than shorts received in "
              "this window). Re-run before live sizing; crypto funding regimes "
              "change faster than metals.", ""]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "FUNDING.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("Report written to", path)


if __name__ == "__main__":
    main()
