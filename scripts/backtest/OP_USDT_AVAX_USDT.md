# OP_USDT / AVAX_USDT backtest report

Symbols `OP_USDT` / `AVAX_USDT`, MEXC contract 4H, 180 days.

Strategy: rolling OLS hedge-ratio residual of log(A) on log(B), entry |z|>2.0 with crossing-back, exit z=0, stop ±3.5. No fees, 2bps slippage.

## In-sample grid

| LB | Entry | Net(0cost) | Net(2bps) | Trades | MaxDD |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | -4.98 | -5.53 | 13 | -23.77 |
| 30 | 2.4 | -4.08 | -4.25 | 4 | -11.05 |
| 60 | 2.0 | 6.85 | 6.48 | 9 | -11.51 |
| 60 | 2.4 | -0.03 | -0.17 | 4 | -11.26 |
| 120 | 2.0 | 16.50 | 16.31 | 5 | -2.52 |
| 120 | 2.4 | 8.21 | 8.09 | 3 | -2.34 |

## Z diagnostics (lookback 120, entry 2.4)

| Metric | Value |
|---|---:|
| finite_z_bars | 689 |
| z_mean | 0.1016 |
| z_median | 0.2049 |
| z_std | 1.1643 |
| gt_2.0 | 35 |
| lt_-2.0 | 24 |
| gt_3.5 | 0 |
| autocorr_lag1 | 0.9376 |
| autocorr_lag6 | 0.7007 |
| autocorr_lag18 | 0.1941 |
| next_change_z_ge_2 | -0.003941 |
| next_change_z_le_-2 | 0.007693 |

## Cointegration pre-gate v1 (screening only)
ADF(full) -6.40, half-life 8.3 bars, resid 386.0 bps vs round-trip 7.84 bps (ratio 49.2). Verdict: PASS.

## Walk-forward (90d train / 30d test)

OOS net 8.29, DD -5.23, trades 3, folds 3.
Full-sample best 90/2.4 = 16.81.

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 120 | 2.0 | 9.51 | 3.95 | -2.52 | 1 |
| 2 | 90 | 2.0 | 24.78 | 2.71 | -2.08 | 1 |
| 3 | 90 | 2.0 | 27.49 | 1.64 | -5.23 | 1 |
