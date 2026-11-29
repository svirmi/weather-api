# AVAX_USDT / APT_USDT backtest report

Symbols `AVAX_USDT` / `APT_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -71.92 | -82.17 | 16 | -260.47 |
| 30 | 2.4 | -91.81 | -96.37 | 7 | -237.69 |
| 60 | 2.0 | -28.32 | -36.24 | 13 | -287.94 |
| 60 | 2.4 | 61.53 | 56.52 | 8 | -105.57 |
| 120 | 2.0 | -10.40 | -17.66 | 12 | -197.72 |
| 120 | 2.4 | -13.84 | -18.28 | 7 | -214.20 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 842 |
| z_mean | -0.0238 |
| z_median | -0.1924 |
| z_std | 1.2298 |
| gt_2.0 | 43 |
| lt_-2.0 | 23 |
| gt_3.5 | 9 |
| autocorr_lag1 | 0.9489 |
| autocorr_lag6 | 0.7262 |
| autocorr_lag18 | 0.3296 |
| next_change_z_ge_2 | -0.003165 |
| next_change_z_le_-2 | 0.008416 |

## Walk-forward (90d train / 30d test)

OOS net -151.57, DD -290.01, trades 6, folds 3.
Full-sample best 90/1.8 = 199.92.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 1.8 | 90.34 | -101.56 | -290.01 | 5 |
| 2 | 90 | 1.8 | 129.41 | -50.01 | -111.41 | 1 |
| 3 | 60 | 2.4 | 56.52 | 0.00 | 0.00 | 0 |
