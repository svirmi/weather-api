# AAVE_USDT / COMP_USDT backtest report

Symbols `AAVE_USDT` / `COMP_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -412.88 | -422.74 | 13 | -495.90 |
| 30 | 2.4 | -454.14 | -458.29 | 5 | -497.43 |
| 60 | 2.0 | -209.03 | -220.98 | 17 | -387.54 |
| 60 | 2.4 | -157.21 | -163.21 | 8 | -385.77 |
| 120 | 2.0 | 12.85 | 5.52 | 10 | -173.14 |
| 120 | 2.4 | -81.49 | -87.41 | 8 | -185.30 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 842 |
| z_mean | -0.1475 |
| z_median | -0.4249 |
| z_std | 1.2776 |
| gt_2.0 | 46 |
| lt_-2.0 | 30 |
| gt_3.5 | 13 |
| autocorr_lag1 | 0.9565 |
| autocorr_lag6 | 0.797 |
| autocorr_lag18 | 0.4882 |
| next_change_z_ge_2 | -0.00202 |
| next_change_z_le_-2 | 0.004085 |

## Walk-forward (90d train / 30d test)

OOS net -35.95, DD -173.14, trades 2, folds 3.
Full-sample best 120/2.2 = 6.30.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 120 | 2.2 | 42.25 | 0.00 | 0.00 | 0 |
| 2 | 120 | 2.2 | 42.25 | -67.31 | -173.14 | 2 |
| 3 | 120 | 2.2 | -25.06 | 31.36 | -0.34 | 0 |
