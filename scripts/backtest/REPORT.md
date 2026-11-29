# Pair backtest report

Symbols: `XAU_USDT` / `SILVER_USDT` (MEXC contract 4H klines), window: 180 days.

Spread model: rolling OLS residual of `log(A)` on `log(B)`; z-score of that residual. Positions are lagged one bar. Entries require the z-score to cross back toward zero from beyond the threshold. PnL includes per-leg fees and slippage, but **not** perpetual funding.

## Results

| Lookback | Bars | Trades | Gross PnL | Costs | Net PnL | Max DD | Mean beta |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 1080 | 17 | -155.18 | 20.66 | -175.83 | -184.96 | 0.511 |
| 60 | 1080 | 14 | 85.59 | 17.34 | 68.25 | -26.26 | 0.533 |
| 120 | 1080 | 6 | 51.25 | 7.31 | 43.95 | -48.48 | 0.562 |

## Z-score diagnostics

| Metric | 30 | 60 | 120 |
|---|---:|---:|---:|
| finite z bars | 1022 | 962 | 842 |
| mean z | 0.0227 | 0.0301 | -0.0669 |
| median z | 0.0441 | 0.0698 | -0.2513 |
| std z | 1.2399 | 1.1622 | 1.1445 |
| z > 2 bars | 47 | 32 | 35 |
| z < -2 bars | 52 | 54 | 24 |
| z > 3.5 bars | 1 | 3 | 4 |
| autocorr lag 1 | 0.8694 | 0.9033 | 0.9391 |
| autocorr lag 6 (1d) | 0.3795 | 0.5472 | 0.6364 |
| autocorr lag 18 (3d) | -0.2749 | -0.0294 | 0.2809 |
| next change (z>=2) | -0.001021 | -0.001491 | -0.000536 |
| next change (z<=-2) | 0.00027 | 0.000488 | 0.001664 |

## Caveats

- Results are from one in-sample window; parameters were inspected on the same data.
- Funding, borrow costs and live execution slippage are not modeled.
- MEXC 4H klines are not the 1 Hz L1 feed collected by this project.
- A non-zero mean z indicates trend/drift; the rolling hedge ratio reduces but does not eliminate it.
