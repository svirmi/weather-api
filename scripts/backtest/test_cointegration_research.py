"""Unit tests for offline cointegration diagnostics (no network access)."""

import math
import unittest

import numpy as np
import pandas as pd

import cointegration_research as cr


class CointegrationResearchTests(unittest.TestCase):
    def test_adf_stat_detects_mean_reversion(self):
        rng = np.random.default_rng(1)
        stationary = rng.normal(0, 1, 200)
        random_walk = np.cumsum(rng.normal(0, 1, 200))
        self.assertLess(cr.adf_stat(stationary), cr.ADF_5PCT)
        self.assertGreater(cr.adf_stat(random_walk), cr.ADF_5PCT)

    def test_diagnose_requires_history(self):
        df = pd.DataFrame({"ts": [1, 2, 3], "symbol": ["A"] * 3, "ask": [1.0, 2.0, 3.0]})
        out = cr.diagnose(df, "A", "B", 30)
        self.assertEqual(out["bars"], 0)
        self.assertEqual(out["reason"], "insufficient data")

    def test_diagnose_produces_metrics(self):
        rows = []
        for i in range(120):
            for symbol, ask in (("A", 100 + i * 0.1), ("B", 10 + i * 0.01)):
                rows.append((1790000000 + i * 14400, symbol, ask))
        df = pd.DataFrame(rows, columns=["ts", "symbol", "ask"])
        out = cr.diagnose(df, "A", "B", 30)
        self.assertEqual(out["bars"], 120)
        self.assertGreater(out["beta"], 0)
        self.assertGreater(out["corr"], 0.9)
        self.assertFalse(math.isnan(out["adf"]))


if __name__ == "__main__":
    unittest.main()
