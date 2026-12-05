import time

import numpy as np
import pandas as pd
import requests

BASE_URL = "https://contract.mexc.com"

ADF_5PCT = -2.86


def adf_stat(residual: np.ndarray) -> float:
    """Simplified ADF t-stat on residual with one lag and constant."""
    import math

    x, y = residual[:-1], residual[1:]
    if len(x) < 3:
        return math.nan
    X = np.column_stack([np.ones(len(x)), x])
    coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    err = y - X @ coeffs
    sigma2 = float(err @ err) / max(1, len(y) - 2)
    var_x = float(((x - x.mean()) ** 2).sum())
    if var_x <= 0:
        return math.nan
    se = math.sqrt(sigma2 / var_x)
    return float((coeffs[1] - 1) / se) if se > 0 else math.nan


def _get_with_retry(url: str, params: dict, attempts: int = 4, timeout: int = 15):
    """GET with bounded exponential backoff on 429/5xx/transport errors.

    The previous loop slept and continued on a 429 but fell through to
    resp.json() on the fourth attempt, and treated any 5xx as fatal. A retries
    budget that is exhausted should raise, not return a half-read body.
    """
    last: Exception | None = None
    for attempt in range(attempts):
        if attempt:
            time.sleep(min(0.5 * (2 ** (attempt - 1)), 8.0))
        try:
            resp = requests.get(url, params=params, timeout=timeout)
        except requests.RequestException as exc:
            last = exc
            continue
        if resp.status_code == 429 or resp.status_code >= 500:
            last = requests.HTTPError(f"{resp.status_code} for {url}")
            continue
        resp.raise_for_status()
        return resp
    raise last if last is not None else RuntimeError(f"GET {url} failed")


def fetch_mexc_klines(
    symbol: str,
    days_back: int = 180,
    interval: str = "Hour4",
    step_sec: int = 4 * 3600,
) -> pd.DataFrame:
    """Fetch historical klines from MEXC contract market API in chunks.
    Defaults to 4H; use interval="Min60", step_sec=3600 for 1H bars."""
    now_sec = int(time.time())
    start_sec = now_sec - days_back * 86400

    all_rows = []
    cursor_start = start_sec

    while cursor_start < now_sec:
        # Request ~500 candles per batch
        cursor_end = min(now_sec, cursor_start + step_sec * 500)
        url = f"{BASE_URL}/api/v1/contract/kline/{symbol}"
        params = {
            "interval": interval,
            "start": cursor_start,
            "end": cursor_end,
        }

        # _get_with_retry owns the retry budget; nesting it inside another loop
        # turned 4 attempts into 16 with a re-sleep at each level.
        resp = _get_with_retry(url, params)
        payload = resp.json()
        if not payload.get("success", False):
            raise ValueError(
                f"MEXC kline error for {symbol}: {payload.get('code')} {payload.get('message')}"
            )

        data = payload.get("data") or {}
        times = data.get("time") or []
        opens = data.get("open") or []
        highs = data.get("high") or []
        lows = data.get("low") or []
        closes = data.get("close") or []
        if not (len(times) == len(opens) == len(highs) == len(lows) == len(closes)):
            raise ValueError(f"Malformed kline payload for {symbol}: column length mismatch")

        if not times:
            cursor_start = cursor_end + step_sec
            time.sleep(0.15)
            continue

        for t, o, h, l, c in zip(times, opens, highs, lows, closes):
            all_rows.append(
                {
                    "timestamp": pd.to_datetime(int(t), unit="s", utc=True),
                    "open": float(o),
                    "high": float(h),
                    "low": float(l),
                    "close": float(c),
                }
            )

        last_t = int(times[-1])
        # Continue from the last aligned candle, not from the unaligned end of
        # the request window; otherwise a whole 4H candle can be skipped.
        next_start = last_t + step_sec
        cursor_start = (
            next_start if next_start > cursor_start else cursor_end + step_sec
        )
        time.sleep(0.15)  # Respect rate limits gently

    if not all_rows:
        raise ValueError(f"No kline data returned for symbol '{symbol}'. Verify contract name.")

    df = (
        pd.DataFrame(all_rows)
        .drop_duplicates(subset=["timestamp"])
        .sort_values("timestamp")
        .set_index("timestamp")
    )
    return df


