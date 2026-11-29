"""Anchored walk-forward validation for the pairs mean-reversion strategy."""

import itertools

import pandas as pd

import backtest

BARS_PER_DAY = 6  # 4H klines


def score(summary: dict) -> float:
    """Net PnL per unit of drawdown; higher is better."""
    dd = abs(summary["max_drawdown_usdt"]) or 1.0
    return summary["total_pnl_usdt"] / dd


def fold_windows(
    n_bars: int, train_days: int = 90, test_days: int = 30, bars_per_day: int = BARS_PER_DAY
) -> list[tuple[int, int]]:
    """Return (train_end, test_end) bar indices for anchored expanding folds."""
    train_bars = train_days * bars_per_day
    test_bars = test_days * bars_per_day
    folds = []
    train_end = train_bars
    while train_end + test_bars <= n_bars:
        folds.append((train_end, train_end + test_bars))
        train_end += test_bars
    return folds


def segment_metrics(out: pd.DataFrame, start: int, end: int) -> dict:
    """Metrics for an already-computed backtest slice, without recomputing indicators."""
    seg = out.iloc[start:end]
    cum = seg["pnl"].cumsum()
    dd = cum - cum.cummax()
    trades = int((seg["position"].diff().abs() > 0).sum() // 2)
    return {
        "gross_pnl": round(float(seg["gross_pnl"].sum()), 2),
        "costs": round(float(seg["costs"].sum()), 2),
        "net_pnl": round(float(seg["pnl"].sum()), 2),
        "max_dd": round(float(dd.min()), 2),
        "trades": trades,
        "bars": int(len(seg)),
    }


def _run(data_a, data_b, lookback, entry_z, end, **fixed):
    """Run the backtest on data up to `end`; rolling state is preserved."""
    return backtest.backtest_zscore_mean_reversion(
        data_a.iloc[:end], data_b.iloc[:end],
        lookback=lookback, entry_z=entry_z, **fixed,
    )


def walk_forward(
    data_a: pd.DataFrame,
    data_b: pd.DataFrame,
    lookbacks=(30, 60, 90, 120),
    entries=(1.8, 2.0, 2.2, 2.4),
    train_days: int = 90,
    test_days: int = 30,
    bars_per_day: int = BARS_PER_DAY,
    **fixed,
):
    """Return (folds, aggregate, oos_pnl) for anchored walk-forward validation."""
    n = min(len(data_a), len(data_b))
    folds = []
    oos_parts = []
    for idx, (train_end, test_end) in enumerate(
        fold_windows(n, train_days, test_days, bars_per_day), 1
    ):
        candidates = []
        for lb, ez in itertools.product(lookbacks, entries):
            _, train_summary = _run(data_a, data_b, lb, ez, train_end, **fixed)
            candidates.append({
                "lookback": lb,
                "entry_z": ez,
                "train_score": score(train_summary),
                "train_summary": train_summary,
            })
        best = max(candidates, key=lambda c: c["train_score"])
        out, _ = _run(data_a, data_b, best["lookback"], best["entry_z"], test_end, **fixed)
        test_metrics = segment_metrics(out, train_end, test_end)
        folds.append({
            "fold": idx,
            "train_bars": train_end,
            "test_bars": test_end - train_end,
            "lookback": best["lookback"],
            "entry_z": best["entry_z"],
            "train_score": round(best["train_score"], 3),
            "train_net": best["train_summary"]["total_pnl_usdt"],
            "test": test_metrics,
        })
        oos_parts.append(out["pnl"].iloc[train_end:test_end])

    oos = pd.concat(oos_parts) if oos_parts else pd.Series(dtype=float)
    cum = oos.cumsum()
    dd = cum - cum.cummax()
    aggregate = {
        "oos_net": round(float(oos.sum()), 2),
        "oos_max_dd": round(float(dd.min()), 2),
        "oos_bars": int(len(oos)),
        "oos_trades": sum(f["test"]["trades"] for f in folds),
        "folds": len(folds),
    }
    return folds, aggregate, oos


def in_sample_best(
    data_a, data_b, lookbacks=(30, 60, 90, 120), entries=(1.8, 2.0, 2.2, 2.4), **fixed
):
    """Best parameters when selected on the full dataset (for comparison only)."""
    best = None
    for lb, ez in itertools.product(lookbacks, entries):
        _, summary = _run(data_a, data_b, lb, ez, min(len(data_a), len(data_b)), **fixed)
        candidate = {"lookback": lb, "entry_z": ez, "score": score(summary), "summary": summary}
        if best is None or candidate["score"] > best["score"]:
            best = candidate
    return best


def write_report(path, rows):
    """rows: list of (pair_label, folds, aggregate, full_sample_best)."""
    lines = [
        "# Walk-forward validation report",
        "",
        "Anchored expanding train window: 90 days train, 30 days test. For each fold, ",
        "parameters are selected on train data only, then applied to unseen test data. ",
        "The rolling hedge ratio and z-score are computed on all prior bars, so each test ",
        "window starts with correct rolling state. No fees; 2 bps slippage per leg.",
        "",
        "## Aggregated out-of-sample results",
        "",
        "| Pair | OOS net | OOS max DD | OOS trades | Folds | Full-sample best |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for label, folds, agg, full_best in rows:
        full_txt = (
            f"{full_best['lookback']}/{full_best['entry_z']} "
            f"({full_best['summary']['total_pnl_usdt']:.2f})"
            if full_best else "n/a"
        )
        lines.append(
            f"| {label} | {agg['oos_net']:.2f} | {agg['oos_max_dd']:.2f} | "
            f"{agg['oos_trades']} | {agg['folds']} | {full_txt} |"
        )
    lines += ["", "## Per-fold detail", ""]
    for label, folds, agg, full_best in rows:
        lines += [f"### {label}", "", "| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |",
                  "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for f in folds:
            t = f["test"]
            lines.append(
                f"| {f['fold']} | {f['train_bars']} | {f['test_bars']} | {f['lookback']} | "
                f"{f['entry_z']} | {f['train_net']:.2f} | {f['train_score']:.3f} | "
                f"{t['net_pnl']:.2f} | {t['max_dd']:.2f} | {t['trades']} |"
            )
        lines.append("")
    lines += [
        "## Interpretation",
        "",
        "Compare OOS net to the full-sample best. If OOS net is positive and drawdown is ",
        "acceptable, the strategy may generalize. If OOS is negative or much worse than ",
        "the in-sample best, the in-sample result was likely parameter overfitting.",
        "",
    ]
    with open(path, "w") as f:
        f.write("\n".join(lines))
