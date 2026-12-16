# Leaders list (living roster — update on every promotion/rejection)

## Core (live signals, $50/trade)
| Pair | Live config | Status |
|---|---|---|
| XAU/XAG | 60/2.0, z-score | OOS-positive both venues; steadiest book |
| XPT/XPD | 30/2.2, z-score | CONDITIONAL: OOS-positive both venues but pain 1.47 and fresh-window OOS decayed +0.57 → +0.15 (Dec-6 re-run). Earliest live (~Dec 9). Dec-9 own-data check decides: hold at small size or demote |

## Satellite (live signals, $50/trade, never core-sized)
| Pair | Live config | Status |
|---|---|---|
| OP/AVAX | 90/2.4, z-score (range-breakout variant endorsed) | OOS-positive both venues + both entry rules; ~2 trades/mo; gap risk acknowledged. Draft STRATEGY_PLAN proposed monitor-only — overruled for now: two-venue + two-variant evidence stands until Feb own-data WF says otherwise |

## Validated, waiting for our bars (collect, no signals yet)
| Pair | Candidate config | Status |
|---|---|---|
| OP/ARB | 30/1.8 | OOS-positive both venues, 24 Binance trades, params agree across venues; ARB collection starts with next collector deploy |
| OP/APT | 30/2.0 (Binance) vs 60/2.2 (MEXC) — unresolved | OOS-positive both venues (+29.34 Binance); needs own-data verdict on lookback before any signal config |

## Prospects (MEXC-only, need Binance validation)
OP/NEAR, ARB/SOL, NEAR/APT, AVAX/NEAR, OP/SOL — screened 2026-12-02, mixed OOS, small samples.
ETH/XRP — watchlist 2026-12-16 (from 3-mo daily screen): MEXC 4H gate PASS (ADF −6.91, HL 7.07 bars, resid/cost 21.8×), full-sample 60/2.0 +$9.86 / DD −$3.57 / 12 trades, but WF OOS only +$0.89 / DD −$3.57 / 5 trades (folds +0.49/−2.03/+2.43). Marginal — needs Binance validation and own collector data; ETHUSDT/XRPUSDT not collected yet. Remind at next check.

## Parked: failed the gate, not promoted (do not screen further without a slower strategy)
XAU/XPT — no-confirmation variant +2.72/12 trades looked alive on MEXC, but gate FAILs at every lookback (HL 15–17 bars: slow rotation, same disease as ADA/KO/PEP). The no-confirmation entry rule itself stays an experiment: it changes the live engine's core rule and needs all-pairs validation, not one pair's screen.

## Rejected (do not revisit without new evidence)
XAG/XPT (shared legs, no diversification) · SILVER/XPD (OOS-negative) · SILVER_USD1/*, GLD/XAU (same-asset dust) · KO/PEP, Brent/WTI, SPY/QQQ (sub-cost variance) · ADA/SOL, LTC/ALGO, AVAX/SOL, NEAR/SOL, APT/SOL (rotation trenders) · SPY/XAU (unvalidatable) · 1m intraday (no edge) · raw-ratio entries, ADF/vol gates (tested, lose).

## Operating rules
- $50/trade fixed; ratchet +$10 per +$25 profit, cap $100, only after all live pairs are signaling.
- New pair needs: gate PASS + 2-venue OOS-positive + pain ratio < 1 + both legs liquid (<4 bps) before live signals.
- Execution (verified 2026-12-09 vs MEXC contract specs): integer contracts (`volScale: 0`), min 1 lot/leg.
  All live legs clear minimums by >10x at $50 (smallest leg XPD ~28 lots; smallest minimum <$4).
  Binding constraint is top-of-book depth (XPT p50 ~$214), not minimums. Floor: below ~$10/trade
  the 1-lot granularity starts distorting the hedge. Crypto legs currently zero taker fee;
  metals 2bps = as modeled — re-check fee schedule before live size.
- Numbers behind this roster: `LEADERS_BASELINE.md` (pinned tag `leaders-baseline-2026-12-02`), `BINANCE_VALIDATION.md`, `BINANCE_VALIDATION_ALTS.md`, `ALT_L1_SCREEN.md`.
