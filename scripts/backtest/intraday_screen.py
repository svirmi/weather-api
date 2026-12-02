import argparse
import os
import sys
import time
import urllib.request
import urllib.error

BASE = os.environ.get("RAWPROXY_URL", "https://p01--weather-api--cn5bkwlzyqr9.code.run")


def get(path, retries=5):
    for i in range(retries):
        try:
            with urllib.request.urlopen(BASE + path, timeout=30) as r:
                import json
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i + 1 < retries:
                time.sleep(1)
                continue
            raise
        except Exception:
            if i + 1 == retries:
                raise
            time.sleep(1)


def fetch_rows(symbol, frm, to):
    rows = []
    chunk = frm
    while chunk < to:
        nxt = min(to, chunk + 86399)
        rows.extend(_fetch_window(symbol, chunk, nxt))
        chunk = nxt + 1
    return rows


def _fetch_window(symbol, frm, to):
    rows, cursor = [], 0
    while True:
        q = (f"/api/v1/rows?symbol={symbol}&from={frm}&to={to}&order=asc&limit=5000"
             + (f"&cursor={cursor}" if cursor else ""))
        r = get(q)
        rows.extend(r["rows"])
        cursor = r.get("next_cursor", 0)
        if not cursor:
            break
    return rows


def minute_bars(rows):
    import pandas as pd
    df = pd.DataFrame(rows)
    df["bar"] = (df["ts"] // 60) * 60
    g = df.groupby("bar").last()
    return g[["bid", "ask"]].sort_index()


def backtest_intraday(bars_a, bars_b, lookback, entry_z, notional=50.0):
    import numpy as np
    idx = bars_a.index.intersection(bars_b.index).sort_values()
    A, B = bars_a.loc[idx], bars_b.loc[idx]
    mid_a = (A["bid"] + A["ask"]) / 2
    mid_b = (B["bid"] + B["ask"]) / 2
    la, lb = np.log(mid_a), np.log(mid_b)
    cov = la.rolling(lookback).cov(lb)
    var = lb.rolling(lookback).var().replace(0, np.nan)
    beta = (cov / var).where(lambda s: s > 0)
    alpha = la.rolling(lookback).mean() - beta * lb.rolling(lookback).mean()
    resid = la - (alpha + beta * lb)
    z = (resid - resid.rolling(lookback).mean()) / resid.rolling(lookback).std().replace(0, np.nan)

    pos, prev_z, entry = 0, float("nan"), None
    trades = []
    zv = z.to_numpy()
    for i in range(len(idx)):
        zval = zv[i]
        if not np.isfinite(zval):
            prev_z = float("nan")
            continue
        crossing = np.isfinite(prev_z)
        if pos == 0:
            if zval >= entry_z and crossing and zval < prev_z:
                pos = -1
                entry = (float(A["ask"].iloc[i]), float(B["bid"].iloc[i]), float(beta.iloc[i]))
            elif zval <= -entry_z and crossing and zval > prev_z:
                pos = 1
                entry = (float(A["bid"].iloc[i]), float(B["ask"].iloc[i]), float(beta.iloc[i]))
        elif pos == -1:
            if zval <= 0 or zval >= 3.5:
                trades.append(("S", entry, (float(A["bid"].iloc[i]), float(B["ask"].iloc[i]))))
                pos, entry = 0, None
        elif pos == 1:
            if zval >= 0 or zval <= -3.5:
                trades.append(("L", entry, (float(A["ask"].iloc[i]), float(B["bid"].iloc[i]))))
                pos, entry = 0, None
        prev_z = zval

    pnl, wins, holds, open_pos = 0.0, 0, [], pos
    for side, (ea, eb, bb), (xa, xb) in trades:
        ua, ub = notional / ea, (notional * bb) / eb
        if side == "S":  # short A @ask, long B @bid -> cover A @bid, sell B @ask
            p = -ua * (xa - ea) + ub * (xb - eb)
        else:            # long A @bid, short B @ask -> sell A @ask, cover B @bid
            p = ua * (xa - ea) - ub * (xb - eb)
        pnl += p
        wins += 1 if p > 0 else 0
    return trades, pnl, wins, open_pos


if __name__ == "__main__":
    import time as _t
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--pairs", default="XPTUSDT/XPDUSDT,XAUUSDT/XAGUSDT")
    args = ap.parse_args()
    now = int(_t.time())
    frm = now - args.days * 86400
    print("window", frm, now, flush=True)
    pairs = []
    for spec in args.pairs.split(","):
        a, b = spec.split("/")
        pairs.append((a, b, a.replace("USDT","") + "/" + b.replace("USDT","")))
    data = {}
    for a, b, _ in pairs:
        for s in (a, b):
            if s not in data:
                print("fetch", s, flush=True)
                data[s] = minute_bars(fetch_rows(s, frm, now))
                print("  bars:", len(data[s]), flush=True)
    for a, b, label in pairs:
        for lb in (60, 120, 240):
            for entry in (2.0, 2.4):
                tr, pnl, wins, op = backtest_intraday(data[a], data[b], lb, entry)
                print(f"{label} lb={lb} entry={entry}: trades={len(tr)} net={pnl:.2f} "
                      f"wins={wins} open_end={op} bars={len(data[a])}", flush=True)
