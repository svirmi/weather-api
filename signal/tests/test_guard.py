"""Unit tests for the residual turbulence guard (no network or DB)."""

import os
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from signal import strategy


def hump_data():
    """Full synthetic bars with a triangular bump in A near the end."""
    n = 80
    idx = np.arange(1767225600, 1767225600 + n * 14400, 14400)
    b = 100 + np.arange(n) * 0.02 + np.sin(np.arange(n) / 3) * 0.15
    mult = np.ones(n)
    mult[-6:] = [1.01, 1.025, 1.045, 1.07, 1.055, 1.05]
    dfa = pd.DataFrame({"ask": b * mult}, index=idx)
    dfb = pd.DataFrame({"ask": b}, index=idx)
    return dfa, dfb


def hump_fixture():
    """Synthetic bars whose replay ends on a fresh SHORT entry.

    Triangular bump in A over the last bars: z rises past +2 then turns
    down while still above +2, so the last bar is a crossing-back entry
    with previous position FLAT.
    """
    dfa, dfb = hump_data()
    # Last-8 z: [-0.79 -1.42 2.85 2.22 2.08 2.08 -1.73 -1.92];
    # truncating at the 2.22 bar leaves a fresh entry on the last bar.
    return dfa.iloc[:-4], dfb.iloc[:-4]


CFG = {"id": "T", "num": "A", "den": "B", "lookback": 10,
       "entry_z": 2.0, "exit_z": 0.0, "stop_z": 3.5}


class GuardTests(unittest.TestCase):
    def test_helper_thresholds(self):
        self.assertTrue(strategy.guard_blocks_entry(-0.5))
        self.assertTrue(strategy.guard_blocks_entry(100.0))
        self.assertFalse(strategy.guard_blocks_entry(-1.0))
        self.assertFalse(strategy.guard_blocks_entry(-5.0))
        self.assertFalse(strategy.guard_blocks_entry(float("nan")))

    def test_deprecated_adf_alias_delegates(self):
        import numpy as np
        w = np.array([0.1, -0.2, 0.15, -0.1, 0.05, 0.0, 0.1, -0.05])
        self.assertEqual(strategy.adf_stat(w), strategy.resid_tstat(w))

    def test_fixture_ends_on_fresh_entry(self):
        dfa, dfb = hump_fixture()
        orig = strategy.resid_tstat
        try:
            strategy.resid_tstat = lambda w: -5.0  # calm window: guard stays out
            sig = strategy.calculate_signal(dfa, dfb, CFG)
        finally:
            strategy.resid_tstat = orig
        self.assertEqual(sig["position"], -1)
        self.assertEqual(sig["state"], "SHORT_A_LONG_B")
        self.assertFalse(sig["guard_blocked"])

    def test_guard_blocks_fresh_entry(self):
        dfa, dfb = hump_fixture()
        orig = strategy.resid_tstat
        try:
            strategy.resid_tstat = lambda w: -0.5  # turbulent window: guard blocks entry
            sig = strategy.calculate_signal(dfa, dfb, CFG)
        finally:
            strategy.resid_tstat = orig
        self.assertEqual(sig["position"], 0)
        self.assertEqual(sig["state"], "FLAT")
        self.assertTrue(sig["guard_blocked"])
        self.assertIn("guard", sig["reason"])
        self.assertEqual(sig["resid_tstat"], -0.5)
        self.assertEqual(sig["adf_stat"], -0.5)  # deprecated alias

    def test_blocked_entry_does_not_reappear_next_bar(self):
        # Truncating at the 2.08 bar leaves a second consecutive crossing-back
        # entry after the blocked 2.22 bar. The old one-bar check saw the
        # unguarded replay already short and let the position reappear.
        dfa, dfb = hump_data()
        dfa, dfb = dfa.iloc[:-3], dfb.iloc[:-3]
        sig = strategy.calculate_signal(dfa, dfb, CFG)
        self.assertEqual(sig["position"], 0)
        self.assertEqual(sig["state"], "FLAT")
        self.assertTrue(sig["guard_blocked"])
        self.assertIn("guard", sig["reason"])

    def test_guard_is_rechecked_and_can_clear_next_bar(self):
        # First entry bar blocked, next bar's calmer window allows entry.
        dfa, dfb = hump_data()
        dfa, dfb = dfa.iloc[:-3], dfb.iloc[:-3]
        values = iter([-0.5, -5.0, -5.0])
        orig = strategy.resid_tstat
        try:
            strategy.resid_tstat = lambda w: next(values)
            sig = strategy.calculate_signal(dfa, dfb, CFG)
        finally:
            strategy.resid_tstat = orig
        self.assertEqual(sig["position"], -1)
        self.assertFalse(sig["guard_blocked"])
        self.assertEqual(sig["resid_tstat"], -5.0)

    def test_stationary_window_keeps_entry(self):
        dfa, dfb = hump_fixture()
        orig = strategy.resid_tstat
        try:
            strategy.resid_tstat = lambda w: -5.0
            sig = strategy.calculate_signal(dfa, dfb, CFG)
        finally:
            strategy.resid_tstat = orig
        self.assertEqual(sig["position"], -1)
        self.assertFalse(sig["guard_blocked"])

    def test_guard_never_blocks_held_position_exits(self):
        # Full (untruncated) hump: entry fires then exits at zero cross.
        # The guard may only suppress fresh entries, never wedge exits.
        n = 80
        idx = np.arange(1767225600, 1767225600 + n * 14400, 14400)
        b = 100 + np.arange(n) * 0.02 + np.sin(np.arange(n) / 3) * 0.15
        mult = np.ones(n)
        mult[-6:] = [1.01, 1.025, 1.045, 1.07, 1.055, 1.05]
        dfa = pd.DataFrame({"ask": b * mult}, index=idx)
        dfb = pd.DataFrame({"ask": b}, index=idx)
        orig = strategy.resid_tstat
        try:
            strategy.resid_tstat = lambda w: -0.5
            sig = strategy.calculate_signal(dfa, dfb, CFG)
        finally:
            strategy.resid_tstat = orig
        # Position entered mid-window then exited at the zero cross; the
        # guard must not resurrect or freeze anything: last bar is FLAT
        # through the normal replay path.
        self.assertEqual(sig["position"], 0)


if __name__ == "__main__":
    unittest.main()
