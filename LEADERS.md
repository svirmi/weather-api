# Leaders list (living roster — update on every promotion/rejection)

## Core (live signals, $50/trade)
| Pair | Live config | Status |
|---|---|---|
| XAU/XAG | 60/2.0, z-score | OOS-positive both venues; steadiest book |
| XPT/XPD | 30/2.2, z-score | OOS-positive both venues; earliest live (~Dec 9); params wander — Dec-9 own-data check decides final lookback |

## Satellite (live signals, $50/trade, never core-sized)
| Pair | Live config | Status |
|---|---|---|
| OP/AVAX | 90/2.4, z-score (range-breakout variant endorsed) | OOS-positive both venues + both entry rules; ~2 trades/mo; gap risk acknowledged |

## Validated, waiting for our bars (collect, no signals yet)
| Pair | Candidate config | Status |
|---|---|---|
| OP/ARB | 30/1.8 | OOS-positive both venues, 24 Binance trades, params agree across venues; ARB collection starts with next collector deploy |
| OP/APT | 30/2.0 (Binance) vs 60/2.2 (MEXC) — unresolved | OOS-positive both venues (+29.34 Binance); needs own-data verdict on lookback before any signal config |

## Prospects (MEXC-only, need Binance validation)
OP/NEAR, ARB/SOL, NEAR/APT, AVAX/NEAR, OP/SOL — screened 2026-12-02, mixed OOS, small samples.

## Rejected (do not revisit without new evidence)
XAG/XPT (shared legs, no diversification) · SILVER/XPD (OOS-negative) · SILVER_USD1/*, GLD/XAU (same-asset dust) · KO/PEP, Brent/WTI, SPY/QQQ (sub-cost variance) · ADA/SOL, LTC/ALGO, AVAX/SOL, NEAR/SOL, APT/SOL (rotation trenders) · SPY/XAU (unvalidatable) · 1m intraday (no edge) · raw-ratio entries, ADF/vol gates (tested, lose).

## Operating rules
- $50/trade fixed; ratchet +$10 per +$25 profit, cap $100, only after all live pairs are signaling.
- New pair needs: gate PASS + 2-venue OOS-positive + pain ratio < 1 + both legs liquid (<4 bps) before live signals.
- Numbers behind this roster: `LEADERS_BASELINE.md` (pinned tag `leaders-baseline-2026-12-02`), `BINANCE_VALIDATION.md`, `BINANCE_VALIDATION_ALTS.md`, `ALT_L1_SCREEN.md`.
