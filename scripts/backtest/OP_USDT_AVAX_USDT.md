# OP_USDT / AVAX_USDT backtest report

Symbols `OP_USDT` / `AVAX_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -360.99 | -374.76 | 17 | -555.97 |
| 30 | 2.4 | -230.52 | -236.67 | 8 | -359.19 |
| 60 | 2.0 | 240.60 | 231.95 | 11 | -198.53 |
| 60 | 2.4 | 57.74 | 55.22 | 4 | -216.19 |
| 120 | 2.0 | 360.30 | 356.11 | 6 | -136.47 |
| 120 | 2.4 | 194.51 | 191.58 | 4 | -136.47 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 842 |
| z_mean | -0.0154 |
| z_median | 0.0643 |
| z_std | 1.0876 |
| gt_2.0 | 27 |
| lt_-2.0 | 30 |
| gt_3.5 | 0 |
| autocorr_lag1 | 0.9397 |
| autocorr_lag6 | 0.6634 |
| autocorr_lag18 | 0.2324 |
| next_change_z_ge_2 | -0.007191 |
| next_change_z_le_-2 | 0.005329 |

## Walk-forward (90d train / 30d test)

OOS net 431.76, DD -38.19, trades 3, folds 3.
Full-sample best 90/2.4 = 491.27.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 90 | 2.4 | 59.52 | 171.02 | -0.50 | 1 |
| 2 | 90 | 2.4 | 230.54 | 185.06 | -17.03 | 1 |
| 3 | 90 | 2.4 | 415.60 | 75.67 | -38.19 | 1 |
