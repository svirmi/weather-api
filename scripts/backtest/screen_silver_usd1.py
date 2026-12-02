"""Screen SILVER_USD1 + SILVER_USDT pairs: in-sample grid + walk-forward.
Same strategy/harness as screen_pair.py / batch_screen.py.
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import backtest
import walk_forward as wf

CACHE = os.environ.get("BT_CACHE", "/tmp")
DAYS = 180
PAIRS = [
    ("SILVER_USD1", "SILVER_USDT"),
    ("XAU_USDT", "SILVER_USD1"),
    ("XAU_USDT", "SILVER_USDT"),
    ("SILVER_USD1", "XPT_USDT"),
    ("SILVER_USDT", "XPT_USDT"),
    ("SILVER_USD1", "XPD_USDT"),
    ("SILVER_USDT", "XPD_USDT"),
]
CANDIDATES = dict(lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4))
FIXED = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0, require_reversion=True)


def load(symbol):
    path = os.path.join(CACHE, f"{symbol}_{DAYS}.csv")
    if os.path.exists(path):
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        df.index = pd.to_datetime(df.index, utc=True)
        return df
    print(f"fetching {symbol} ...", flush=True)
    df = backtest.fetch_mexc_4h_klines(symbol, days_back=DAYS)
    df.to_csv(path)
    return df


def main():
    data = {}
    for a, b in PAIRS:
        for s in (a, b):
            if s not in data:
                data[s] = load(s)
                print(f"{s}: bars={len(data[s])} {data[s].index[0]} -> {data[s].index[-1]}", flush=True)
    rows = []
    for a, b in PAIRS:
        da, db = data[a], data[b]
        best_in = None
        ins_detail = []
        for lb, entry in itertools.product((30, 60, 120), (2.0, 2.4)):
            _, s = backtest.backtest_zscore_mean_reversion(
                da, db, lookback=lb, entry_z=entry, exit_z=0.0, stop_z=3.5,
                notional_per_leg=50.0, require_reversion=True,
                fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0)
            ins_detail.append((lb, entry, s["total_pnl_usdt"], s["completed_trades_est"], s["max_drawdown_usdt"]))
            cand = (s["total_pnl_usdt"], lb, entry, s["max_drawdown_usdt"])
            if best_in is None or cand[0] > best_in[0]:
                best_in = cand
        folds, agg, _ = wf.walk_forward(da, db, **CANDIDATES, **FIXED)
        full = wf.in_sample_best(da, db, **CANDIDATES, **FIXED)
        rows.append({"pair": f"{a}/{b}", "bars": min(len(da), len(db)),
                     "ins": ins_detail, "ins_net": best_in[0],
                     "ins_params": f"{best_in[1]}/{best_in[2]}",
                     "oos_net": agg["oos_net"], "oos_dd": agg["oos_max_dd"],
                     "oos_trades": agg["oos_trades"], "folds": folds,
                     "full": f"{full['lookback']}/{full['entry_z']}",
                     "full_net": full["summary"]["total_pnl_usdt"]})
        r = rows[-1]
        print(f"{r['pair']}: ins_best={r['ins_net']:.2f}@{r['ins_params']} "
              f"OOS={r['oos_net']:.2f} DD={r['oos_dd']:.2f} n={r['oos_trades']} folds={agg['folds']}", flush=True)
        for f in folds:
            t = f["test"]
            print(f"   fold{f['fold']}: {f['lookback']}/{f['entry_z']} train={f['train_net']:.2f} "
                  f"test={t['net_pnl']:.2f} dd={t['max_dd']:.2f} n={t['trades']}", flush=True)

    lines = ["# SILVER_USD1 / SILVER_USDT pair screen (MEXC 4H, 180d, $50/trade, 2bps slip)",
             "", "Same strategy + walk-forward harness as screen_pair.py / UNTESTED_PAIRS_SCREEN.md: "
             "rolling OLS residual of log(A) on log(B), crossing-back entries, exit z=0, stop +/-3.5. "
             "In-sample grid LB 30/60/120 x entry 2.0/2.4. Walk-forward 90d train / 30d test, "
             "grid LB 30/60/90/120 x entry 1.8/2.0/2.2/2.4.", "",
             "| Pair | Bars | Best in-sample (net @ params) | OOS net | OOS DD | OOS trades | Full-sample best | Params chosen by folds |",
             "|---|---:|---|---:|---:|---:|---|---|"]
    for r in rows:
        chosen = sorted({f"{f['lookback']}/{f['entry_z']}" for f in r["folds"]})
        lines.append(f"| {r['pair']} | {r['bars']} | {r['ins_net']:.2f} @ {r['ins_params']} | "
                     f"{r['oos_net']:.2f} | {r['oos_dd']:.2f} | {r['oos_trades']} | "
                     f"{r['full']} ({r['full_net']:.2f}) | {', '.join(chosen)} |")
    lines += ["", "## Per-pair detail", ""]
    for r in rows:
        lines.append(f"### {r['pair']}")
        lines.append(f"In-sample best {r['ins_params']} = {r['ins_net']:.2f}. "
                     f"OOS net {r['oos_net']:.2f}, DD {r['oos_dd']:.2f}, trades {r['oos_trades']}. "
                     f"Full-sample best {r['full']} = {r['full_net']:.2f}.")
        lines.append("")
        lines.append("| LB | Entry | In-sample net | Trades | MaxDD |")
        lines.append("|---:|---:|---:|---:|---:|")
        for lb, entry, net, tr, dd in r["ins"]:
            lines.append(f"| {lb} | {entry} | {net:.2f} | {tr} | {dd:.2f} |")
        lines.append("")
        lines.append("| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |")
        lines.append("|---:|---:|---:|---:|---:|---:|---:|")
        for f in r["folds"]:
            t = f["test"]
            lines.append(f"| {f['fold']} | {f['lookback']} | {f['entry_z']} | {f['train_net']:.2f} | "
                         f"{t['net_pnl']:.2f} | {t['max_dd']:.2f} | {t['trades']} |")
        lines.append("")
    lines += ["Caveats: one 180d in-sample window; MEXC 4H klines (closes, not asks); "
              "no funding; OOS trade counts small.", ""]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SILVER_USD1_SCREEN.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("Report written to", path)


if __name__ == "__main__":
    main()
