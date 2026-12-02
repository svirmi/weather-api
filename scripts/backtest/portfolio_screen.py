import os, sys
sys.path.insert(0, '/home/ms/code/polymarket/weather-api/scripts/backtest')
import numpy as np
import pandas as pd
import backtest

CACHE = os.environ.get("BT_CACHE", "/tmp")
DAYS = 180
PAIRS = [
    ("XPT_USDT", "XPD_USDT", 30, 2.2),
    ("XAU_USDT", "SILVER_USDT", 60, 2.0),
    ("SILVER_USDT", "XPT_USDT", 90, 2.2),
    ("OP_USDT", "AVAX_USDT", 90, 2.4),
]

def load(s):
    p = os.path.join(CACHE, f'{s}_{DAYS}.csv')
    if os.path.exists(p):
        return pd.read_csv(p, index_col=0, parse_dates=True)
    d = backtest.fetch_mexc_4h_klines(s, days_back=DAYS)
    d.to_csv(p)
    return d

data = {}
for a, b, _, _ in PAIRS:
    for s in (a, b):
        if s not in data:
            data[s] = load(s)


# Independent runs (entry gating needs each pair's own z + position path)
runs = {}
for a, b, lb, entry in PAIRS:
    out, s = backtest.backtest_zscore_mean_reversion(
        data[a], data[b], lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
        notional_per_leg=50.0, require_reversion=True,
        fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0)
    runs[(a, b)] = out
    

idx = None
for out in runs.values():
    idx = out.index if idx is None else idx.intersection(out.index)


R = {k: v.loc[idx] for k, v in runs.items()}
keys = list(R.keys())
# shared beta_lag per pair from independent run
beta_lag = {k: R[k]["hedge_beta"].shift(1).fillna(1.0).clip(0.05, 20.0) for k in keys}
ret_a = {k: R[k]["close_a"].pct_change().fillna(0.0) for k in keys}
ret_b = {k: R[k]["close_b"].pct_change().fillna(0.0) for k in keys}
zabs = {k: R[k]["z_score"].abs() for k in keys}
indep_pos = {k: R[k]["position"] for k in keys}

def portfolio(max_pos):
    """Gate ENTRIES by top-K |z| rank; exits/stops always allowed. Exact PnL."""
    pos = {k: np.zeros(len(idx), dtype=int) for k in keys}
    cur = {k: 0 for k in keys}
    for i in range(len(idx)):
        # exits/stops first (always allowed)
        for k in keys:
            ip = indep_pos[k].iloc[i]
            if cur[k] != 0 and ip == 0:
                cur[k] = 0
        # entries wanted now (independent transitioned 0 -> +/-1)
        wanted = []
        for k in keys:
            if cur[k] == 0 and indep_pos[k].iloc[i] != 0:
                # confirm it is a fresh entry, not a held position
                prev_indep = indep_pos[k].iloc[i-1] if i > 0 else 0
                if prev_indep == 0:
                    wanted.append(k)
        # rank wanted by |z|, fill free slots
        in_use = sum(1 for k in keys if cur[k] != 0)
        slots = max_pos - in_use
        if slots > 0 and wanted:
            wanted.sort(key=lambda k: zabs[k].iloc[i], reverse=True)
            for k in wanted[:slots]:
                cur[k] = int(indep_pos[k].iloc[i])
        for k in keys:
            pos[k][i] = cur[k]
    posdf = pd.DataFrame(pos, index=idx)
    # exact PnL with proper lag + costs
    total = pd.Series(0.0, index=idx)
    costs = pd.Series(0.0, index=idx)
    rate = 2.0 / 10000.0
    for k in keys:
        a, b = k
        pp = posdf[k].shift(1).fillna(0.0)
        bl = beta_lag[k]
        gross = pp * (50.0 * ret_a[k] - 50.0 * bl * ret_b[k])
        to = pp.diff().abs().fillna(0.0)
        c = to * rate * (50.0 + 50.0 * bl)
        total += gross
        costs += c
    net = (total - costs).sum()
    cum = (total - costs).cumsum()
    dd = (cum - cum.cummax()).min()
    trades = sum(int((posdf[k].diff().abs().fillna(0) > 0).sum() // 2) for k in keys)
    overlap = int((((posdf[("XPT_USDT","XPD_USDT")] != 0)) & ((posdf[("SILVER_USDT","XPT_USDT")] != 0))).sum())
    maxsim = int((posdf != 0).sum(axis=1).max())
    return net, dd, trades, overlap, maxsim

lines = [
    "# Portfolio constraint report ($50/trade, 180d MEXC 4H)",
    "",
    "Entry gating by top-K |z| rank; exits/stops always allowed. "
    "PnL recomputed exactly on the constrained path (lagged positions, beta-scaled legs, 2bps slippage).",
    "",
    "| Max positions | Net | Max DD | Trades | XPT-overlap bars | Max simultaneous |",
    "|---:|---:|---:|---:|---:|---:|",
]
for mp in [1, 2, 4]:
    net, dd, tr, ov, mx = portfolio(mp)
    lines.append(f"| {mp} | {net:.2f} | {dd:.2f} | {tr} | {ov} | {mx} |")
    print(f"max_pos={mp}: net={net:.2f} dd={dd:.2f} trades={tr} xpt_overlap_bars={ov} max_simultaneous={mx}")
lines += ["", "Independent (unconstrained) sum: +24.53 net, -3.68 DD, 30 trades.", ""]
open("PORTFOLIO.md", "w").write("\n".join(lines) + "\n")
print("report written")
