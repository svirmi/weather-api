import time

import numpy as np
import pandas as pd
import requests

BASE_URL = "https://contract.mexc.com"


def fetch_mexc_4h_klines(
    symbol: str,
    days_back: int = 180,
    interval: str = "Hour4",
) -> pd.DataFrame:
    """Fetch historical 4H klines from MEXC contract market API in chunks."""
    now_sec = int(time.time())
    start_sec = now_sec - days_back * 86400
    step_sec = 4 * 3600

    all_rows = []
    cursor_start = start_sec

    while cursor_start < now_sec:
        # Request ~500 4H candles per batch
        cursor_end = min(now_sec, cursor_start + step_sec * 500)
        url = f"{BASE_URL}/api/v1/contract/kline/{symbol}"
        params = {
            "interval": interval,
            "start": cursor_start,
            "end": cursor_end,
        }

        for attempt in range(4):
            try:
                resp = requests.get(url, params=params, timeout=15)
                if resp.status_code == 429 and attempt < 3:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                resp.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 3:
                    raise
                time.sleep(0.5 * (attempt + 1))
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


def backtest_zscore_mean_reversion(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    lookback: int = 120,
    entry_z: float = 2.0,
    exit_z: float = 0.0,
    stop_z: float = 3.5,
    notional_per_leg: float = 1000.0,
) -> tuple[pd.DataFrame, dict]:
    """
    Backtest spread mean reversion on log(close_a / close_b).
    Position state:
      +1 -> Long A / Short B (spread is unusually low / negative Z)
      -1 -> Short A / Long B (spread is unusually high / positive Z)
       0 -> Flat
    """
    aligned = pd.DataFrame(
        {
            "close_a": df_a["close"],
            "close_b": df_b["close"],
        }
    ).dropna()

    aligned["ret_a"] = aligned["close_a"].pct_change().fillna(0.0)
    aligned["ret_b"] = aligned["close_b"].pct_change().fillna(0.0)

    # Log ratio spread and rolling Z-score
    aligned["spread"] = np.log(aligned["close_a"] / aligned["close_b"])
    aligned["mean"] = aligned["spread"].rolling(lookback).mean()
    aligned["std"] = aligned["spread"].rolling(lookback).std()
    aligned["z_score"] = (aligned["spread"] - aligned["mean"]) / aligned["std"]

    # Optional volatility scaling using rolling return std
    vol_a = aligned["ret_a"].rolling(lookback).std()
    vol_b = aligned["ret_b"].rolling(lookback).std()
    vol_ratio = (vol_a / vol_b).replace([np.inf, -np.inf], np.nan).fillna(1.0).clip(0.25, 4.0)

    positions = np.zeros(len(aligned), dtype=int)
    pos = 0
    z_vals = aligned["z_score"].to_numpy()

    for i in range(len(aligned)):
        z = z_vals[i]
        if not np.isfinite(z):
            positions[i] = 0
            continue

        if pos == 0:
            if z >= entry_z:
                pos = -1  # Short A, Long B
            elif z <= -entry_z:
                pos = 1   # Long A, Short B
        elif pos == -1:
            if z <= exit_z or z >= stop_z:
                pos = 0
        elif pos == 1:
            if z >= -exit_z or z <= -stop_z:
                pos = 0

        positions[i] = pos

    aligned["position"] = positions
    # Use prior bar's position to avoid lookahead bias on current bar return
    prev_pos = pd.Series(positions, index=aligned.index).shift(1).fillna(0.0)

    # Volatility-scaled notional: B's size is adjusted by vol_a/vol_b so each
    # leg carries roughly equal risk. This is risk-neutral, not dollar-neutral.
    leg_a_notional = notional_per_leg
    leg_b_notional = notional_per_leg * vol_ratio.shift(1).fillna(1.0)

    aligned["pnl"] = prev_pos * (
        leg_a_notional * aligned["ret_a"] - leg_b_notional * aligned["ret_b"]
    )
    aligned["cum_pnl"] = aligned["pnl"].cumsum()
    aligned["drawdown"] = aligned["cum_pnl"] - aligned["cum_pnl"].cummax()

    trades = (prev_pos.diff().abs() > 0).sum() // 2
    total_pnl = float(aligned["cum_pnl"].iloc[-1])
    max_dd = float(aligned["drawdown"].min())

    summary = {
        "bars_tested": int(len(aligned)),
        "completed_trades_est": int(trades),
        "total_pnl_usdt": round(total_pnl, 2),
        "max_drawdown_usdt": round(max_dd, 2),
    }
    return aligned, summary


if __name__ == "__main__":
    # Verified against https://contract.mexc.com/api/v1/contract/detail
    SYMBOL_A = "XAU_USDT"
    SYMBOL_B = "SILVER_USDT"

    df_gold = fetch_mexc_4h_klines(SYMBOL_A, days_back=180)
    df_silver = fetch_mexc_4h_klines(SYMBOL_B, days_back=180)

    results, stats = backtest_zscore_mean_reversion(
        df_gold,
        df_silver,
        lookback=120,     # ~20 days of 4H bars
        entry_z=2.0,
        exit_z=0.0,
        stop_z=3.5,
        notional_per_leg=1000.0,
    )

    print("Backtest Summary:", stats)
    print(results[["close_a", "close_b", "z_score", "position", "cum_pnl"]].tail(10))