"""Cointegration pre-gate v1 for pair screens.

Cheap reject-filter only: kills dust (same-asset pairs, sub-cost variance)
and timescale mismatches (half-life far outside the 4H strategy's reach)
before the expensive walk-forward runs. Walk-forward still decides;
documented gate-passer: LTC/ALGO (rotation trend, killed by WF, not gate).

PASS iff 1.5 <= half_life_bars <= 12 AND resid_std/cost_ratio >= 6,
where cost = one round trip in bps of the $50 leg.
Calibrated 2026-12-02 on 11 pairs (see gate_metrics.py): all 3 leaders
PASS, 7 of 8 rejects FAIL.
"""
import math

import numpy as np

HL_MIN_BARS = 1.5
HL_MAX_BARS = 12.0
MIN_RESID_COST_RATIO = 6.0


def evaluate(residual: np.ndarray, resid_std: float, hedge_beta: float,
             fee_bps: float = 0.0, slip_bps: float = 2.0,
             adf_stat_fn=None) -> dict:
    """Evaluate the gate on a full-sample backtest residual."""
    resid = np.asarray(residual, dtype=float)
    resid = resid[np.isfinite(resid)]
    x, y = resid[:-1], resid[1:]
    xv = x - x.mean()
    denom = float((xv ** 2).sum())
    ar1 = float((xv * (y - y.mean())).sum() / denom) if denom > 0 and len(x) > 3 else math.nan
    hl = -math.log(2) / math.log(ar1) if 0 < ar1 < 1 else math.nan
    rtcost_bps = 2.0 * (fee_bps + slip_bps) * (1.0 + float(hedge_beta))
    ratio = float(resid_std * 1e4) / rtcost_bps if rtcost_bps > 0 else math.nan
    adf = adf_stat_fn(resid) if adf_stat_fn is not None else math.nan
    reasons = []
    if not (HL_MIN_BARS <= hl <= HL_MAX_BARS):
        reasons.append(f"half-life {hl:.1f} outside [{HL_MIN_BARS}, {HL_MAX_BARS}] bars")
    if not (ratio >= MIN_RESID_COST_RATIO):
        reasons.append(f"resid/cost {ratio:.1f} < {MIN_RESID_COST_RATIO}")
    return {
        "adf_full": adf, "half_life_bars": hl,
        "resid_std_bps": float(resid_std * 1e4),
        "roundtrip_cost_bps": rtcost_bps, "resid_cost_ratio": ratio,
        "pass": not reasons, "reasons": reasons,
    }
