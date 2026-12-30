# Beta-sized vs equal-dollar sizing — Binance 4H (2026-12-30)

Question: what if each leg used the same dollar amount ($50 + $50) instead of
the current beta-scaled hedge ($50 on leg A + `beta × $50` on leg B)?

- **Data:** Binance USDT-M 4H kline closes, 365 days, through the completed
  12:00 UTC Dec 30 2026 bucket (forming 16:00 bucket excluded).
- **Pairs / live configs:** XPT-XPD 30/2.2, OP-AVAX 90/2.4, OP-APT 30/2.0,
  OP-NEAR 90/2.0; stop ±3.5, exit z 0.
- **Costs:** $50 base notional, 0 fee, 2 bps slippage per leg (taker fees are
  excluded and would reduce both arms).
- **Identical signals:** z-scores, entries and exits are unchanged; only leg
  sizing differs. Equal-dollar effectively fixes beta = 1 and trades the raw
  ratio instead of the beta-hedged residual.
- **Walk-forward:** anchored 90d train / 30d test folds from `walk_forward.py`;
  the 4H grid is re-selected inside each training fold.
- Reproduce with `python3 scripts/backtest/compare_sizing.py`.

## Results (USD per $50 base notional)

| Pair | Sizing | Full net | Full DD | Last 60d | WF OOS net | WF OOS DD | Positive folds |
|---|---|---:|---:|---:|---:|---:|---:|
| **XPT-XPD** | beta | **+0.54** | **−5.82** | **−2.80** | **+4.75** | −6.80 | 5/8 |
| | equal | −2.33 | −5.86 | −3.48 | +4.58 | **−5.91** | 5/8 |
| **OP-AVAX** | beta | **+21.46** | **−6.90** | **+7.94** | **+20.13** | **−13.14** | **6/9** |
| | equal | +10.34 | −9.64 | +2.94 | −17.62 | −22.66 | 3/9 |
| **OP-APT** | beta | **+25.32** | **−14.79** | −5.69 | +6.78 | −15.63 | 5/9 |
| | equal | −4.19 | −21.66 | **−4.82** | **+19.82** | −15.73 | **7/9** |
| **OP-NEAR** | beta | −28.23 | −64.66 | **+3.35** | −49.06 | −65.25 | 2/9 |
| | equal | −31.48 | −58.66 | −4.07 | −32.45 | −39.82 | 2/9 |

Gross PnL / costs (full sample, beta vs equal): XPT-XPD +1.31/0.78 vs
−1.45/0.88; OP-AVAX +22.11/0.65 vs +10.90/0.56; OP-APT +26.64/1.32 vs
−2.87/1.32; OP-NEAR −27.48/0.74 vs −30.68/0.80.

### Walk-forward fold detail (net USD, lookback/entry)

| Pair | Sizing | F1 | F2 | F3 | F4 | F5 | F6 | F7 | F8 | F9 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XPT-XPD | beta | −0.7 | −2.4 | +1.6 | −3.5 | +5.5 | +1.6 | +2.5 | +0.1 | — |
| | equal | −1.3 | −1.4 | +1.8 | −3.5 | +4.0 | +0.9 | +3.6 | +0.5 | — |
| OP-AVAX | beta | +2.0 | +2.4 | −1.2 | −1.2 | −4.5 | +8.9 | +9.3 | +2.8 | +1.7 |
| | equal | +2.9 | −10.5 | +1.0 | +3.1 | −1.5 | −10.1 | 0.0 | −0.5 | −2.0 |
| OP-APT | beta | +1.3 | −4.6 | +1.0 | 0.0 | −2.7 | 0.0 | +8.0 | +2.8 | +1.1 |
| | equal | +1.1 | −4.9 | +0.1 | 0.0 | +1.1 | +1.2 | +17.6 | +2.1 | +1.6 |
| OP-NEAR | beta | −1.1 | −58.1 | 0.0 | −0.1 | +1.1 | 0.0 | +13.6 | 0.0 | −4.5 |
| | equal | −1.3 | −35.8 | +6.5 | −3.6 | +5.0 | 0.0 | 0.0 | −1.4 | −1.7 |

## Reading

- **XPT-XPD:** equal-dollar is worse over the full sample (+0.54 → −2.33) and
  the last 60 days (−2.80 → −3.48), with OOS essentially tied (+4.75 vs
  +4.58). It reduced the two recent live paper losses only because entry beta
  happened to be ~0.46–0.52 while XPT rose faster than XPD; that is timing,
  not a general edge.
- **OP-AVAX:** beta sizing is clearly superior — full net roughly doubles and
  walk-forward OOS stays positive (+20.13 vs −17.62, 6/9 vs 3/9 folds).
- **OP-APT:** mixed. Beta wins full sample and drawdown; equal wins OOS
  (+19.82 vs +6.78) but recent 60d is negative either way. Not a clear switch.
- **OP-NEAR:** negative either way, with or without sizing change; the pair
  itself remains the problem on Binance history.
- **Exposure caveat:** mean rolling beta is 0.84 (XPT-XPD), 1.13 (OP-AVAX),
  0.91 (OP-APT), 0.71 (OP-NEAR), so equal-dollar uses ~9–17% more gross
  notional on XPT-XPD/OP-NEAR and ~6% less on OP-AVAX. Part of the difference
  is exposure, not just hedging.
- **Backtest vs paper:** the backtest re-sizes leg B with the lagged rolling
  beta each bar; the paper book freezes entry beta. The frozen-vs-rolling
  mismatch and the guard-bypass bug are separate issues.

## Verdict

Keep beta sizing. Equal-dollar would have softened these two specific live
XPT/XPD losses but does not improve the historical or OOS evidence, materially
degrades OP-AVAX, and changes the strategy to a 1:1 ratio trade that would
need fresh two-venue validation. No production config changed.
