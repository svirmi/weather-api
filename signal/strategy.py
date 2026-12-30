"""Pairs mean-reversion strategy shared by live service and backtests.

Bars are 4H ask closes indexed by UTC epoch seconds. The implementation mirrors
scripts/backtest/backtest.py exactly: rolling OLS residual of log(A) on log(B),
z-score, crossing-back entries, zero-cross exits and a hard stop.
"""

import math

import numpy as np
import pandas as pd

PAIRS = [
    {"id": "XPT-XPD", "num": "XPTUSDT", "den": "XPDUSDT", "lookback": 30, "entry_z": 2.2, "exit_z": 0.0, "stop_z": 3.5},
    {"id": "OP-AVAX", "num": "OPUSDT", "den": "AVAXUSDT", "lookback": 90, "entry_z": 2.4, "exit_z": 0.0, "stop_z": 3.5},
    {"id": "OP-APT", "num": "OPUSDT", "den": "APTUSDT", "lookback": 30, "entry_z": 2.0, "exit_z": 0.0, "stop_z": 3.5},
    {"id": "OP-NEAR", "num": "OPUSDT", "den": "NEARUSDT", "lookback": 90, "entry_z": 2.0, "exit_z": 0.0, "stop_z": 3.5},
]

# Standard per-trade size in USDT. Leg B is scaled by the hedge beta.
DEFAULT_NOTIONAL = 50.0

# Residual t-statistic bar for the turbulence guard. This is a one-lag AR(1)
# t-statistic, NOT an augmented Dickey-Fuller statistic: no lagged difference
# terms, no trend term, no lag selection — so Dickey-Fuller critical values do
# not apply to it. Treat it as an ordinal turbulence score only.
ADF_5PCT = -2.86  # Deprecated: kept so existing dashboards keep rendering.

# Turbulence guard: block NEW entries when the trailing residual window scores
# above this bar. Exits always run. Calibrated 2026-12-02 on 180d of
# MEXC 4H bars: the three leaders sit below this bar on ~92-95% of trailing
# windows, so it trims only the most non-reverting episodes. NOTE: this is a
# tuned heuristic, not a stationarity test — these same leaders fail the -2.86
# bar ~85% of the time, so gating on that would kill the book.
GUARD_RESID_TSTAT_MAX = -1.0

# Deprecated: the value named it an ADF statistic. Kept for callers that
# reference it; behaviour is identical to GUARD_RESID_TSTAT_MAX.
GUARD_ADF_MAX = GUARD_RESID_TSTAT_MAX


def guard_blocks_entry(tstat_value: float) -> bool:
    """True when a fresh entry must be suppressed by the turbulence guard."""
    return math.isfinite(tstat_value) and tstat_value > GUARD_RESID_TSTAT_MAX


def aligned_frame(bars_a: pd.DataFrame, bars_b: pd.DataFrame) -> pd.DataFrame:
    """Align two ask-price bar frames by timestamp."""
    a = bars_a["ask"] if "ask" in bars_a else bars_a["close"]
    b = bars_b["ask"] if "ask" in bars_b else bars_b["close"]
    return pd.concat([a, b], axis=1, keys=["a", "b"]).dropna().sort_index()


