# Walk-forward validation report

Anchored expanding train window: 90 days train, 30 days test. For each fold, 
parameters are selected on train data only, then applied to unseen test data. 
The rolling hedge ratio and z-score are computed on all prior bars, so each test 
window starts with correct rolling state. No fees; 2 bps slippage per leg.

## Aggregated out-of-sample results

| Pair | OOS net | OOS max DD | OOS trades | Folds | Full-sample best |
|---|---:|---:|---:|---:|---|
| XAU_USDT / SILVER_USDT | 2.15 | -2.40 | 8 | 3 | 90/2.0 (5.22) |
| XPT_USDT / XPD_USDT | 0.15 | -2.56 | 5 | 3 | 30/2.4 (4.87) |
| XPT_USDT / COPPER_USDT | 3.21 | -6.20 | 5 | 3 | 90/1.8 (10.11) |
| XAU_USDT / COPPER_USDT | -0.50 | -3.28 | 3 | 3 | 120/2.2 (5.36) |
| SILVER_USDT / COPPER_USDT | 5.34 | -4.29 | 7 | 3 | 120/2.4 (10.17) |

## Per-fold detail

### XAU_USDT / SILVER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 120 | 1.8 | 2.74 | 2.740 | 1.61 | -0.07 | 1 |
| 2 | 720 | 180 | 120 | 1.8 | 4.35 | 4.350 | -1.40 | -2.40 | 3 |
| 3 | 900 | 180 | 90 | 2.0 | 3.28 | 2.485 | 1.94 | -0.55 | 4 |

### XPT_USDT / XPD_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 30 | 2.2 | 3.92 | 3.806 | 1.55 | -0.04 | 2 |
| 2 | 720 | 180 | 30 | 2.2 | 5.47 | 5.311 | -1.39 | -2.56 | 3 |
| 3 | 900 | 180 | 30 | 2.4 | 4.87 | 4.387 | 0.00 | 0.00 | 0 |

### XPT_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 60 | 1.8 | 7.18 | 7.180 | 1.01 | -0.78 | 3 |
| 2 | 720 | 180 | 60 | 1.8 | 8.19 | 8.190 | 0.09 | -6.20 | 1 |
| 3 | 900 | 180 | 90 | 1.8 | 8.00 | 5.229 | 2.11 | -1.74 | 1 |

### XAU_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 30 | 2.2 | 3.64 | 3.640 | 0.49 | -0.23 | 1 |
| 2 | 720 | 180 | 30 | 2.2 | 4.13 | 4.130 | -2.64 | -2.64 | 1 |
| 3 | 900 | 180 | 120 | 2.2 | 3.71 | 1.874 | 1.66 | -3.28 | 1 |

### SILVER_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 120 | 2.4 | 3.50 | 1.724 | 1.33 | -1.66 | 2 |
| 2 | 720 | 180 | 120 | 1.8 | 5.32 | 2.621 | 0.89 | -3.87 | 4 |
| 3 | 900 | 180 | 120 | 2.4 | 7.04 | 3.468 | 3.13 | -1.38 | 1 |

## Interpretation

Compare OOS net to the full-sample best. If OOS net is positive and drawdown is 
acceptable, the strategy may generalize. If OOS is negative or much worse than 
the in-sample best, the in-sample result was likely parameter overfitting.
