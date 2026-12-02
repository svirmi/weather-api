# KOSTOCK_USDT / PEPSTOCK_USDT backtest report

Symbols `KOSTOCK_USDT` / `PEPSTOCK_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -1.32 | -1.42 | 3 | -1.55 |
| 30 | 2.4 | -1.19 | -1.26 | 2 | -1.42 |
| 60 | 2.0 | -1.69 | -1.95 | 7 | -4.07 |
| 60 | 2.4 | -0.63 | -0.78 | 4 | -3.03 |
| 120 | 2.0 | -0.63 | -0.82 | 5 | -2.40 |
| 120 | 2.4 | -1.75 | -1.83 | 2 | -2.51 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 536 |
| z_mean | -0.1661 |
| z_median | -0.1666 |
| z_std | 1.2952 |
| gt_2.0 | 29 |
| lt_-2.0 | 43 |
| gt_3.5 | 0 |
| autocorr_lag1 | 0.9449 |
| autocorr_lag6 | 0.7864 |
| autocorr_lag18 | 0.5859 |
| next_change_z_ge_2 | -0.000358 |
| next_change_z_le_-2 | 0.0008 |

## Walk-forward (90d train / 30d test)

OOS net -1.44, DD -2.48, trades 3, folds 2.
Full-sample best 120/2.0 = 0.03.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 1.8 | 0.00 | -0.44 | -1.13 | 2 |
| 2 | 90 | 2.0 | 0.50 | -1.00 | -1.88 | 1 |
