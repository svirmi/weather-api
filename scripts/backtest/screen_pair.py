"""Run the same in-sample grid and walk-forward validation for any MEXC pair.

Usage: python screen_pair.py AVAX_USDT APT_USDT
"""

import argparse
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import coint_gate
import walk_forward as wf

CACHE = os.environ.get("BT_CACHE", "/tmp")


def load(symbol, days):
    path = os.path.join(CACHE, f"{symbol}_{days}.csv")
    if os.path.exists(path):
        return pd.read_csv(path, index_col=0, parse_dates=True)
    df = backtest.fetch_mexc_4h_klines(symbol, days_back=days)
    df.to_csv(path)
    return df


def run(a_symbol, b_symbol, days=180):
    a = load(a_symbol, days)
    b = load(b_symbol, days)
    print("bars", len(a), len(b), a.index[0], a.index[-1])

    lines = [
        f'# {a_symbol} / {b_symbol} backtest report', '',
        f'Symbols `{a_symbol}` / `{b_symbol}`, MEXC contract 4H, {days} days.', '',
        'Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 '
        'with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.', '',
        '## In-sample grid', '',
        '| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |',
        '|---:|---:|---:|---:|---:|---:|',
    ]
    last_out = None
    for lb in (30, 60, 120):
        for entry in (2.0, 2.4):
            out, s0 = backtest.backtest_zscore_mean_reversion(
                a, b, lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
                notional_per_leg=50.0, require_reversion=True,
                fee_bps_per_leg=0.0, slippage_bps_per_leg=0.0,
            )
            s2 = backtest.backtest_zscore_mean_reversion(
                a, b, lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
                notional_per_leg=50.0, require_reversion=True,
                fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0,
            )[1]
            last_out = out
            lines.append(
                f"| {lb} | {entry} | {s0['total_pnl_usdt']:.2f} | {s2['total_pnl_usdt']:.2f} | "
                f"{s0['completed_trades_est']} | {s0['max_drawdown_usdt']:.2f} |"
            )
            print("INS", lb, entry, s0["total_pnl_usdt"], s2["total_pnl_usdt"],
                  s0["completed_trades_est"], s0["max_drawdown_usdt"])

    diag = backtest.z_diagnostics(last_out, 120)
    lines += ['', '## Z diagnostics (lookback 120, entry 2.4)', '', '| Metric | Value |', '|---|---:|']
    for k in (
        "finite_z_bars", "z_mean", "z_median", "z_std", "gt_2.0", "lt_-2.0",
        "gt_3.5", "autocorr_lag1", "autocorr_lag6", "autocorr_lag18",
        "next_change_z_ge_2", "next_change_z_le_-2",
    ):
        lines.append(f"| {k} | {diag.get(k)} |")

    candidates = dict(lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4))
    fixed = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0, require_reversion=True)
    folds, agg, _ = wf.walk_forward(a, b, **candidates, **fixed)
    full = wf.in_sample_best(a, b, **candidates, **fixed)
    full_out, _ = backtest.backtest_zscore_mean_reversion(
        a, b, lookback=full["lookback"], entry_z=full["entry_z"], exit_z=0.0,
        stop_z=3.5, notional_per_leg=50.0, require_reversion=True,
        fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0)
    gate = coint_gate.evaluate(
        full_out["spread"].to_numpy(), float(full_out["std"].mean()),
        float(full_out["hedge_beta"].mean()), adf_stat_fn=backtest.adf_stat)
    print("GATE", gate)
    lines += [
        '', '## Cointegration pre-gate v1 (screening only)',
        f"ADF(full) {gate['adf_full']:.2f}, half-life {gate['half_life_bars']:.1f} bars, "
        f"resid {gate['resid_std_bps']:.1f} bps vs round-trip {gate['roundtrip_cost_bps']:.2f} bps "
        f"(ratio {gate['resid_cost_ratio']:.1f}). Verdict: {'PASS' if gate['pass'] else 'FAIL'}.",
    ]
    if gate["reasons"]:
        lines += ["Reasons: " + "; ".join(gate["reasons"])]
    lines += [
        '', '## Walk-forward (90d train / 30d test)', '',
        f"OOS net {agg['oos_net']:.2f}, DD {agg['oos_max_dd']:.2f}, "
        f"trades {agg['oos_trades']}, folds {agg['folds']}.",
        f"Full-sample best {full['lookback']}/{full['entry_z']} = "
        f"{full['summary']['total_pnl_usdt']:.2f}.", '',
        '| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |',
        '|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for f in folds:
        t = f["test"]
        lines.append(
            f"| {f['fold']} | {f['lookback']} | {f['entry_z']} | {f['train_net']:.2f} | "
            f"{t['net_pnl']:.2f} | {t['max_dd']:.2f} | {t['trades']} |"
        )
        print("FOLD", f)
    print("OOS", agg, "FULL", full["lookback"], full["entry_z"],
          full["summary"]["total_pnl_usdt"])

    path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), f"{a_symbol}_{b_symbol}.md"
    )
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("Report written to", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("--days", type=int, default=180)
    args = parser.parse_args()
    run(args.a, args.b, args.days)
