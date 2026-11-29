# SILVER_USDT / XPT_USDT backtest report

Symbols `SILVER_USDT` / `XPT_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | 135.19 | 121.04 | 18 | -75.88 |
| 30 | 2.4 | 54.40 | 48.82 | 7 | -38.95 |
| 60 | 2.0 | -30.22 | -44.18 | 16 | -142.46 |
| 60 | 2.4 | 21.95 | 11.82 | 11 | -94.09 |
| 120 | 2.0 | 89.10 | 81.87 | 8 | -50.86 |
| 120 | 2.4 | 87.27 | 83.37 | 4 | -23.46 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 842 |
| z_mean | -0.0239 |
| z_median | -0.0304 |
| z_std | 1.2044 |
| gt_2.0 | 38 |
| lt_-2.0 | 38 |
| gt_3.5 | 1 |
| autocorr_lag1 | 0.9524 |
| autocorr_lag6 | 0.7808 |
| autocorr_lag18 | 0.5311 |
| next_change_z_ge_2 | -0.00248 |
| next_change_z_le_-2 | 0.00202 |

## Walk-forward (90d train / 30d test)

OOS net 57.28, DD -18.14, trades 3, folds 3.
Full-sample best 90/2.2 = 101.66.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 90 | 2.2 | 44.38 | 20.27 | -16.06 | 1 |
| 2 | 90 | 2.2 | 64.65 | 37.01 | -18.14 | 2 |
| 3 | 90 | 2.2 | 101.66 | 0.00 | 0.00 | 0 |
