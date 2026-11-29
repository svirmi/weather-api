"""Screen supported pairs with the selected mean-reversion strategy.

Uses cached 180d 4H MEXC klines when available; otherwise fetches them.
Writes PAIR_SCREEN.md next to this file.
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest

CACHE = os.environ.get("BT_CACHE", "/tmp")
DAYS = 180
SYMBOLS = ["XAU_USDT", "SILVER_USDT", "XPT_USDT", "XPD_USDT", "COPPER_USDT"]
PAIRS = [
    ("XAU_USDT", "SILVER_USDT"),
    ("XPT_USDT", "XPD_USDT"),
    ("XPT_USDT", "COPPER_USDT"),
    ("XAU_USDT", "COPPER_USDT"),
    ("SILVER_USDT", "COPPER_USDT"),
]


def load(symbol):
    path = os.path.join(CACHE, f"{symbol}_{DAYS}.csv")
    if os.path.exists(path):
        return pd.read_csv(path, index_col=0, parse_dates=True)
    df = backtest.fetch_mexc_4h_klines(symbol, days_back=DAYS)
    df.to_csv(path)
    return df


def run():
    data = {s: load(s) for s in SYMBOLS}
    rows = []
    for a, b in PAIRS:
        for lb in (60, 120):
            out, summary = backtest.backtest_zscore_mean_reversion(
                data[a], data[b], lookback=lb, entry_z=2.0, exit_z=0.0,
                stop_z=3.5, notional_per_leg=1000.0, require_reversion=True,
                fee_bps_per_leg=0.0, slippage_bps_per_leg=0.0,
            )
            with_slip = backtest.backtest_zscore_mean_reversion(
                data[a], data[b], lookback=lb, entry_z=2.0, exit_z=0.0,
                stop_z=3.5, notional_per_leg=1000.0, require_reversion=True,
                fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0,
            )[1]
            diag = backtest.z_diagnostics(out, lb)
            rows.append({
                "pair": f"{a} / {b}", "lookback": lb,
                "net": summary["total_pnl_usdt"],
                "net_slip2": with_slip["total_pnl_usdt"],
                "trades": summary["completed_trades_est"],
                "dd": summary["max_drawdown_usdt"],
                "beta": summary["mean_hedge_beta"],
                "zmean": diag["z_mean"],
                "zac1": diag["autocorr_lag1"],
            })

    by60 = {r["pair"]: r for r in rows if r["lookback"] == 60}
    by120 = {r["pair"]: r for r in rows if r["lookback"] == 120}
    ranked = []
    for pair, r in by60.items():
        other = by120[pair]
        robust = r["net"] > 0 and other["net"] > 0
        ranked.append((robust, r["net"], pair, r, other))
    ranked.sort(reverse=True)

    lines = [
        "# Pair screening report",
        "",
        "Same strategy for every pair: rolling OLS hedge-ratio residual of log(A) on log(B), "
        "lookback 60 bars (robustness check 120), entry |z|>2.0 with crossing-back confirmation, "
        "exit at z=0, stop ±3.5, no fees (slippage 2bps shown separately).",
        "",
        "| Pair | LB | Net (0 cost) | Net (2bps slip) | Trades | Max DD | Beta | mean z | z AC1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['pair']} | {r['lookback']} | {r['net']:.2f} | {r['net_slip2']:.2f} | "
            f"{r['trades']} | {r['dd']:.2f} | {r['beta']:.3f} | {r['zmean']:.3f} | {r['zac1']:.3f} |"
        )
    lines += [
        "", "## Ranking (lookback 60, robust = positive at both 60 and 120)", "",
        "| Rank | Pair | Robust | Net 60 | Net 120 | Net/DD |",
        "|---:|---|---|---:|---:|---:|",
    ]
    for i, (robust, net, pair, r, other) in enumerate(ranked, 1):
        ratio = net / abs(r["dd"]) if r["dd"] else 0
        lines.append(
            f"| {i} | {pair} | {'yes' if robust else 'no'} | {net:.2f} | "
            f"{other['net']:.2f} | {ratio:.2f} |"
        )
    lines += [
        "", "Caveats: one in-sample 180-day window, MEXC 4H klines, no funding/borrow, "
        "parameters not walk-forward validated.", "",
    ]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PAIR_SCREEN.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("Report written to", path)
    for i, (robust, net, pair, r, other) in enumerate(ranked, 1):
        print(i, pair, "robust" if robust else "unstable", net, other["net"])


if __name__ == "__main__":
    run()
