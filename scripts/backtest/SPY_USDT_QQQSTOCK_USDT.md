# SPY_USDT / QQQSTOCK_USDT backtest report

Symbols `SPY_USDT` / `QQQSTOCK_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | 0.20 | -0.26 | 15 | -1.00 |
| 30 | 2.4 | 0.36 | 0.11 | 8 | -0.87 |
| 60 | 2.0 | 1.65 | 1.31 | 11 | -0.46 |
| 60 | 2.4 | 0.90 | 0.73 | 6 | -0.46 |
| 120 | 2.0 | -0.29 | -0.53 | 8 | -1.00 |
| 120 | 2.4 | 0.33 | 0.09 | 8 | -1.00 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 640 |
| z_mean | -0.0661 |
| z_median | -0.1912 |
| z_std | 1.2501 |
| gt_2.0 | 33 |
| lt_-2.0 | 37 |
| gt_3.5 | 5 |
| autocorr_lag1 | 0.9341 |
| autocorr_lag6 | 0.6387 |
| autocorr_lag18 | 0.2856 |
| next_change_z_ge_2 | -0.00046 |
| next_change_z_le_-2 | 0.000291 |

## Walk-forward (90d train / 30d test)

OOS net 0.00, DD nan, trades 0, folds 1.
Full-sample best 90/2.4 = 0.29.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 1.8 | 0.25 | 0.00 | nan | 0 |
