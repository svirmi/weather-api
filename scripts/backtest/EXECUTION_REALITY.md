# Execution reality check — own Binance L1 vs backtest assumptions (2026-12-01)

The backtests use MEXC 4H **close** prices and assume 2 bps fee + 2 bps slippage
per leg. This check measures what our own collected L1 feed actually looks like,
to test whether that friction assumption is plausible. It is a proxy for
executability, not an exact MEXC cost measurement: our feed is Binance
bookTicker L1 (top bid/ask + resting size), not MEXC trades.

## Method

- Four 1-hour windows per symbol, offset 0 / 24 / 48 / 72 hours from collection
  time (14,392 rows for the metals, 10,796 for OP/AVAX which were added later).
- Spread = `(ask - bid) / mid * 1e4`, per 1 Hz row.
- Staleness = `ts - exchTime` (local receive second minus bookTicker transaction
  time). Raw JSON: `/tmp/opencode/execution_reality.json`.

## Measured

| Symbol | spread p50 | p95 | max | stale p50 | stale p95 | stale max | >60 s stale |
|---|---:|---:|---:|---:|---:|---:|---:|
| XAUUSDT | 0.027 bps | 0.028 | 0.80 | 0 s | 1 s | 6 s | 0.0% |
| XAGUSDT | 2.301 bps | 2.322 | 6.79 | 0 s | 1 s | 6 s | 0.0% |
| XPTUSDT | 1.117 bps | 2.277 | 4.47 | 3 s | 89 s | 348 s | 8.8% |
| XPDUSDT | 1.570 bps | 2.906 | 4.64 | 4 s | 64 s | 233 s | 5.4% |
| OPUSDT | 1.411 bps | 1.470 | 4.34 | 0 s | 2 s | 7 s | 0.0% |
| AVAXUSDT | 1.547 bps | 1.571 | 3.14 | 0 s | 1 s | 4 s | 0.0% |

No crossed quotes and no zero spreads in any sample.

## Interpretation

1. **The median cost assumption is conservative.** Round-trip half-spread cost
   is ~0.79 bps of notional for XAU/XAG (beta 0.505) and ~1.32 bps for XPT/XPD
   (beta 0.795), versus the 8 bps/round-trip the backtest charges (2 bps fee +
   2 bps slippage, applied to both legs on entry and exit). A very wide quote is
   rare. On median spreads alone, friction does not explain the tiny PnL.
2. **The real problem is staleness on the thin metals.** XPT and XPD quotes are
   >60 s old in 8.8% / 5.4% of samples (p95 89 s / 64 s, max 348 s / 233 s).
   A displayed spread on a minutes-old quote is not executable; realized
   slippage there can exceed the modeled 2 bps. This applies directly to the
   currently selected primary pair, XPT/XPD. XAU/XAG quotes are fresh (max 6 s).
3. This is one-sided evidence: MEXC-side depth and actual fill prices were not
   collected, so it bounds the problem but does not quantify live PnL.

## Implication

Execution checks strengthen the case for XAU/XAG on freshness, but the 1H
MEXC walk-forward (`WALK_FORWARD_1H.md`) shows no robust edge for either pair;
higher frequency produced more trades and more drawdown, not more net PnL.
Neither result alone justifies switching the live pair.
