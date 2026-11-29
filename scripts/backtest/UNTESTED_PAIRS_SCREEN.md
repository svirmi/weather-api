# Batch pair screen (untested assets, cached 4H data)

Same strategy: rolling OLS hedge-ratio residual, entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5, no fees, 2 bps slippage. In-sample grid: lookback 30/60/120 × entry 2.0/2.4.
Walk-forward: 90d train / 30d test, grid lookback 30/60/90/120 × entry 1.8/2.0/2.2/2.4.
The already selected pairs XPT/XPD and XAU/SILVER were not re-tested.

| Pair | Bars | Best in-sample (net @ params) | OOS net | OOS DD | OOS trades | Full-sample best | Params chosen by folds |
|---|---:|---|---:|---:|---:|---|---|
| XAU_USDT/XPT_USDT | 1080 | 65.37 @ 120/2.4 | 23.11 | -40.45 | 6 | 90/2.2 (67.09) | 90/1.8, 90/2.2 |
| XAU_USDT/XPD_USDT | 1080 | -30.09 @ 60/2.4 | -3.01 | -32.83 | 5 | 90/2.0 (-24.60) | 60/2.4, 90/2.0 |
| SILVER_USDT/XPT_USDT | 1080 | 121.04 @ 30/2.0 | 57.28 | -18.14 | 3 | 90/2.2 (101.66) | 90/2.2 |
| SILVER_USDT/XPD_USDT | 1080 | 106.63 @ 60/2.4 | -5.77 | -56.32 | 5 | 60/2.4 (106.63) | 60/2.2, 90/2.2 |
| ARB_USDT/AVAX_USDT | 1080 | -63.61 @ 60/2.0 | -643.41 | -758.11 | 8 | 60/2.0 (-63.61) | 120/2.2, 60/2.0 |
| ARB_USDT/NEAR_USDT | 1080 | 564.27 @ 120/2.0 | 392.75 | -256.22 | 11 | 120/1.8 (607.22) | 120/1.8 |
| OP_USDT/AVAX_USDT | 1080 | 356.11 @ 120/2.0 | 431.76 | -38.19 | 3 | 90/2.4 (491.27) | 90/2.4 |
| OP_USDT/NEAR_USDT | 1080 | 565.97 @ 60/2.0 | 223.54 | -119.33 | 5 | 90/1.8 (752.14) | 30/2.4, 60/2.4, 90/1.8 |
| APT_USDT/NEAR_USDT | 1080 | 336.85 @ 60/2.0 | 211.27 | -128.47 | 4 | 60/2.2 (452.03) | 120/2.0, 120/2.2 |
| AAVE_USDT/NEAR_USDT | 1080 | 266.31 @ 60/2.0 | 164.61 | -153.60 | 10 | 60/1.8 (359.41) | 60/1.8, 60/2.0 |

## Verdict

- **OP_USDT/AVAX_USDT**: candidate — OOS 431.76, DD -38.19
- **ARB_USDT/NEAR_USDT**: candidate — OOS 392.75, DD -256.22
- **OP_USDT/NEAR_USDT**: candidate — OOS 223.54, DD -119.33
- **APT_USDT/NEAR_USDT**: candidate — OOS 211.27, DD -128.47
- **AAVE_USDT/NEAR_USDT**: candidate — OOS 164.61, DD -153.60
- **SILVER_USDT/XPT_USDT**: candidate — OOS 57.28, DD -18.14
- **XAU_USDT/XPT_USDT**: candidate — OOS 23.11, DD -40.45
- **XAU_USDT/XPD_USDT**: reject — OOS -3.01, DD -32.83
- **SILVER_USDT/XPD_USDT**: reject — OOS -5.77, DD -56.32
- **ARB_USDT/AVAX_USDT**: reject — OOS -643.41, DD -758.11
