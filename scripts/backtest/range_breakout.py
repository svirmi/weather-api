"""Range-breakout entries on the pair spread vs z-score entries.

Entry on trailing-range breakout (short spread at new high, long at new low),
exit at trailing-mean cross, stop at 1.5x entry range. Walk-forward 90d/30d.
"""
"""Range-breakout on the pair spread vs z-score entries (Binance 4H, $50/trade).

Same rolling OLS residual as the validated strategy. Entry instead on
trailing-range breakout: short spread at new trailing high, long at new
trailing low; exit at trailing-mean cross; stop at 1.5x trailing range
beyond the entry extreme. Walk-forward 90d train / 30d test, fixed params.
"""
import os
import sys

sys.path.insert(0, '/home/ms/code/polymarket/weather-api/scripts/backtest')
import numpy as np
import pandas as pd
import backtest
import walk_forward as wf

CACHE = os.environ.get("BT_CACHE", "/tmp")
PAIRS = [
    ("XAUUSDT", "XAGUSDT", 60),
    ("XPTUSDT", "XPDUSDT", 30),
    ("XAGUSDT", "XPTUSDT", 90),
    ("OPUSDT", "AVAXUSDT", 90),
]
STOP_MULT = 1.5


def load(sym):
    for name in (f"BIN_{sym}_4h_365.csv", f"BIN_{sym}_4h_180.csv"):
        p = os.path.join(CACHE, name)
        if os.path.exists(p):
            df = pd.read_csv(p, index_col=0, parse_dates=True)
            df.index = pd.to_datetime(df.index, utc=True)
            return df
    raise FileNotFoundError(sym)


def spread_frame(a, b, lookback):
    al = pd.DataFrame({"a": a["close"], "b": b["close"]}).dropna().sort_index()
    la, lb = np.log(al["a"]), np.log(al["b"])
    cov = la.rolling(lookback).cov(lb)
    var = lb.rolling(lookback).var().replace(0, np.nan)
    beta = (cov / var).where(lambda s: s > 0)
    alpha = la.rolling(lookback).mean() - beta * lb.rolling(lookback).mean()
    al["resid"] = la - (alpha + beta * lb)
    al["beta"] = beta
    al["ret_a"] = al["a"].pct_change().fillna(0.0)
    al["ret_b"] = al["b"].pct_change().fillna(0.0)
    return al


def replay_range(al, lookback, STOP_MULT=1.5):
    """Returns positions series. Entry on trailing-range breakout."""
    r = al["resid"].to_numpy()
    n = len(r)
    pos = np.zeros(n, dtype=int)
    p, entry_px, entry_rng = 0, 0.0, 0.0
    for i in range(n):
        if i < lookback or not np.isfinite(r[i]):
            continue
        window = r[i - lookback + 1:i + 1]
        if not np.isfinite(window).all():
            continue
        lo, hi = window.min(), window.max()
        mid = (hi + lo) / 2
        rng = hi - lo
        if p == 0:
            if r[i] >= hi and rng > 0:
                p, entry_px, entry_rng = -1, r[i], rng
            elif r[i] <= lo and rng > 0:
                p, entry_px, entry_rng = 1, r[i], rng
        else:
            stop_dist = STOP_MULT * entry_rng if entry_rng > 0 else np.inf
            if p == -1:
                if r[i] <= mid or r[i] >= entry_px + stop_dist:
                    p = 0
            else:
                if r[i] >= mid or r[i] <= entry_px - stop_dist:
                    p = 0
        pos[i] = p
    return pd.Series(pos, index=al.index)


def pnl(al, positions, beta_lag):
    prev = positions.shift(1).fillna(0.0)
    gross = prev * (50.0 * al["ret_a"] - 50.0 * beta_lag * al["ret_b"])
    to = prev.diff().abs().fillna(0.0)
    costs = to * (2.0 / 10000.0) * (50.0 + 50.0 * beta_lag)
    net = gross - costs
    cum = net.cumsum()
    dd = (cum - cum.cummax()).min()
    trades = int((to > 0).sum() // 2)
    return net.sum(), dd, trades


data = {}
for a, b, _ in PAIRS:
    for s in (a, b):
        if s not in data:
            data[s] = load(s)

print("=== range-breakout, walk-forward 90d/30d ===", flush=True)
for a, b, lb in PAIRS:
    al = spread_frame(data[a], data[b], lb)
    beta_lag = al["beta"].shift(1).fillna(1.0)
    folds = wf.fold_windows(len(al))
    oos, alldd, alltr = [], [], 0
    details = []
    for idx, (trs, tee) in enumerate(folds, 1):
        seg = al.iloc[trs:tee]
        # entries only from in-window extremes: replay on segment with warmup from train tail
        start = max(0, trs - lb)
        w = al.iloc[start:tee]
        # recompute positions on window (approx: same rule)
        rw = w["resid"].rolling(lb)
        # simple: replay over window
        import pandas as pd_  # noqa
        r = w["resid"].to_numpy()
        p, entry_px, entry_rng = 0, 0.0, 0.0
        pp = np.zeros(len(w), dtype=int)
        for i in range(len(w)):
            if i < lb or not np.isfinite(r[i]):
                pp[i] = p
                continue
            window = r[i - lb + 1:i + 1]
            if not np.isfinite(window).all():
                pp[i] = p
                continue
            lo, hi = window.min(), window.max()
            mid = (hi + lo) / 2
            rng = hi - lo
            if p == 0:
                if r[i] >= hi and rng > 0:
                    p, entry_px, entry_rng = -1, r[i], rng
                elif r[i] <= lo and rng > 0:
                    p, entry_px, entry_rng = 1, r[i], rng
            else:
                sd = STOP_MULT * entry_rng if entry_rng > 0 else np.inf
                if p == -1 and (r[i] <= mid or r[i] >= entry_px + sd):
                    p = 0
                elif p == 1 and (r[i] >= mid or r[i] <= entry_px - sd):
                    p = 0
            pp[i] = p
        pos = pd.Series(pp, index=w.index)
        test_pos = pos.iloc[trs - start:]
        # pnl over test slice with lagged position
        prev = test_pos.shift(1).fillna(0.0)
        seg_al = al.loc[test_pos.index]
        gross = prev.values * (50.0 * seg_al["ret_a"].to_numpy() - 50.0 * beta_lag.loc[test_pos.index].to_numpy() * seg_al["ret_b"].to_numpy())
        to = prev.diff().abs().fillna(0.0)
        costs = to * (2.0 / 10000.0) * (50.0 + 50.0 * beta_lag.loc[test_pos.index].to_numpy())
        net = (gross - costs).sum()
        cum = (gross - costs).cumsum()
        dd = (cum - cum.cummax()).min()
        tr = int((to > 0).sum() // 2)
        oos.append(net)
        alldd.append(dd)
        alltr += tr
        details.append(f"fold{idx}: {net:.2f} dd {dd:.2f} n={tr}")
    print(f"{a}/{b} lb={lb}: OOS net={sum(oos):.2f} worstDD={min(alldd):.2f} trades={alltr} folds={len(folds)}", flush=True)
    for d in details:
        print("   ", d, flush=True)
