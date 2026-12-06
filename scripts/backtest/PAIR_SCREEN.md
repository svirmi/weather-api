# Pair screening report

Same strategy for every pair: rolling OLS hedge-ratio residual of log(A) on log(B), lookback 60 bars (robustness check 120), entry |z|>2.0 with crossing-back confirmation, exit at z=0, stop ±3.5, no fees (slippage 2bps shown separately).

| Pair | LB | Net (0 cost) | Net (2bps slip) | Trades | Max DD | Beta | mean z | z AC1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| XAU_USDT / SILVER_USDT | 60 | 5.10 | 4.63 | 15 | -1.26 | 0.502 | -0.012 | 0.903 |
| XAU_USDT / SILVER_USDT | 120 | 3.76 | 3.55 | 7 | -2.38 | 0.511 | -0.088 | 0.938 |
| XPT_USDT / XPD_USDT | 60 | 7.35 | 6.86 | 14 | -3.80 | 0.802 | 0.027 | 0.884 |
| XPT_USDT / XPD_USDT | 120 | -1.53 | -1.73 | 5 | -4.96 | 0.701 | 0.192 | 0.931 |
| XPT_USDT / COPPER_USDT | 60 | 8.21 | 7.94 | 7 | -4.11 | 1.105 | -0.008 | 0.868 |
| XPT_USDT / COPPER_USDT | 120 | 2.62 | 2.26 | 8 | -4.40 | 0.961 | -0.041 | 0.943 |
| XAU_USDT / COPPER_USDT | 60 | 0.51 | 0.16 | 10 | -5.36 | 0.746 | 0.057 | 0.922 |
| XAU_USDT / COPPER_USDT | 120 | 5.10 | 4.98 | 3 | -3.28 | 0.668 | 0.063 | 0.969 |
| SILVER_USDT / COPPER_USDT | 60 | -0.40 | -0.68 | 6 | -9.07 | 1.398 | 0.020 | 0.919 |
| SILVER_USDT / COPPER_USDT | 120 | 10.65 | 10.28 | 7 | -3.09 | 1.344 | 0.144 | 0.960 |

## Ranking (lookback 60, robust = positive at both 60 and 120)

| Rank | Pair | Robust | Net 60 | Net 120 | Net/DD |
|---:|---|---|---:|---:|---:|
| 1 | XPT_USDT / COPPER_USDT | yes | 8.21 | 2.62 | 2.00 |
| 2 | XAU_USDT / SILVER_USDT | yes | 5.10 | 3.76 | 4.05 |
| 3 | XAU_USDT / COPPER_USDT | yes | 0.51 | 5.10 | 0.10 |
| 4 | XPT_USDT / XPD_USDT | no | 7.35 | -1.53 | 1.93 |
| 5 | SILVER_USDT / COPPER_USDT | no | -0.40 | 10.65 | -0.04 |

Caveats: one in-sample 180-day window, MEXC 4H klines, no funding/borrow, parameters not walk-forward validated.
