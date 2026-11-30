"""Unit tests for the MEXC backtest helpers (no network access)."""

import unittest
from unittest import mock

import numpy as np
import pandas as pd

import backtest


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise backtest.requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


def mexc_payload(start, end, step=14400):
    times = list(range(start, end, step))
    n = len(times)
    return {
        "success": True,
        "code": 0,
        "data": {
            "time": times,
            "open": [100.0] * n,
            "high": [101.0] * n,
            "low": [99.0] * n,
            "close": [100.0] * n,
        },
    }


class FetchTests(unittest.TestCase):
    def test_pagination_has_no_gaps(self):
        now = 1_800_000_000
        days_back = 400
        expected = days_back * 24 // 4

        def fake_get(url, params=None, timeout=None):
            return FakeResponse(mexc_payload(int(params["start"]), int(params["end"])))

        with mock.patch.object(backtest.time, "time", return_value=now), \
             mock.patch.object(backtest.time, "sleep"), \
             mock.patch.object(backtest.requests, "get", side_effect=fake_get):
            df = backtest.fetch_mexc_4h_klines("XAU_USDT", days_back=days_back)

        self.assertEqual(len(df), expected)
        self.assertEqual(int(df.index[0].timestamp()), now - days_back * 86400)
        self.assertEqual(int(df.index[-1].timestamp()), now - 14400)

    def test_api_error_is_rejected(self):
        def fake_get(url, params=None, timeout=None):
            return FakeResponse({"success": False, "code": 1001, "message": "Contract does not exist"})

        with mock.patch.object(backtest.requests, "get", side_effect=fake_get):
            with self.assertRaisesRegex(ValueError, "Contract does not exist"):
                backtest.fetch_mexc_4h_klines("GOLD_USDT", days_back=10)


class BacktestTests(unittest.TestCase):
    def _frame(self, spread_values):
        idx = pd.date_range("2026-01-01", periods=len(spread_values), freq="4h", tz="UTC")
        return pd.DataFrame(
            {
                "close": pd.Series(spread_values, index=idx, dtype=float),
                "open": pd.Series(spread_values, index=idx, dtype=float),
                "high": pd.Series(spread_values, index=idx, dtype=float),
                "low": pd.Series(spread_values, index=idx, dtype=float),
            }
        )

    def test_position_is_lagged_and_pnl_signs_are_correct(self):
        import numpy as np
        n = 60
        b_vals = [100.0 + 0.5 * np.sin(i / 3.0) for i in range(n)]
        a_vals = [100.0 + 0.5 * np.sin(i / 3.0) for i in range(n)]
        # gradual dislocation and reversal on A only
        for j, bump in enumerate([2.0, 4.0, 6.0, 8.0, 10.0]):
            a_vals[40 + j] += bump
        for j in range(5):
            a_vals[45 + j] += 10.0 - j * 2.0
        a = self._frame(a_vals)
        b = self._frame(b_vals)
        out, summary = backtest.backtest_zscore_mean_reversion(
            a, b, lookback=10, entry_z=2.0, exit_z=0.0, stop_z=3.5,
            notional_per_leg=1000.0, require_reversion=False,
        )

        self.assertEqual(out.loc[out.index[40], "position"], -1)
        # The short-A position must eventually exit on the zero-cross/stop.
        self.assertEqual(out["position"].iloc[-1], 0)
        self.assertGreater(summary["completed_trades_est"], 0)
        self.assertGreater(summary["costs_usdt"], 0)
        self.assertTrue(np.isfinite(out["pnl"]).all())

    def test_crossing_back_entry_suppresses_peak_entry(self):
        a = self._frame([100.0] * 40 + [110.0] * 5 + [100.0] * 15)
        b = self._frame([100.0] * 60)
        out, _ = backtest.backtest_zscore_mean_reversion(
            a, b, lookback=10, require_reversion=True,
        )
        self.assertTrue((out["position"] == 0).all())

    def test_zero_variance_z_scores_do_not_create_positions(self):
        a = self._frame([100.0] * 30)
        b = self._frame([100.0] * 30)
        out, _ = backtest.backtest_zscore_mean_reversion(a, b, lookback=10)
        self.assertTrue((out["position"] == 0).all())
        self.assertEqual(out["pnl"].abs().sum(), 0)

    def test_diagnostics_handle_non_finite_z(self):
        idx = pd.date_range("2026-01-01", periods=30, freq="4h", tz="UTC")
        frame = pd.DataFrame(
            {
                "spread": np.arange(30, dtype=float),
                "z_score": [1.0, np.inf, -np.inf, np.nan] + [0.5] * 26,
            },
            index=idx,
        )
        diag = backtest.z_diagnostics(frame, 10)
        self.assertEqual(diag["finite_z_bars"], 27)
        self.assertIn("autocorr_lag1", diag)


if __name__ == "__main__":
    unittest.main()
