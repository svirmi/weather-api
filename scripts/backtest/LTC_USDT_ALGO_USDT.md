# LTC_USDT / ALGO_USDT backtest report

Symbols `LTC_USDT` / `ALGO_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | 5.95 | 5.68 | 8 | -8.15 |
| 30 | 2.4 | 1.48 | 1.33 | 4 | -4.73 |
| 60 | 2.0 | 11.59 | 11.24 | 10 | -7.36 |
| 60 | 2.4 | 7.34 | 7.13 | 6 | -7.99 |
| 120 | 2.0 | -2.70 | -2.96 | 7 | -17.75 |
| 120 | 2.4 | 6.49 | 6.30 | 5 | -3.58 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 577 |
| z_mean | -0.0334 |
| z_median | -0.0084 |
| z_std | 1.225 |
| gt_2.0 | 17 |
| lt_-2.0 | 33 |
| gt_3.5 | 3 |
| autocorr_lag1 | 0.9227 |
| autocorr_lag6 | 0.6214 |
| autocorr_lag18 | 0.1737 |
| next_change_z_ge_2 | -0.002986 |
| next_change_z_le_-2 | 0.004136 |

## Walk-forward (90d train / 30d test)

OOS net 1.67, DD -7.56, trades 6, folds 3.
Full-sample best 90/2.0 = 7.35.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 2.4 | 1.42 | 5.65 | -3.58 | 2 |
| 2 | 60 | 1.8 | 7.16 | -1.48 | -7.39 | 2 |
| 3 | 30 | 1.8 | 10.24 | -2.50 | -3.23 | 2 |
