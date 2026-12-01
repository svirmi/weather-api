# Pair screening report

Same strategy for every pair: rolling OLS hedge-ratio residual of log(A) on log(B), lookback 60 bars (robustness check 120), entry |z|>2.0 with crossing-back confirmation, exit at z=0, stop ±3.5, no fees (slippage 2bps shown separately).

| Pair | LB | Net (0 cost) | Net (2bps slip) | Trades | Max DD | Beta | mean z | z AC1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| XAU_USDT / SILVER_USDT | 60 | 4.28 | 3.85 | 14 | -1.26 | 0.505 | 0.007 | 0.904 |
| XAU_USDT / SILVER_USDT | 120 | 2.56 | 2.38 | 6 | -2.38 | 0.507 | -0.065 | 0.939 |
| XPT_USDT / XPD_USDT | 60 | 8.83 | 8.40 | 12 | -3.13 | 0.795 | 0.070 | 0.879 |
| XPT_USDT / XPD_USDT | 120 | -0.93 | -1.10 | 5 | -4.96 | 0.694 | 0.288 | 0.930 |
| XPT_USDT / COPPER_USDT | 60 | 8.21 | 7.94 | 7 | -4.11 | 1.091 | -0.024 | 0.868 |
| XPT_USDT / COPPER_USDT | 120 | 3.83 | 3.47 | 8 | -4.40 | 0.956 | -0.038 | 0.942 |
| XAU_USDT / COPPER_USDT | 60 | 0.50 | 0.17 | 10 | -5.36 | 0.736 | 0.029 | 0.927 |
| XAU_USDT / COPPER_USDT | 120 | 7.00 | 6.88 | 3 | -2.12 | 0.667 | -0.031 | 0.968 |
| SILVER_USDT / COPPER_USDT | 60 | -0.40 | -0.68 | 6 | -9.07 | 1.374 | -0.062 | 0.928 |
| SILVER_USDT / COPPER_USDT | 120 | 10.77 | 10.43 | 7 | -3.09 | 1.362 | 0.072 | 0.959 |

## Ranking (lookback 60, robust = positive at both 60 and 120)

| Rank | Pair | Robust | Net 60 | Net 120 | Net/DD |
|---:|---|---|---:|---:|---:|
| 1 | XPT_USDT / COPPER_USDT | yes | 8.21 | 3.83 | 2.00 |
| 2 | XAU_USDT / SILVER_USDT | yes | 4.28 | 2.56 | 3.40 |
| 3 | XAU_USDT / COPPER_USDT | yes | 0.50 | 7.00 | 0.09 |
| 4 | XPT_USDT / XPD_USDT | no | 8.83 | -0.93 | 2.82 |
| 5 | SILVER_USDT / COPPER_USDT | no | -0.40 | 10.77 | -0.04 |

Caveats: one in-sample 180-day window, MEXC 4H klines, no funding/borrow, parameters not walk-forward validated.
