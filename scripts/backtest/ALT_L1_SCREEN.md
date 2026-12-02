# Batch pair screen (untested assets, cached 4H data)

Same strategy: rolling OLS hedge-ratio residual, entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5, no fees, 2 bps slippage. In-sample grid: lookback 30/60/120 × entry 2.0/2.4.
Walk-forward: 90d train / 30d test, grid lookback 30/60/90/120 × entry 1.8/2.0/2.2/2.4.
The already selected pairs XPT/XPD and XAU/SILVER were not re-tested.

| Pair | Bars | Best in-sample (net @ params) | Gate | OOS net | OOS DD | OOS trades | Full-sample best | Params chosen by folds |
|---|---:|---|:---|---:|---:|---|---|
| OP_USDT/ARB_USDT | 1080 | 6.52 @ 60/2.0 | PASS | 10.44 | -2.24 | 6 | 30/2.2 (10.16) | 30/1.8, 30/2.2 |
| OP_USDT/NEAR_USDT | 1080 | 28.72 @ 60/2.0 | PASS | 24.49 | -13.98 | 3 | 90/2.0 (30.74) | 60/2.0, 60/2.4, 90/2.0 |
| OP_USDT/APT_USDT | 1080 | 21.47 @ 60/2.0 | PASS | 12.32 | -0.94 | 4 | 60/2.2 (16.24) | 60/2.2 |
| OP_USDT/SOL_USDT | 1080 | 6.22 @ 30/2.0 | PASS | 2.13 | -3.21 | 3 | 90/2.2 (6.37) | 90/2.0 |
| ARB_USDT/AVAX_USDT | 1080 | 14.09 @ 60/2.0 | PASS | 9.18 | -29.59 | 3 | 60/2.0 (14.09) | 60/1.8, 60/2.0 |
| ARB_USDT/NEAR_USDT | 1080 | 16.84 @ 30/2.0 | PASS | -2.89 | -12.50 | 3 | 30/1.8 (22.48) | 120/1.8, 30/1.8 |
| ARB_USDT/APT_USDT | 1080 | -0.35 @ 60/2.0 | FAIL | 5.30 | -6.06 | 6 | 90/2.0 (5.23) | 30/2.0, 90/2.0 |
| ARB_USDT/SOL_USDT | 1080 | 59.09 @ 60/2.0 | PASS | 23.82 | -14.44 | 2 | 60/2.0 (59.09) | 30/2.2, 60/2.0 |
| AVAX_USDT/NEAR_USDT | 1080 | 13.63 @ 60/2.0 | PASS | 5.37 | -5.53 | 3 | 60/1.8 (17.39) | 60/2.0 |
| AVAX_USDT/APT_USDT | 1080 | 5.06 @ 60/2.4 | FAIL | -6.65 | -14.50 | 4 | 90/1.8 (11.55) | 60/2.0, 60/2.4 |
| AVAX_USDT/SOL_USDT | 1080 | 11.52 @ 60/2.0 | PASS | -1.62 | -5.41 | 2 | 90/2.2 (9.02) | 90/2.0, 90/2.2 |
| NEAR_USDT/APT_USDT | 1080 | 11.41 @ 60/2.0 | PASS | 8.93 | -3.50 | 1 | 90/2.4 (10.91) | 90/2.4 |
| NEAR_USDT/SOL_USDT | 1080 | 9.99 @ 60/2.4 | PASS | -10.52 | -30.38 | 5 | 60/2.4 (9.99) | 120/2.2, 30/1.8 |
| APT_USDT/SOL_USDT | 1080 | -2.16 @ 120/2.0 | PASS | -14.08 | -19.13 | 2 | 120/1.8 (-0.08) | 120/1.8, 90/2.4 |

## Verdict

- **OP_USDT/NEAR_USDT**: candidate — OOS 24.49, DD -13.98
- **ARB_USDT/SOL_USDT**: candidate — OOS 23.82, DD -14.44
- **OP_USDT/APT_USDT**: candidate — OOS 12.32, DD -0.94
- **OP_USDT/ARB_USDT**: candidate — OOS 10.44, DD -2.24
- **ARB_USDT/AVAX_USDT**: candidate — OOS 9.18, DD -29.59
- **NEAR_USDT/APT_USDT**: candidate — OOS 8.93, DD -3.50
- **AVAX_USDT/NEAR_USDT**: candidate — OOS 5.37, DD -5.53
- **ARB_USDT/APT_USDT**: candidate — OOS 5.30, DD -6.06
- **OP_USDT/SOL_USDT**: candidate — OOS 2.13, DD -3.21
- **AVAX_USDT/SOL_USDT**: reject — OOS -1.62, DD -5.41
- **ARB_USDT/NEAR_USDT**: reject — OOS -2.89, DD -12.50
- **AVAX_USDT/APT_USDT**: reject — OOS -6.65, DD -14.50
- **NEAR_USDT/SOL_USDT**: reject — OOS -10.52, DD -30.38
- **APT_USDT/SOL_USDT**: reject — OOS -14.08, DD -19.13
