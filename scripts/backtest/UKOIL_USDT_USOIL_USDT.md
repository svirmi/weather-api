# UKOIL_USDT / USOIL_USDT backtest report

Symbols `UKOIL_USDT` / `USOIL_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -1.23 | -1.82 | 16 | -3.97 |
| 30 | 2.4 | 0.99 | 0.71 | 8 | -1.15 |
| 60 | 2.0 | -1.01 | -1.43 | 11 | -1.87 |
| 60 | 2.4 | 0.53 | 0.26 | 7 | -1.21 |
| 120 | 2.0 | -1.54 | -1.88 | 9 | -3.89 |
| 120 | 2.4 | -2.38 | -2.61 | 6 | -3.88 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 843 |
| z_mean | -0.0173 |
| z_median | -0.0987 |
| z_std | 1.2906 |
| gt_2.0 | 54 |
| lt_-2.0 | 48 |
| gt_3.5 | 3 |
| autocorr_lag1 | 0.9573 |
| autocorr_lag6 | 0.8107 |
| autocorr_lag18 | 0.554 |
| next_change_z_ge_2 | -0.000182 |
| next_change_z_le_-2 | 0.000579 |

## Walk-forward (90d train / 30d test)

OOS net 0.73, DD -1.04, trades 4, folds 3.
Full-sample best 90/2.0 = 2.07.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 2.4 | 1.11 | -0.39 | -0.92 | 1 |
| 2 | 90 | 2.0 | 0.95 | 0.72 | -0.61 | 0 |
| 3 | 90 | 2.0 | 1.66 | 0.41 | -0.39 | 3 |
