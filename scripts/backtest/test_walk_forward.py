"""Unit tests for anchored walk-forward validation (no network access)."""

import unittest

import numpy as np
import pandas as pd

import backtest
import walk_forward as wf


def synthetic_pair(n=120, seed=7):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n, freq="4h", tz="UTC")
    x = np.sin(np.arange(n) / 7.0) * 5 + np.arange(n) * 0.01
    y = x * 0.8 + rng.normal(0, 0.05, n)
    frame = lambda v: pd.DataFrame(
        {c: pd.Series(v, index=idx, dtype=float) for c in ("close", "open", "high", "low")}
    )
    return frame(x + 100), frame(y + 100)


class WalkForwardTests(unittest.TestCase):
    def test_fold_windows(self):
        self.assertEqual(wf.fold_windows(1080), [(540, 720), (720, 900), (900, 1080)])
        self.assertEqual(
            wf.fold_windows(100, 40, 20, bars_per_day=1),
            [(40, 60), (60, 80), (80, 100)],
        )

    def test_segment_metrics(self):
        out = pd.DataFrame({
            "pnl": [1.0, -0.5, 2.0, -1.0, 0.5],
            "gross_pnl": [1.0, -0.5, 2.0, -1.0, 0.5],
            "costs": [0.0] * 5,
            "position": [0, 1, 1, -1, 0],
        })
        m = wf.segment_metrics(out, 0, 5)
        self.assertEqual(m["net_pnl"], 2.0)
        self.assertEqual(m["max_dd"], -1.0)
        # Two position openings: open long at bar 1, then flip long->short at
        # bar 3 (an exit plus a fresh entry). The old `diff().abs().sum() // 2`
        # reported 1 here because it counted round-trips and truncated.
        self.assertEqual(m["trades"], 2)

    def test_selection_uses_train_only_and_oos_uses_chosen_params(self):
        a, b = synthetic_pair(n=100)
        fixed = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=0.0, require_reversion=True)
        folds, agg, oos = wf.walk_forward(
            a, b, lookbacks=(10,), entries=(1.8, 2.5),
            train_days=10, test_days=10, bars_per_day=1, **fixed,
        )
        self.assertEqual(len(folds), 9)
        self.assertEqual(agg["oos_bars"], len(oos))
        self.assertEqual(agg["oos_bars"], 90)

        for f in folds:
            train_end = f["train_bars"]
            scores = {}
            for entry_z in (1.8, 2.5):
                _, s = backtest.backtest_zscore_mean_reversion(
                    a.iloc[:train_end], b.iloc[:train_end],
                    lookback=10, entry_z=entry_z, **fixed,
                )
                scores[entry_z] = wf.score(s)
            self.assertEqual(f["entry_z"], max(scores, key=scores.get))

            out, _ = backtest.backtest_zscore_mean_reversion(
                a.iloc[:train_end + f["test_bars"]], b.iloc[:train_end + f["test_bars"]],
                lookback=f["lookback"], entry_z=f["entry_z"], **fixed,
            )
            seg = out["pnl"].iloc[train_end:train_end + f["test_bars"]]
            self.assertAlmostEqual(seg.sum(), f["test"]["net_pnl"], places=2)

    def test_in_sample_best(self):
        a, b = synthetic_pair()
        fixed = dict(fee_bps_per_leg=0.0, slippage_bps_per_leg=0.0, require_reversion=True)
        best = wf.in_sample_best(a, b, lookbacks=(10,), entries=(1.8, 2.5), **fixed)
        self.assertIn(best["entry_z"], (1.8, 2.5))
        self.assertIn("summary", best)


class ScoreTests(unittest.TestCase):
    """A zero-drawdown fold must not produce an unbounded score."""

    def test_zero_drawdown_is_bounded(self):
        s = wf.score({"total_pnl_usdt": 10.0, "max_drawdown_usdt": 0.0})
        self.assertEqual(s, 10.0 / wf.MIN_DD_FLOOR_USDT)

    def test_small_drawdown_floored_the_same_way(self):
        tiny = wf.score({"total_pnl_usdt": 10.0, "max_drawdown_usdt": -0.0001})
        zero = wf.score({"total_pnl_usdt": 10.0, "max_drawdown_usdt": 0.0})
        self.assertEqual(tiny, zero)

    def test_normal_drawdown_not_floored(self):
        s = wf.score({"total_pnl_usdt": 10.0, "max_drawdown_usdt": -5.0})
        self.assertAlmostEqual(s, 2.0)


class SegmentTradeCountTests(unittest.TestCase):
    def test_counts_entry_that_ends_mid_position(self):
        # Opens at bar 1 and is still open at the end: one entry, zero exits.
        out = pd.DataFrame({
            "pnl": [0.0, 1.0, 1.0],
            "gross_pnl": [0.0, 1.0, 1.0],
            "costs": [0.0, 0.0, 0.0],
            "position": [0, 1, 1],
        })
        self.assertEqual(wf.segment_metrics(out, 0, 3)["trades"], 1)

    def test_counts_long_to_short_flip_as_two_entries(self):
        out = pd.DataFrame({
            "pnl": [0.0, 1.0, 1.0, 1.0],
            "gross_pnl": [0.0, 1.0, 1.0, 1.0],
            "costs": [0.0, 0.0, 0.0, 0.0],
            "position": [0, 1, -1, 0],
        })
        self.assertEqual(wf.segment_metrics(out, 0, 4)["trades"], 2)


class SharedGridTests(unittest.TestCase):
    """The screening scripts must search exactly the walk-forward grid."""

    def test_defaults_come_from_module_constants(self):
        import inspect

        sig = inspect.signature(wf.walk_forward)
        self.assertEqual(sig.parameters["lookbacks"].default, wf.LOOKBACKS)
        self.assertEqual(sig.parameters["entries"].default, wf.ENTRIES)
        self.assertEqual(
            sig.parameters["lookbacks"].default, inspect.signature(
                wf.in_sample_best
            ).parameters["lookbacks"].default
        )


if __name__ == "__main__":
    unittest.main()
