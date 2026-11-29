# Pair screening report

Same strategy for every pair: rolling OLS hedge-ratio residual of log(A) on log(B), lookback 60 bars (robustness check 120), entry |z|>2.0 with crossing-back confirmation, exit at z=0, stop ±3.5, no fees (slippage 2bps shown separately).

| Pair | LB | Net (0 cost) | Net (2bps slip) | Trades | Max DD | Beta | mean z | z AC1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| XAU_USDT / SILVER_USDT | 60 | 85.59 | 76.92 | 14 | -25.24 | 0.533 | 0.030 | 0.903 |
| XAU_USDT / SILVER_USDT | 120 | 51.25 | 47.60 | 6 | -47.63 | 0.562 | -0.067 | 0.939 |
| XPT_USDT / XPD_USDT | 60 | 108.39 | 99.76 | 12 | -107.27 | 0.787 | 0.100 | 0.888 |
| XPT_USDT / XPD_USDT | 120 | -18.69 | -22.07 | 5 | -99.15 | 0.720 | 0.285 | 0.930 |
| XPT_USDT / COPPER_USDT | 60 | 3.90 | -4.47 | 12 | -204.04 | 0.919 | -0.004 | 0.912 |
| XPT_USDT / COPPER_USDT | 120 | 59.54 | 52.24 | 9 | -83.07 | 0.896 | -0.070 | 0.945 |
| XAU_USDT / COPPER_USDT | 60 | -60.92 | -71.47 | 16 | -139.04 | 0.650 | 0.029 | 0.942 |
| XAU_USDT / COPPER_USDT | 120 | -0.88 | -6.81 | 9 | -56.26 | 0.634 | 0.069 | 0.972 |
| SILVER_USDT / COPPER_USDT | 60 | -83.50 | -94.87 | 13 | -155.28 | 1.214 | 0.010 | 0.943 |
| SILVER_USDT / COPPER_USDT | 120 | 160.88 | 153.33 | 8 | -61.75 | 1.233 | 0.012 | 0.964 |

## Ranking (lookback 60, robust = positive at both 60 and 120)

| Rank | Pair | Robust | Net 60 | Net 120 | Net/DD |
|---:|---|---|---:|---:|---:|
| 1 | XAU_USDT / SILVER_USDT | yes | 85.59 | 51.25 | 3.39 |
| 2 | XPT_USDT / COPPER_USDT | yes | 3.90 | 59.54 | 0.02 |
| 3 | XPT_USDT / XPD_USDT | no | 108.39 | -18.69 | 1.01 |
| 4 | XAU_USDT / COPPER_USDT | no | -60.92 | -0.88 | -0.44 |
| 5 | SILVER_USDT / COPPER_USDT | no | -83.50 | 160.88 | -0.54 |

Caveats: one in-sample 180-day window, MEXC 4H klines, no funding/borrow, parameters not walk-forward validated.
