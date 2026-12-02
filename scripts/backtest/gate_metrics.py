"""Cointegration gate metrics for leaders + rejects (calibration pass).

For each pair at its live/candidate lookback: full-sample ADF, half-life,
residual std (bps), round-trip cost (bps of leg notional) — to calibrate a
gate that leaders PASS and rejects FAIL.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest

CACHE = os.environ.get("BT_CACHE", "/tmp")
FEE_BPS, SLIP_BPS = 0.0, 2.0

# (a, b, lookback, label); lookback = live/candidate LB for the pair
CASES = [
    ("XAU_USDT", "SILVER_USDT", 60, "LEADER XAU/XAG"),
    ("XPT_USDT", "XPD_USDT", 30, "LEADER XPT/XPD"),
    ("OP_USDT", "AVAX_USDT", 90, "LEADER OP/AVAX"),
    ("SILVER_USDT", "XPT_USDT", 90, "REJECT? XAG/XPT"),
    ("SILVER_USD1", "SILVER_USDT", 120, "REJECT Ag/Ag"),
    ("KOSTOCK_USDT", "PEPSTOCK_USDT", 120, "REJECT KO/PEP"),
    ("UKOIL_USDT", "USOIL_USDT", 30, "REJECT Brent/WTI"),
    ("ADA_USDT", "SOL_USDT", 120, "REJECT ADA/SOL"),
    ("LTC_USDT", "ALGO_USDT", 60, "REJECT LTC/ALGO"),
    ("SPY_USDT", "QQQSTOCK_USDT", 60, "REJECT SPY/QQQ"),
    ("GLD_USDT", "XAU_USDT", 60, "REJECT GLD/XAU"),
]


def load(symbol):
    for days in (180,):
        path = os.path.join(CACHE, f"{symbol}_{days}.csv")
        if os.path.exists(path):
            df = pd.read_csv(path, index_col=0, parse_dates=True)
            df.index = pd.to_datetime(df.index, utc=True)
            return df
    raise FileNotFoundError(symbol)


def main():
    data = {}
    for a, b, _, _ in CASES:
        for s in (a, b):
            if s not in data:
                data[s] = load(s)
    print(f"{'case':22s} {'bars':>5s} {'adf':>7s} {'hl_bars':>8s} {'resid_bps':>10s} {'rtcost':>7s} {'ratio':>6s} {'net':>7s} {'ntrd':>5s}")
    for a, b, lb, label in CASES:
        da, db = data[a], data[b]
        idx = da.index.intersection(db.index).sort_values()
        fa, fb = da.loc[idx], db.loc[idx]
        out, s = backtest.backtest_zscore_mean_reversion(
            fa, fb, lookback=lb, entry_z=2.0, exit_z=0.0, stop_z=3.5,
            notional_per_leg=50.0, require_reversion=True,
            fee_bps_per_leg=FEE_BPS, slippage_bps_per_leg=SLIP_BPS)
        resid = out["spread"].dropna().to_numpy()
        adf = backtest.adf_stat(resid[-lb:]) if len(resid) >= lb else math.nan
        # half-life on full residual via AR(1)
        x, y = resid[:-1], resid[1:]
        xv = x - x.mean()
        denom = float((xv ** 2).sum())
        ar1 = float((xv * (y - y.mean())).sum() / denom) if denom > 0 else math.nan
        hl = -math.log(2) / math.log(ar1) if 0 < ar1 < 1 else math.nan
        resid_std_bps = float(out["std"].mean() * 1e4)
        beta = s.get("mean_hedge_beta", 1.0)
        # round-trip cost in bps of $50 leg: 2 flips * rate * (Na+Nb)/Na
        rt_bps = 2 * (FEE_BPS + SLIP_BPS) * (1 + beta)
        ratio = resid_std_bps / rt_bps if rt_bps > 0 else math.nan
        print(f"{label:22s} {len(idx):5d} {adf:7.2f} {hl:8.1f} {resid_std_bps:10.1f} {rt_bps:7.2f} {ratio:6.1f} {s['total_pnl_usdt']:7.2f} {s['completed_trades_est']:5d}")


if __name__ == "__main__":
    main()
