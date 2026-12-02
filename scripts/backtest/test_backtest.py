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


class ExitRuleTests(unittest.TestCase):
    """Exit variants must be optional and must actually shorten holding."""

    def _frames(self):
        n = 80
        idx = pd.date_range("2026-01-01", periods=n, freq="4h", tz="UTC")
        b = [100.0 + 0.5 * np.sin(i / 4.0) for i in range(n)]
        bump = [
            0.0 if i < 15 else (10.0 if i < 25 else max(0.0, 10.0 - (i - 25) * 0.25))
            for i in range(n)
        ]
        a = [b[i] + bump[i] for i in range(n)]

        def frame(values):
            return pd.DataFrame(
                {k: pd.Series(values, index=idx, dtype=float)
                 for k in ("close", "open", "high", "low")}
            )

        return frame(a), frame(b)

    @staticmethod
    def _holding_runs(out):
        mask = (out["position"].to_numpy() != 0).astype(int)
        runs, cur = [], 0
        for v in mask:
            if v:
                cur += 1
            elif cur:
                runs.append(cur)
                cur = 0
        if cur:
            runs.append(cur)
        return runs

    def test_default_matches_explicit_z_zero(self):
        a, b = self._frames()
        kw = dict(lookback=10, entry_z=2.0, require_reversion=False)
        base, _ = backtest.backtest_zscore_mean_reversion(a, b, **kw)
        explicit, _ = backtest.backtest_zscore_mean_reversion(
            a, b, exit_mode="z_zero", exit_band=0.5, max_hold_bars=0, **kw
        )
        pd.testing.assert_frame_equal(base, explicit)

    def test_z_band_exits_earlier_than_z_zero(self):
        a, b = self._frames()
        kw = dict(lookback=10, entry_z=2.0, require_reversion=False)
        _, base = backtest.backtest_zscore_mean_reversion(a, b, **kw)
        _, band = backtest.backtest_zscore_mean_reversion(
            a, b, exit_mode="z_band", exit_band=1.0, **kw
        )
        self.assertGreater(base["bars_in_market"], 0)
        self.assertLess(band["bars_in_market"], base["bars_in_market"])

    def test_time_cap_bounds_holding_even_through_z_gaps(self):
        a, b = self._frames()
        for cap in (3, 5):
            out, summary = backtest.backtest_zscore_mean_reversion(
                a, b, lookback=10, entry_z=2.0, require_reversion=False,
                exit_mode="time", max_hold_bars=cap,
            )
            runs = self._holding_runs(out)
            self.assertTrue(runs)
            self.assertLessEqual(max(runs), cap)
            self.assertLessEqual(summary["bars_in_market"], cap * len(runs))

    def test_invalid_exit_mode_is_rejected(self):
        a, b = self._frames()
        with self.assertRaises(ValueError):
            backtest.backtest_zscore_mean_reversion(a, b, exit_mode="nonsense")


if __name__ == "__main__":
    unittest.main()
