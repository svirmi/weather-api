# SPY_USDT / XAU_USDT backtest report

Symbols `SPY_USDT` / `XAU_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | 2.55 | 2.36 | 7 | -2.50 |
| 30 | 2.4 | 2.69 | 2.52 | 6 | -2.50 |
| 60 | 2.0 | 1.15 | 0.93 | 8 | -2.85 |
| 60 | 2.4 | 1.85 | 1.68 | 6 | -2.58 |
| 120 | 2.0 | 4.48 | 4.45 | 1 | -2.87 |
| 120 | 2.4 | 4.48 | 4.45 | 1 | -2.87 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 31 |
| z_mean | -2.052 |
| z_median | -2.3265 |
| z_std | 1.6766 |
| gt_2.0 | 0 |
| lt_-2.0 | 18 |
| gt_3.5 | 0 |
| autocorr_lag1 | 0.7883 |
| autocorr_lag6 | -0.3067 |
| autocorr_lag18 | -0.7444 |
| next_change_z_ge_2 | 0.0 |
| next_change_z_le_-2 | -1.7e-05 |

## Walk-forward (90d train / 30d test)

OOS net 0.00, DD nan, trades 0, folds 1.
Full-sample best 60/2.4 = 0.73.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 1.8 | 0.53 | 0.00 | nan | 0 |
