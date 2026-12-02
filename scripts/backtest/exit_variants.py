"""Compare exit rules with anchored walk-forward validation (not re-tuned per variant).

Per-pair lookback/entry are fixed from the live config (or 60/2.0 for rejected
copper pairs) so only the exit rule varies. For 1H data the lookback is scaled
by 4 to preserve the same economic horizon. Funding is not collected, so the
holding-length column is only a proxy for funding exposure.
"""

import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import walk_forward as wf
from pair_screen import PAIRS

CACHE = os.environ.get("BT_CACHE", "/tmp")
DAYS = 180

# Pre-registered: (lookback in 4H bars, entry z) — not varied per exit rule.
PARAMS = {
    ("XAU_USDT", "SILVER_USDT"): (60, 2.0),
    ("XPT_USDT", "XPD_USDT"): (30, 2.2),
    ("XPT_USDT", "COPPER_USDT"): (60, 2.0),
    ("XAU_USDT", "COPPER_USDT"): (60, 2.0),
    ("SILVER_USDT", "COPPER_USDT"): (60, 2.0),
}

VARIANTS = {
    "baseline": dict(exit_mode="z_zero"),
    "time_cap_5d": dict(exit_mode="z_zero", max_hold_bars=5 * 6),
    "time_cap_10d": dict(exit_mode="z_zero", max_hold_bars=10 * 6),
    "z_band_0.5": dict(exit_mode="z_band", exit_band=0.5),
    "z_band_1.0": dict(exit_mode="z_band", exit_band=1.0),
    "band0.5_cap10d": dict(exit_mode="z_band", exit_band=0.5,
                           max_hold_bars=10 * 6),
}
FIXED_BASE = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0,
                  require_reversion=True)


def load(symbol, suffix):
    path = os.path.join(CACHE, f"{symbol}_{DAYS}{suffix}.csv")
    return pd.read_csv(path, index_col=0, parse_dates=True)


def run_timeframe(label, suffix, bars_per_day):
    data = {s: load(s, suffix) for pair in PAIRS for s in pair}
    results = []
    for name, variant in VARIANTS.items():
        fixed = dict(FIXED_BASE, **variant)
        # Scale the 4H-configured time cap to this timeframe.
        if "max_hold_bars" in fixed:
            cap_days = fixed["max_hold_bars"] // 6
            fixed["max_hold_bars"] = cap_days * bars_per_day
        variant_results = []
        for a, b in PAIRS:
            lb4, ez = PARAMS[(a, b)]
            lb = lb4 * (bars_per_day // 6)
            folds, agg, _ = wf.walk_forward(
                data[a], data[b], lookbacks=(lb,), entries=(ez,),
                bars_per_day=bars_per_day, **fixed,
            )
            _, full = backtest.backtest_zscore_mean_reversion(
                data[a], data[b], lookback=lb, entry_z=ez, **fixed,
            )
            hold = full["bars_in_market"] / max(1, full["completed_trades_est"])
            variant_results.append(dict(
                pair=f"{a}/{b}", oos_net=agg["oos_net"],
                oos_dd=agg["oos_max_dd"], oos_trades=agg["oos_trades"],
                folds=len(folds), avg_hold_bars=round(hold, 1),
            ))
        net = sum(r["oos_net"] for r in variant_results)
        trades = sum(r["oos_trades"] for r in variant_results)
        worst_dd = min(r["oos_dd"] for r in variant_results)
        hold = sum(r["avg_hold_bars"] for r in variant_results) / len(variant_results)
        print(f"{label} {name}: sum OOS {net:.2f} worst DD {worst_dd:.2f} "
              f"trades {trades} avg hold {hold:.1f} bars", flush=True)
        results.append(dict(variant=name, net=net, worst_dd=worst_dd,
                            trades=trades, avg_hold=hold, pairs=variant_results))
    return results


def report(path, results_by_tf):
    lines = [
        "# Exit-rule variants — anchored walk-forward (2026-12-01)",
        "",
        "Per-pair lookback/entry are pre-registered from the live config (or "
        "60/2.0 for copper pairs); only the exit rule varies. Walk-forward: "
        "90d train / 30d test, 3 folds, no fees, 2 bps slippage per leg. "
        "Lookbacks are scaled x4 for 1H to keep the same time horizon.",
        "",
        "Funding is NOT modeled (not collected). The holding column is only a "
        "proxy for funding exposure.",
        "",
    ]
    names = [r["variant"] for r in next(iter(results_by_tf.values()))]
    for label in ("4H", "1H"):
        rows = results_by_tf[label]
        lines += [f"## {label}", "",
                  "| Variant | Sum OOS net | Worst pair DD | OOS trades | Avg hold (bars) |",
                  "|---|---:|---:|---:|---:|"]
        for r in rows:
            lines.append(f"| {r['variant']} | {r['net']:.2f} | {r['worst_dd']:.2f} "
                         f"| {r['trades']} | {r['avg_hold']:.1f} |")
        lines += ["", "OOS net by pair:", "",
                  "| Pair | " + " | ".join(names) + " |",
                  "|---|" + "---:|" * len(names)]
        pairs = [p["pair"] for p in rows[0]["pairs"]]
        for pair in pairs:
            cells = []
            for row in rows:
                val = next(p["oos_net"] for p in row["pairs"] if p["pair"] == pair)
                cells.append(f"{val:.2f}")
            lines.append(f"| {pair} | " + " | ".join(cells) + " |")
        lines.append("")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    results = {
        "4H": run_timeframe("4H", "", 6),
        "1H": run_timeframe("1H", "_1h", 24),
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "EXIT_VARIANTS.md")
    report(path, results)
    json.dump(results, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "exit_variants.json"), "w"), indent=1)
    print("Report written to", path)


if __name__ == "__main__":
    main()
