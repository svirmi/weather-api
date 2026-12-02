"""Tests for coint_gate v1. Leaders PASS, dust FAILs, LTC documents the
known gate-passer (rotation trend — walk-forward, not the gate, kills it).

Requires cached MEXC 4H CSVs ($BT_CACHE, default /tmp); skipped otherwise.
"""
import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import coint_gate

CACHE = os.environ.get("BT_CACHE", "/tmp")

PASS_CASES = [
    ("XAU_USDT", "SILVER_USDT", 60),
    ("XPT_USDT", "XPD_USDT", 30),
    ("OP_USDT", "AVAX_USDT", 90),
]
FAIL_CASES = [
    ("SILVER_USD1", "SILVER_USDT", 120),
    ("GLD_USDT", "XAU_USDT", 60),
    ("UKOIL_USDT", "USOIL_USDT", 30),
    ("SPY_USDT", "QQQSTOCK_USDT", 60),
    ("KOSTOCK_USDT", "PEPSTOCK_USDT", 120),
    ("ADA_USDT", "SOL_USDT", 120),
]


def cached(symbol):
    path = os.path.join(CACHE, f"{symbol}_180.csv")
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def has_all(*symbols):
    return all(cached(s) is not None for s in symbols)


def evaluate_case(a, b, lb):
    da, db = cached(a), cached(b)
    idx = da.index.intersection(db.index).sort_values()
    out, _ = backtest.backtest_zscore_mean_reversion(
        da.loc[idx], db.loc[idx], lookback=lb, entry_z=2.0, exit_z=0.0,
        stop_z=3.5, notional_per_leg=50.0, require_reversion=True,
        fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0)
    return coint_gate.evaluate(
        out["spread"].to_numpy(), float(out["std"].mean()),
        float(out["hedge_beta"].mean()), adf_stat_fn=backtest.adf_stat)


class TestGate(unittest.TestCase):
    def test_leaders_pass(self):
        for a, b, lb in PASS_CASES:
            if not has_all(a, b):
                self.skipTest(f"missing cache for {a}/{b}")
            g = evaluate_case(a, b, lb)
            self.assertTrue(g["pass"], f"{a}/{b}: {g['reasons']}")

    def test_dust_fails(self):
        for a, b, lb in FAIL_CASES:
            if not has_all(a, b):
                self.skipTest(f"missing cache for {a}/{b}")
            g = evaluate_case(a, b, lb)
            self.assertFalse(g["pass"], f"{a}/{b} unexpectedly passes")

    def test_ltc_passes_gate_but_walkforward_kills_it(self):
        # Documents the known gate blind spot: LTC/ALGO is a rotation trend
        # with healthy variance/timescale, so the gate passes it. Its OOS
        # (+1.67 net, -7.56 DD, 2 of 3 folds negative) is what rejects it.
        if not has_all("LTC_USDT", "ALGO_USDT"):
            self.skipTest("missing cache for LTC/ALGO")
        g = evaluate_case("LTC_USDT", "ALGO_USDT", 60)
        self.assertTrue(g["pass"])


if __name__ == "__main__":
    unittest.main()
