# Pair backtest report

Symbols: `XAU_USDT` / `SILVER_USDT` (MEXC contract 4H klines), window: 180 days.

Spread model: rolling OLS residual of `log(A)` on `log(B)`; z-score of that residual. Positions are lagged one bar. Entries require the z-score to cross back toward zero from beyond the threshold. PnL includes per-leg fees and slippage, but **not** perpetual funding.

## Results

| Lookback | Bars | Trades | Gross PnL | Costs | Net PnL | Max DD | Mean beta |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 1080 | 16 | -4.19 | 0.97 | -5.16 | -5.62 | 0.503 |
| 60 | 1080 | 14 | 4.28 | 0.87 | 3.41 | -1.31 | 0.505 |
| 120 | 1080 | 6 | 2.56 | 0.37 | 2.20 | -2.42 | 0.507 |

## Z-score diagnostics

| Metric | 30 | 60 | 120 |
|---|---:|---:|---:|
| finite z bars | 952 | 962 | 842 |
| mean z | 0.045 | 0.0073 | -0.0652 |
| median z | 0.053 | 0.0397 | -0.2513 |
| std z | 1.2416 | 1.1621 | 1.1413 |
| z > 2 bars | 47 | 32 | 35 |
| z < -2 bars | 47 | 55 | 22 |
| z > 3.5 bars | 1 | 3 | 4 |
| autocorr lag 1 | 0.8559 | 0.904 | 0.9386 |
| autocorr lag 6 (1d) | 0.3353 | 0.5453 | 0.6361 |
| autocorr lag 18 (3d) | -0.3045 | -0.0417 | 0.2935 |
| next change (z>=2) | -0.001021 | -0.001491 | -0.000536 |
| next change (z<=-2) | 0.000287 | 0.000524 | 0.001825 |

## Caveats

- Results are from one in-sample window; parameters were inspected on the same data.
- Funding, borrow costs and live execution slippage are not modeled.
- MEXC 4H klines are not the 1 Hz L1 feed collected by this project.
- A non-zero mean z indicates trend/drift; the rolling hedge ratio reduces but does not eliminate it.
