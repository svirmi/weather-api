"""Golden parity test: shared Python strategy vs research backtest."""

import importlib.util
import os
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from signal.strategy import aligned_frame, replay_positions, rolling_residual

spec = importlib.util.spec_from_file_location(
    "research_backtest", os.path.join(ROOT, "scripts", "backtest", "backtest.py")
)
research = importlib.util.module_from_spec(spec)
spec.loader.exec_module(research)


def fixture():
    idx = pd.date_range("2026-01-01", periods=80, freq="4h", tz="UTC")
    b = 10 + np.arange(80) * 0.02
    a = 2 * b * (1 + 0.01 * np.sin(np.arange(80) / 4))
    return a, b, idx


class ParityTests(unittest.TestCase):
    def test_position_parity(self):
        a, b, idx = fixture()
        df_a = pd.DataFrame({"close": a, "ask": a}, index=idx)
        df_b = pd.DataFrame({"close": b, "ask": b}, index=idx)

        out, _ = research.backtest_zscore_mean_reversion(
            df_a, df_b, lookback=10, entry_z=2.0, exit_z=0.0, stop_z=3.5,
            require_reversion=True,
        )
        aligned = aligned_frame(df_a, df_b)
        stats = rolling_residual(aligned, 10)
        ours = replay_positions(stats["z"], 2.0, 0.0, 3.5)

        self.assertEqual(len(out), len(ours))
        np.testing.assert_array_equal(out["position"].to_numpy(), ours.to_numpy())

        both = out["z_score"].notna() & stats["z"].notna()
        if both.any():
            np.testing.assert_allclose(
                out.loc[both, "z_score"].to_numpy(), stats.loc[both, "z"].to_numpy(), rtol=1e-9
            )

    def test_non_finite_z_breaks_crossover(self):
        z = pd.Series([np.nan, 3.0, 2.5, 0.0])
        pos = replay_positions(z, 2.0, 0.0, 3.5)
        # NaN resets prev_z; 3.0 starts a fresh observation, then 2.5 crosses back.
        self.assertEqual(list(pos), [0, 0, -1, 0])

    def test_golden_state_machine_paths(self):
        # SHORT: peak then turn down through +entry; hold; zero-cross exits.
        z = pd.Series([1.5, 2.5, 2.2, 1.0, -0.1])
        self.assertEqual(list(replay_positions(z, 2.0, 0.0, 3.5)), [0, 0, -1, -1, 0])
        # LONG mirror.
        z = pd.Series([-1.5, -2.5, -2.2, -1.0, 0.1])
        self.assertEqual(list(replay_positions(z, 2.0, 0.0, 3.5)), [0, 0, 1, 1, 0])
        # Stop breach exits immediately.
        z = pd.Series([1.5, 2.5, 2.2, 3.6])
        self.assertEqual(list(replay_positions(z, 2.0, 0.0, 3.5)), [0, 0, -1, 0])
        # Rising through entry without a turn must not enter.
        z = pd.Series([1.5, 2.5])
        self.assertEqual(list(replay_positions(z, 2.0, 0.0, 3.5)), [0, 0])
        # NaN holds position and blocks gap-bridged entries.
        z = pd.Series([2.5, np.nan, 2.2])
        self.assertEqual(list(replay_positions(z, 2.0, 0.0, 3.5)), [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
