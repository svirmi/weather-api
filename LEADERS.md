# Leaders list (living roster — update on every promotion/rejection)

## Core (live signals, $50/trade)
| Pair | Live config | Status |
|---|---|---|
| XPT/XPD | 30/2.2, z-score | CONDITIONAL: OOS-positive both venues but pain 1.47 and fresh-window OOS decayed +0.57 → +0.15 (Dec-6 re-run). Earliest live (~Dec 9). Dec-9 own-data check decides: hold at small size or demote |

## Satellite (live signals, $50/trade, never core-sized)
| Pair | Live config | Status |
|---|---|---|
| OP/AVAX | 90/2.4, z-score (range-breakout variant endorsed) | OOS-positive both venues + both entry rules; ~2 trades/mo; gap risk acknowledged. Draft STRATEGY_PLAN proposed monitor-only — overruled for now: two-venue + two-variant evidence stands until Feb own-data WF says otherwise |
| OP/APT | 30/2.0, z-score (added 2026-12-16) | OOS-positive both venues (Binance +29.34, 16 trades); fresh MEXC 2026-12-16 gate PASS (36×), WF OOS +12.32 / DD −0.94 / 4 trades, 3/3 folds positive. MEXC fresh favors 60/2.2 (+16.24 / DD −1.27) — live uses Binance-validated 30/2.0 pending own-data verdict on lookback conflict. APTUSDT collected; own bars warming |
| OP/NEAR | 90/2.0, z-score (added 2026-12-16) | Fresh MEXC 2026-12-16 gate PASS (ADF −5.65, HL 10.1 bars, resid/cost 65×), full +23.53 / DD −7.32 / 7 trades; WF OOS +23.02 / DD −9.64 / 6 trades, all 3 folds positive (+18.22/+2.61/+2.19). Needs Binance validation; NEARUSDT added to collector config (pending deploy), own bars warming |

## Validated, waiting for our bars (collect, no signals yet)
| Pair | Candidate config | Status |
|---|---|---|
| OP/ARB | 30/1.8 | OOS-positive both venues (Binance +19.14, 24 trades), params agree across venues; fresh MEXC 2026-12-16: gate PASS (32×) but WF OOS decayed to +$1.72 / DD −$14.73 / 10 trades (folds +7.21/−2.84/−2.65) — lower priority than OP/APT; own bars still accumulating |

## Prospects (MEXC-only, need Binance validation)
Fresh MEXC 4H screen 2026-12-16 (180d, $50 legs, 2bps slip, 0 fee) replaced the 2026-12-02 prose:
- **AVAX/NEAR — secondary**: gate PASS (ADF −6.33, HL 8.5, 40×), full 60/1.8 +$17.39 / DD −$5.53; WF OOS +$2.48 / DD −$5.53 / 3 trades (folds 0/+1.76/+0.72). Needs Binance; NEARUSDT added to collector config (pending deploy).
- **OP/SOL — secondary**: gate PASS (ADF −5.29, HL 11.0, 36×), full 90/2.2 +$11.30 / DD −$2.48; WF OOS +$4.20 / DD −$5.90 / 5 trades (folds +5.16/0/−0.96). Needs Binance; SOLUSDT not collected.
- ETH/XRP — watchlist 2026-12-16 (from 3-mo daily screen): MEXC 4H gate PASS (ADF −6.91, HL 7.07 bars, resid/cost 21.8×), full-sample 60/2.0 +$9.86 / DD −$3.57 / 12 trades, but WF OOS only +$0.89 / DD −$3.57 / 5 trades (folds +0.49/−2.03/+2.43). Marginal — needs Binance validation and own collector data; ETHUSDT/XRPUSDT not collected yet. Remind at next check.
- **Dropped on fresh data**: ARB/SOL — gate PASS but WF OOS −$7.38 / DD −$8.55 / 4 trades (folds −2.12/−5.26/0); prior +$23.82 was stale. NEAR/APT — gate FAIL (HL 13.2) and OOS +$0.54 → drop. ARB/AVAX — gate PASS but full DD −$27.16 / OOS DD −$18.24 → not watchlisted (pain too high).

## Parked: failed the gate, not promoted (do not screen further without a slower strategy)
XAU/XPT — no-confirmation variant +2.72/12 trades looked alive on MEXC, but gate FAILs at every lookback (HL 15–17 bars: slow rotation, same disease as ADA/KO/PEP). The no-confirmation entry rule itself stays an experiment: it changes the live engine's core rule and needs all-pairs validation, not one pair's screen.

## Rejected (do not revisit without new evidence)
XAG/XPT (delisted 2026-12-16: gate FAIL HL 14.3 bars; shared legs, no diversification) · XAU/XAG (delisted 2026-12-16: weak WF OOS −$0.76 / DD −$2.64) · SILVER/XPD (OOS-negative) · SILVER_USD1/*, GLD/XAU (same-asset dust) · KO/PEP, Brent/WTI, SPY/QQQ (sub-cost variance) · ADA/SOL, LTC/ALGO, AVAX/SOL, NEAR/SOL, APT/SOL (rotation trenders) · SPY/XAU (unvalidatable) · 1m intraday (no edge) · raw-ratio entries, ADF/vol gates (tested, lose).

## Operating rules
- $50/trade fixed; ratchet +$10 per +$25 profit, cap $100, only after all live pairs are signaling.
- New pair needs: gate PASS + 2-venue OOS-positive + pain ratio < 1 + both legs liquid (<4 bps) before live signals.
- Execution (verified 2026-12-09 vs MEXC contract specs): integer contracts (`volScale: 0`), min 1 lot/leg.
  All live legs clear minimums by >10x at $50 (smallest leg XPD ~28 lots; smallest minimum <$4).
  Binding constraint is top-of-book depth (XPT p50 ~$214), not minimums. Floor: below ~$10/trade
  the 1-lot granularity starts distorting the hedge. Crypto legs currently zero taker fee;
  metals 2bps = as modeled — re-check fee schedule before live size.
- Numbers behind this roster: `LEADERS_BASELINE.md` (pinned tag `leaders-baseline-2026-12-02`), `BINANCE_VALIDATION.md`, `BINANCE_VALIDATION_ALTS.md`, `ALT_L1_SCREEN.md`.