def fetch_mexc_4h_klines(symbol: str, days_back: int = 180) -> pd.DataFrame:
    """Backward-compatible 4H fetch (used by the existing reports and tests)."""
    return fetch_mexc_klines(symbol, days_back, interval="Hour4", step_sec=4 * 3600)


def z_diagnostics(aligned: pd.DataFrame, lookback: int) -> dict:
    """Distribution and mean-reversion diagnostics for the z-score series."""
    z = aligned["z_score"].replace([np.inf, -np.inf], np.nan).dropna()
    fwd = aligned["spread"].shift(-1) - aligned["spread"]
    out = {
        "lookback": int(lookback),
        "finite_z_bars": int(len(z)),
        "z_mean": round(float(z.mean()), 4),
        "z_median": round(float(z.median()), 4),
        "z_std": round(float(z.std()), 4),
        "z_skew": round(float(z.skew()), 4),
        "z_kurtosis": round(float(z.kurtosis()), 4),
        "autocorr_lag1": round(float(z.autocorr(1)), 4),
        "autocorr_lag6": round(float(z.autocorr(6)), 4),
        "autocorr_lag18": round(float(z.autocorr(18)), 4),
    }
    for threshold in (1.5, 2.0, 2.5, 3.0, 3.5):
        out[f"gt_{threshold}"] = int((z > threshold).sum())
        out[f"lt_-{threshold}"] = int((z < -threshold).sum())
    for label, mask in (("z_ge_2", z >= 2), ("z_le_-2", z <= -2), ("z_abs_lt_0.5", z.abs() < 0.5)):
        m = mask & fwd.notna()
        out[f"next_change_{label}"] = round(float(fwd[m].mean()), 6) if m.any() else 0.0
    return out


