# AVAX_USDT / NEAR_USDT backtest report

Symbols `AVAX_USDT` / `NEAR_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | 100.24 | 92.93 | 13 | -248.66 |
| 30 | 2.4 | -11.92 | -15.73 | 7 | -248.66 |
| 60 | 2.0 | 189.57 | 183.25 | 11 | -255.42 |
| 60 | 2.4 | 118.66 | 113.45 | 9 | -255.42 |
| 120 | 2.0 | 62.17 | 55.78 | 11 | -183.06 |
| 120 | 2.4 | 67.73 | 62.41 | 9 | -136.63 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 842 |
| z_mean | -0.1242 |
| z_median | -0.2294 |
| z_std | 1.2101 |
| gt_2.0 | 49 |
| lt_-2.0 | 30 |
| gt_3.5 | 6 |
| autocorr_lag1 | 0.9364 |
| autocorr_lag6 | 0.6748 |
| autocorr_lag18 | 0.279 |
| next_change_z_ge_2 | -0.001563 |
| next_change_z_le_-2 | 0.006839 |

## Walk-forward (90d train / 30d test)

OOS net -172.82, DD -278.10, trades 6, folds 3.
Full-sample best 60/2.0 = 183.25.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 2.2 | 217.19 | -81.45 | -256.97 | 4 |
| 2 | 120 | 1.8 | 147.15 | -8.57 | -113.74 | 1 |
| 3 | 120 | 2.4 | 145.21 | -82.80 | -137.18 | 1 |
