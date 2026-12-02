# Portfolio constraint report ($50/trade, 180d MEXC 4H)

Entry gating by top-K |z| rank; exits/stops always allowed. PnL recomputed exactly on the constrained path (lagged positions, beta-scaled legs, 2bps slippage).

| Max positions | Net | Max DD | Trades | XPT-overlap bars | Max simultaneous |
|---:|---:|---:|---:|---:|---:|
| 1 | 9.07 | -2.82 | 20 | 0 | 1 |
| 2 | 24.53 | -3.68 | 30 | 17 | 2 |
| 4 | 24.53 | -3.68 | 30 | 17 | 2 |

Independent (unconstrained) sum: +24.53 net, -3.68 DD, 30 trades.

