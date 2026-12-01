# Walk-forward validation report

Anchored expanding train window: 90 days train, 30 days test. For each fold, 
parameters are selected on train data only, then applied to unseen test data. 
The rolling hedge ratio and z-score are computed on all prior bars, so each test 
window starts with correct rolling state. No fees; 2 bps slippage per leg.

## Aggregated out-of-sample results

| Pair | OOS net | OOS max DD | OOS trades | Folds | Full-sample best |
|---|---:|---:|---:|---:|---|
| XAU_USDT / SILVER_USDT | 0.32 | -3.35 | 8 | 3 | 360/2.2 (3.67) |
| XPT_USDT / XPD_USDT | 0.75 | -4.03 | 18 | 3 | 480/1.8 (9.37) |
| XPT_USDT / COPPER_USDT | 0.75 | -3.16 | 7 | 3 | 360/2.0 (9.16) |
| XAU_USDT / COPPER_USDT | -2.68 | -6.08 | 9 | 3 | 480/2.4 (7.18) |
| SILVER_USDT / COPPER_USDT | 0.43 | -4.86 | 7 | 3 | 480/2.4 (5.30) |

## Per-fold detail

### XAU_USDT / SILVER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2160 | 720 | 480 | 1.8 | 3.05 | 4.485 | 1.87 | -0.31 | 1 |
| 2 | 2880 | 720 | 480 | 1.8 | 4.92 | 7.235 | -2.34 | -2.99 | 4 |
| 3 | 3600 | 720 | 360 | 1.8 | 2.24 | 1.037 | 0.79 | -0.99 | 3 |

### XPT_USDT / XPD_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2160 | 720 | 120 | 2.2 | 3.43 | 1.429 | 1.90 | -0.60 | 6 |
| 2 | 2880 | 720 | 120 | 2.2 | 5.33 | 2.221 | -1.14 | -1.85 | 5 |
| 3 | 3600 | 720 | 120 | 2.2 | 4.19 | 1.746 | -0.01 | -2.82 | 7 |

### XPT_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2160 | 720 | 240 | 2.2 | 6.72 | 3.953 | -0.20 | -2.80 | 3 |
| 2 | 2880 | 720 | 120 | 2.2 | 11.31 | 4.506 | -0.37 | -1.40 | 3 |
| 3 | 3600 | 720 | 360 | 2.0 | 7.85 | 4.618 | 1.31 | -2.48 | 1 |

### XAU_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2160 | 720 | 480 | 2.4 | 2.72 | 2.159 | 2.02 | -1.03 | 1 |
| 2 | 2880 | 720 | 480 | 2.4 | 4.74 | 2.663 | -0.50 | -1.99 | 1 |
| 3 | 3600 | 720 | 120 | 2.0 | 3.56 | 2.000 | -4.20 | -4.69 | 7 |

### SILVER_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2160 | 720 | 240 | 2.2 | 2.57 | 1.647 | -0.90 | -2.83 | 3 |
| 2 | 2880 | 720 | 480 | 2.4 | 3.05 | 1.386 | 0.22 | -3.16 | 3 |
| 3 | 3600 | 720 | 480 | 2.0 | 4.45 | 1.378 | 1.11 | -3.88 | 1 |

## Interpretation

Compare OOS net to the full-sample best. If OOS net is positive and drawdown is 
acceptable, the strategy may generalize. If OOS is negative or much worse than 
the in-sample best, the in-sample result was likely parameter overfitting.

1H bars (MEXC `Min60`), 180 days, anchored 90d train / 30d test, 24 bars/day.
Lookbacks 120/240/360/480 bars = 5/10/15/20 days, matching the 4H model's 30/60/90/120-bar horizons.
No fees; 2 bps slippage per leg. MEXC closes, not executable prices.