def write_report(path: str, rows: list[tuple[int, dict, dict]], days: int, symbols: tuple[str, str]) -> None:
    """Write a Markdown report with backtest results and z-score diagnostics."""
    lines = [
        "# Pair backtest report",
        "",
        f"Symbols: `{symbols[0]}` / `{symbols[1]}` (MEXC contract 4H klines), "
        f"window: {days} days.",
        "",
        "Spread model: rolling OLS residual of `log(A)` on `log(B)`; z-score of "
        "that residual. Positions are lagged one bar. Entries require the "
        "z-score to cross back toward zero from beyond the threshold. PnL "
        "includes per-leg fees and slippage, but **not** perpetual funding.",
        "",
        "## Results",
        "",
        "| Lookback | Bars | Trades | Gross PnL | Costs | Net PnL | Max DD | Mean beta |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for lookback, summary, _ in rows:
        lines.append(
            f"| {lookback} | {summary['bars_tested']} | {summary['completed_trades_est']} | "
            f"{summary['gross_pnl_usdt']:.2f} | {summary['costs_usdt']:.2f} | "
            f"{summary['total_pnl_usdt']:.2f} | {summary['max_drawdown_usdt']:.2f} | "
            f"{summary['mean_hedge_beta']:.3f} |"
        )
    lines += ["", "## Z-score diagnostics", ""]
    keys = [
        ("finite_z_bars", "finite z bars"),
        ("z_mean", "mean z"),
        ("z_median", "median z"),
        ("z_std", "std z"),
        ("gt_2.0", "z > 2 bars"),
        ("lt_-2.0", "z < -2 bars"),
        ("gt_3.5", "z > 3.5 bars"),
        ("autocorr_lag1", "autocorr lag 1"),
        ("autocorr_lag6", "autocorr lag 6 (1d)"),
        ("autocorr_lag18", "autocorr lag 18 (3d)"),
        ("next_change_z_ge_2", "next change (z>=2)"),
        ("next_change_z_le_-2", "next change (z<=-2)"),
    ]
    header = "| Metric | " + " | ".join(str(r[0]) for r in rows) + " |"
    lines += [header, "|---|" + "---:|" * len(rows)]
    for key, label in keys:
        vals = [str(r[2].get(key, "")) for r in rows]
        lines.append(f"| {label} | " + " | ".join(vals) + " |")
    lines += [
        "",
        "## Caveats",
        "",
        "- Results are from one in-sample window; parameters were inspected on the same data.",
        "- Funding, borrow costs and live execution slippage are not modeled.",
        "- MEXC 4H klines are not the 1 Hz L1 feed collected by this project.",
        "- A non-zero mean z indicates trend/drift; the rolling hedge ratio reduces but does not eliminate it.",
    ]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def backtest_zscore_mean_reversion(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    lookback: int = 120,
    entry_z: float = 2.0,
    exit_z: float = 0.0,
    stop_z: float = 3.5,
    notional_per_leg: float = 50.0,
    require_reversion: bool = True,
    fee_bps_per_leg: float = 2.0,
    slippage_bps_per_leg: float = 2.0,
    exit_mode: str = "z_zero",
    exit_band: float = 0.5,
    max_hold_bars: int = 0,
    spread_mode: str = "log",
    entry_gates: tuple = (),
) -> tuple[pd.DataFrame, dict]:
    """
    Mean-reversion backtest on the rolling OLS residual of log(A) on log(B).
    Position +1 means long A / short B (residual unusually low); -1 means
    short A / long B (residual unusually high). Positions are lagged one bar.

    Exit rules (stop_z always applies):
      z_zero  — exit when z crosses back through exit_z (original behavior);
      z_band  — exit when |z| <= exit_band (earlier profit-taking);
      time    — ignore z for exit, close after max_hold_bars.
    max_hold_bars > 0 adds a hard time cap to any mode. Default parameters
    reproduce the original strategy exactly.

    Spread basis:
      log — OLS on log prices (default, validated);
      raw — OLS on plain prices instead of logs.

    Entry gates (all must pass; applied at the entry bar only):
      "adf" — residual ADF t-stat over the lookback window < -2.86
      "vol" — current residual std at/below its trailing median (skip
      top-half volatility regimes).
    """
    if exit_mode not in ("z_zero", "z_band", "time"):
        raise ValueError(f"unknown exit_mode: {exit_mode}")
    if spread_mode not in ("log", "raw"):
        raise ValueError(f"unknown spread_mode: {spread_mode}")
    aligned = pd.DataFrame({"close_a": df_a["close"], "close_b": df_b["close"]}).dropna()
    aligned["ret_a"] = aligned["close_a"].pct_change().fillna(0.0)
    aligned["ret_b"] = aligned["close_b"].pct_change().fillna(0.0)

    if spread_mode == "log":
        px_a, px_b = np.log(aligned["close_a"]), np.log(aligned["close_b"])
    else:
        px_a, px_b = aligned["close_a"], aligned["close_b"]
    cov = px_a.rolling(lookback).cov(px_b)
    var_b = px_b.rolling(lookback).var().replace(0, np.nan)
    beta = cov / var_b
    beta = beta.where(beta > 0)  # NaN for zero-variance / non-positive hedge (no fill/clip)
    alpha = px_a.rolling(lookback).mean() - beta * px_b.rolling(lookback).mean()
    residual = px_a - (alpha + beta * px_b)
    mean = residual.rolling(lookback).mean()
    std = residual.rolling(lookback).std().replace(0, np.nan)
    aligned["hedge_beta"] = beta
    aligned["spread"] = residual
    aligned["mean"] = mean
    aligned["std"] = std
    aligned["z_score"] = (residual - mean) / std

    resid_vals = aligned["spread"].to_numpy()
    adf_vals = np.full(len(aligned), np.nan)
    if "adf" in entry_gates:
        for i in range(lookback, len(aligned)):
            window = resid_vals[i - lookback + 1:i + 1]
            if np.isfinite(window).all():
                adf_vals[i] = adf_stat(window)
    std_vals = aligned["std"].to_numpy()
    std_med = pd.Series(std_vals).rolling(60, min_periods=20).median().to_numpy()

    z_vals = aligned["z_score"].to_numpy()
    positions = np.zeros(len(aligned), dtype=int)
    pos = 0
    prev_z = np.nan
    entry_bar = None
    for i, z in enumerate(z_vals):
        if not np.isfinite(z):
            # Hold through gaps (prev reset blocks gap-bridged entries), but a
            # hard time cap still applies even when z cannot be evaluated.
            if (pos != 0 and max_hold_bars > 0 and entry_bar is not None
                    and i - entry_bar >= max_hold_bars):
                pos = 0
                entry_bar = None
            positions[i] = pos
            prev_z = np.nan
            continue
        crossing_back = np.isfinite(prev_z)
        if pos == 0:
            gated = False
            if "adf" in entry_gates and not (
                    np.isfinite(adf_vals[i]) and adf_vals[i] < ADF_5PCT):
                gated = True
            if "vol" in entry_gates and not (
                    np.isfinite(std_vals[i]) and np.isfinite(std_med[i])
                    and std_vals[i] <= std_med[i]):
                gated = True
            if z >= entry_z and (not require_reversion or (crossing_back and z < prev_z)) and not gated:
                pos = -1
            elif z <= -entry_z and (not require_reversion or (crossing_back and z > prev_z)) and not gated:
                pos = 1
            if pos != 0:
                entry_bar = i
        else:
            timed_out = (
                max_hold_bars > 0 and entry_bar is not None
                and i - entry_bar >= max_hold_bars
            )
            stopped = (pos == -1 and z >= stop_z) or (pos == 1 and z <= -stop_z)
            if exit_mode == "time":
                exited = timed_out or stopped
            elif exit_mode == "z_band":
                band = exit_band if exit_band > 0 else exit_z
                exited = (timed_out or stopped
                          or (pos == -1 and z <= band)
                          or (pos == 1 and z >= -band))
            else:  # z_zero — identical to the original rule by default
                exited = (timed_out or stopped
                          or (pos == -1 and z <= exit_z)
                          or (pos == 1 and z >= -exit_z))
            if exited:
                pos = 0
                entry_bar = None
        positions[i] = pos
        prev_z = z

    aligned["position"] = positions
    prev_pos = pd.Series(positions, index=aligned.index).shift(1).fillna(0.0)
    beta_lag = beta.shift(1).fillna(1.0).clip(0.05, 20.0)
    leg_b_notional = notional_per_leg * beta_lag
    gross = prev_pos * (notional_per_leg * aligned["ret_a"] - leg_b_notional * aligned["ret_b"])
    turnover = prev_pos.diff().abs().fillna(0.0)
    cost_rate = (fee_bps_per_leg + slippage_bps_per_leg) / 10000.0
    costs = turnover * cost_rate * (notional_per_leg + leg_b_notional)
    aligned["gross_pnl"] = gross
    aligned["costs"] = costs
    aligned["pnl"] = gross - costs
    aligned["cum_pnl"] = aligned["pnl"].cumsum()
    aligned["drawdown"] = aligned["cum_pnl"] - aligned["cum_pnl"].cummax()

    trades = int((turnover > 0).sum() // 2)
    summary = {
        "bars_tested": int(len(aligned)),
        "completed_trades_est": trades,
        "gross_pnl_usdt": round(float(gross.sum()), 2),
        "costs_usdt": round(float(costs.sum()), 2),
        "total_pnl_usdt": round(float(aligned["cum_pnl"].iloc[-1]), 2),
        "max_drawdown_usdt": round(float(aligned["drawdown"].min()), 2),
        "mean_hedge_beta": round(float(beta.mean()), 3),
        "bars_in_market": int((positions != 0).sum()),
    }
    return aligned, summary


if __name__ == "__main__":
    import os

    # Verified against https://contract.mexc.com/api/v1/contract/detail
    SYMBOL_A = "XAU_USDT"
    SYMBOL_B = "SILVER_USDT"
    DAYS = 180
    LOOKBACKS = (30, 60, 120)

    df_a = fetch_mexc_4h_klines(SYMBOL_A, days_back=DAYS)
    df_b = fetch_mexc_4h_klines(SYMBOL_B, days_back=DAYS)

    rows = []
    for lookback in LOOKBACKS:
        results, stats = backtest_zscore_mean_reversion(
            df_a, df_b, lookback=lookback, entry_z=2.0, exit_z=0.0,
            stop_z=3.5, notional_per_leg=50.0,
            require_reversion=True, fee_bps_per_leg=2.0, slippage_bps_per_leg=2.0,
        )
        diag = z_diagnostics(results, lookback)
        rows.append((lookback, stats, diag))
        print(f"lookback={lookback}", stats)

    report_path = os.path.join(os.path.dirname(__file__), "REPORT.md")
    write_report(report_path, rows, DAYS, (SYMBOL_A, SYMBOL_B))
    print("Report written to", report_path)