def rolling_residual(aligned: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """Return log prices, hedge beta, residual and z-score.

    Canonical NaN-skip semantics (matches Go engine): beta is NaN when
    variance is zero or the hedge is non-positive (no fillna/clip fallback);
    residual and z are NaN for those windows. The first valid z appears at
    index 2*lookback-1.
    """
    out = pd.DataFrame(index=aligned.index)
    la, lb = np.log(aligned["a"]), np.log(aligned["b"])
    out["la"], out["lb"] = la, lb
    cov = la.rolling(lookback).cov(lb)
    var = lb.rolling(lookback).var()
    beta = cov / var.replace(0, np.nan)
    beta = beta.where(beta > 0)  # NaN for zero-variance or non-positive hedge
    alpha = la.rolling(lookback).mean() - beta * lb.rolling(lookback).mean()
    out["beta"] = beta
    out["residual"] = la - (alpha + beta * lb)
    avg = out["residual"].rolling(lookback).mean()
    sd = out["residual"].rolling(lookback).std().replace(0, np.nan)
    out["z"] = (out["residual"] - avg) / sd
    return out


def _replay(z: pd.Series, entry_z: float, exit_z: float, stop_z: float, guard_at=None):
    """Shared position replay; optionally suppress fresh entries at bar i."""
    positions = np.zeros(len(z), dtype=int)
    blocked = np.zeros(len(z), dtype=bool)
    pos = 0
    prev_z = np.nan
    values = z.to_numpy()
    for i, z_val in enumerate(values):
        if not np.isfinite(z_val):
            positions[i] = pos
            prev_z = np.nan
            continue
        crossing_back = np.isfinite(prev_z)
        next_pos = pos
        if pos == 0:
            if z_val >= entry_z and crossing_back and z_val < prev_z:
                next_pos = -1
            elif z_val <= -entry_z and crossing_back and z_val > prev_z:
                next_pos = 1
        elif pos == -1:
            if z_val <= exit_z or z_val >= stop_z:
                next_pos = 0
        elif pos == 1:
            if z_val >= -exit_z or z_val <= -stop_z:
                next_pos = 0
        if pos == 0 and next_pos != 0 and guard_at is not None and guard_at(i):
            next_pos = 0
            blocked[i] = True
        pos = next_pos
        positions[i] = pos
        prev_z = z_val
    return pd.Series(positions, index=z.index), pd.Series(blocked, index=z.index)


def replay_positions(z: pd.Series, entry_z: float, exit_z: float, stop_z: float) -> pd.Series:
    """Replay the z-score path into positions with crossing-back entries.

    Canonical semantics (matches Go engine): on a non-finite z the previous
    position is held (not forced flat) and prev is reset to NaN, so an entry
    always requires two consecutive finite bars with a turn toward zero.
    """
    positions, _ = _replay(z, entry_z, exit_z, stop_z)
    return positions


def replay_positions_with_guard(
    z: pd.Series, residual: pd.Series, lookback: int,
    entry_z: float, exit_z: float, stop_z: float,
):
    """Replay with the turbulence guard checked at every fresh entry bar.

    A suppressed entry leaves the book flat and is re-evaluated on the next
    bar, so a blocked entry cannot reappear without passing the guard.
    """
    residuals = residual.to_numpy()

    def guard_at(i):
        window = residuals[max(0, i - lookback + 1):i + 1]
        if len(window) < 3 or not np.isfinite(window).all():
            return False
        return guard_blocks_entry(resid_tstat(window))

    return _replay(z, entry_z, exit_z, stop_z, guard_at=guard_at)


def calculate_signal(bars_a: pd.DataFrame, bars_b: pd.DataFrame, cfg: dict) -> dict:
    """Current signal state for one pair."""
    out = {
        "pair": cfg["id"], "state": "FLAT", "position": 0, "ts": 0,
        "z": 0.0, "hedge_beta": 0.0, "ask_a": 0.0, "ask_b": 0.0,
        "notional_a": DEFAULT_NOTIONAL, "notional_b": 0.0,
        "entry_z": cfg["entry_z"], "exit_z": cfg["exit_z"], "stop_z": cfg["stop_z"],
        "reason": "insufficient data",
        "resid_tstat": 0.0, "adf_stat": 0.0, "guard_blocked": False,
    }
    aligned = aligned_frame(bars_a, bars_b)
    if len(aligned) < 2 * cfg["lookback"]:
        return out
    stats = rolling_residual(aligned, cfg["lookback"])
    if stats["z"].notna().sum() == 0:
        return out
    positions, blocked = replay_positions_with_guard(
        stats["z"], stats["residual"], cfg["lookback"],
        cfg["entry_z"], cfg["exit_z"], cfg["stop_z"],
    )
    last = stats.iloc[-1]
    pos = int(positions.iloc[-1])
    beta = float(last["beta"])
    window = stats["residual"].iloc[-cfg["lookback"]:].to_numpy()
    tstat = resid_tstat(window) if (len(window) >= 3 and np.isfinite(window).all()) else math.nan
    guard_blocked = bool(blocked.iloc[-1])
    if guard_blocked:
        reason = "turbulence guard: residual non-reverting"
    elif pos:
        reason = ""
    else:
        reason = "no active signal"
    out.update({
        "ts": int(stats.index[-1]),
        "z": float(last["z"]) if np.isfinite(last["z"]) else 0.0,
        "hedge_beta": beta,
        "ask_a": float(aligned["a"].iloc[-1]),
        "ask_b": float(aligned["b"].iloc[-1]),
        "notional_a": DEFAULT_NOTIONAL,
        "notional_b": DEFAULT_NOTIONAL * beta,
        "position": pos,
        "state": {1: "LONG_A_SHORT_B", -1: "SHORT_A_LONG_B", 0: "FLAT"}[pos],
        "reason": reason,
        "resid_tstat": float(tstat) if math.isfinite(tstat) else 0.0,
        "adf_stat": float(tstat) if math.isfinite(tstat) else 0.0,  # deprecated alias
        "guard_blocked": guard_blocked,
    })
    return out


def resid_tstat(residual: np.ndarray) -> float:
    """One-lag residual t-statistic (slope-1)/se from a regression of r_t on
    r_{t-1}. Mirrors the Go engine, but it is not an augmented Dickey-Fuller
    test: no lagged differences, trend term or lag selection, so Dickey-Fuller
    critical values do not apply. Treat the result as an ordinal score."""
    x, y = residual[:-1], residual[1:]
    if len(x) < 3:
        return math.nan
    X = np.column_stack([np.ones(len(x)), x])
    coeffs = np.linalg.lstsq(X, y, rcond=None)[0]
    err = y - X @ coeffs
    sigma2 = float(err @ err) / max(1, len(y) - 2)
    var_x = float(((x - x.mean()) ** 2).sum())
    if var_x <= 0:
        return math.nan
    se = math.sqrt(sigma2 / var_x)
    return float((coeffs[1] - 1) / se) if se > 0 else math.nan


# Deprecated: the name claimed a rigor this estimator does not have. Kept so
# existing dashboards and tests keep rendering; new code uses resid_tstat.
def adf_stat(residual: np.ndarray) -> float:
    """Deprecated alias of resid_tstat."""
    return resid_tstat(residual)


def diagnose_pair(bars_a: pd.DataFrame, bars_b: pd.DataFrame, cfg: dict) -> dict:
    """Realtime cointegration diagnostics for one pair."""
    out = {
        "pair": cfg["id"], "from": 0, "to": 0, "bars": 0,
        "hedge_beta": 0.0, "alpha": 0.0, "correlation": 0.0, "residual": 0.0,
        "z": 0.0, "ar1": 0.0, "half_life_bars": 0.0, "resid_tstat": 0.0,
        "adf_stat": 0.0, "reason": "insufficient data",
    }
    aligned = aligned_frame(bars_a, bars_b)
    lookback = cfg["lookback"]
    if len(aligned) < lookback + 2:
        return out
    stats = rolling_residual(aligned, lookback)
    last = stats.iloc[-1]
    window = stats["residual"].iloc[-lookback:].to_numpy()
    if len(window) < 3 or not np.isfinite(window).all():
        out["reason"] = "insufficient residual history"
        return out
    x, y = window[:-1], window[1:]
    xv = x - x.mean()
    denom = float((xv**2).sum())
    ar1 = float((xv * (y - y.mean())).sum() / denom) if denom > 0 else math.nan
    half_life = -math.log(2) / math.log(ar1) if 0 < ar1 < 1 else math.nan
    tstat = resid_tstat(window)
    out.update({
        "from": int(aligned.index[-lookback]),
        "to": int(aligned.index[-1]),
        "bars": len(aligned),
        "hedge_beta": float(last["beta"]),
        "alpha": float(np.log(aligned["a"].iloc[-1]) - last["beta"] * np.log(aligned["b"].iloc[-1]) - last["residual"]),
        "correlation": float(aligned["a"].iloc[-lookback:].corr(aligned["b"].iloc[-lookback:])),
        "residual": float(last["residual"]),
        "z": float(last["z"]) if np.isfinite(last["z"]) else 0.0,
        "ar1": ar1,
        "half_life_bars": half_life,
        "resid_tstat": tstat,
        "adf_stat": tstat,  # deprecated alias
        "reason": "",
    })
    return out
