# ADA_USDT / SOL_USDT backtest report

Symbols `ADA_USDT` / `SOL_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -14.76 | -15.18 | 10 | -24.67 |
| 30 | 2.4 | -6.37 | -6.57 | 5 | -11.72 |
| 60 | 2.0 | -4.64 | -4.95 | 7 | -11.54 |
| 60 | 2.4 | -3.69 | -3.96 | 6 | -11.54 |
| 120 | 2.0 | 7.54 | 7.25 | 7 | -12.42 |
| 120 | 2.4 | 7.54 | 7.25 | 7 | -12.42 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 445 |
| z_mean | 0.0042 |
| z_median | -0.0035 |
| z_std | 1.2962 |
| gt_2.0 | 31 |
| lt_-2.0 | 20 |
| gt_3.5 | 7 |
| autocorr_lag1 | 0.947 |
| autocorr_lag6 | 0.6708 |
| autocorr_lag18 | 0.3603 |
| next_change_z_ge_2 | -0.003554 |
| next_change_z_le_-2 | 0.003035 |

## Walk-forward (90d train / 30d test)

OOS net 6.47, DD -5.90, trades 3, folds 3.
Full-sample best 90/1.8 = 20.10.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 90 | 1.8 | 13.63 | 4.20 | -5.90 | 0 |
| 2 | 90 | 1.8 | 17.83 | 2.64 | -2.41 | 2 |
| 3 | 90 | 1.8 | 20.46 | -0.36 | -3.40 | 1 |
