# Walk-forward validation report

Anchored expanding train window: 90 days train, 30 days test. For each fold, 
parameters are selected on train data only, then applied to unseen test data. 
The rolling hedge ratio and z-score are computed on all prior bars, so each test 
window starts with correct rolling state. No fees; 2 bps slippage per leg.

## Aggregated out-of-sample results

| Pair | OOS net | OOS max DD | OOS trades | Folds | Full-sample best |
|---|---:|---:|---:|---:|---|
| XAU_USDT / SILVER_USDT | 34.75 | -48.05 | 5 | 3 | 90/2.0 (89.54) |
| XPT_USDT / XPD_USDT | 43.01 | -35.83 | 5 | 3 | 30/2.4 (70.08) |
| XPT_USDT / COPPER_USDT | 15.92 | -43.86 | 5 | 3 | 30/2.4 (90.57) |
| XAU_USDT / COPPER_USDT | -20.03 | -56.72 | 4 | 3 | 120/2.4 (35.15) |
| SILVER_USDT / COPPER_USDT | -30.73 | -116.14 | 4 | 3 | 120/2.4 (148.09) |

## Per-fold detail

### XAU_USDT / SILVER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 120 | 1.8 | 58.42 | 5.465 | 38.59 | -6.30 | 1 |
| 2 | 720 | 180 | 120 | 1.8 | 97.01 | 9.075 | -29.01 | -48.05 | 2 |
| 3 | 900 | 180 | 90 | 2.0 | 64.37 | 2.436 | 25.18 | -10.99 | 2 |

### XPT_USDT / XPD_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 30 | 2.2 | 19.41 | 0.522 | 62.90 | -1.48 | 3 |
| 2 | 720 | 180 | 30 | 2.2 | 82.31 | 2.214 | -19.89 | -35.83 | 2 |
| 3 | 900 | 180 | 30 | 2.4 | 70.08 | 1.885 | 0.00 | 0.00 | 0 |

### XPT_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 90 | 1.8 | 107.86 | 5.434 | 17.99 | -43.86 | 2 |
| 2 | 720 | 180 | 30 | 2.4 | 92.64 | 4.907 | 22.41 | -20.28 | 2 |
| 3 | 900 | 180 | 30 | 2.4 | 115.05 | 5.673 | -24.48 | -33.36 | 1 |

### XAU_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 90 | 2.0 | 3.85 | 0.075 | 1.55 | -7.60 | 1 |
| 2 | 720 | 180 | 30 | 2.2 | 6.99 | 0.172 | 9.76 | -4.55 | 1 |
| 3 | 900 | 180 | 30 | 2.2 | 16.75 | 0.413 | -31.34 | -56.37 | 2 |

### SILVER_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 30 | 2.4 | 14.92 | 1.318 | 0.00 | 0.00 | 0 |
| 2 | 720 | 180 | 30 | 2.4 | 14.92 | 1.318 | -75.42 | -89.40 | 3 |
| 3 | 900 | 180 | 120 | 2.0 | 108.64 | 2.896 | 44.69 | -56.70 | 1 |

## Interpretation

Compare OOS net to the full-sample best. If OOS net is positive and drawdown is 
acceptable, the strategy may generalize. If OOS is negative or much worse than 
the in-sample best, the in-sample result was likely parameter overfitting.
