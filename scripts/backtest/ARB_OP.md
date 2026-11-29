# ARB / OP backtest report

Symbols `ARB_USDT` / `OP_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -478.56 | -488.86 | 14 | -569.32 |
| 30 | 2.4 | -324.71 | -331.31 | 9 | -494.42 |
| 60 | 2.0 | 119.93 | 110.87 | 13 | -303.04 |
| 60 | 2.4 | -2.21 | -7.04 | 7 | -281.39 |
| 120 | 2.0 | -118.10 | -125.98 | 9 | -674.15 |
| 120 | 2.4 | -362.98 | -367.85 | 6 | -687.89 |

## Z diagnostics (lookback 60, entry 2.0)

| Metric | Value |
|---|---:|
| finite_z_bars | 842 |
| z_mean | 0.0989 |
| z_median | -0.1265 |
| z_std | 1.2353 |
| gt_2.0 | 77 |
| lt_-2.0 | 14 |
| gt_3.5 | 4 |
| autocorr_lag1 | 0.9691 |
| autocorr_lag6 | 0.8006 |
| autocorr_lag18 | 0.5205 |
| next_change_z_ge_2 | 0.000936 |
| next_change_z_le_-2 | 0.008082 |

## Walk-forward (90d train / 30d test)

OOS net -441.97, DD -690.11, trades 4, folds 3.
Full-sample best 60/1.8 = 181.45.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 120 | 2.4 | 65.76 | -560.35 | -690.11 | 2 |
| 2 | 90 | 2.4 | 94.98 | 104.05 | -43.33 | 1 |
| 3 | 90 | 2.4 | 199.03 | 14.33 | -128.14 | 1 |
