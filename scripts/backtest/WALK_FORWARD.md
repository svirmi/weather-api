# Walk-forward validation report

Anchored expanding train window: 90 days train, 30 days test. For each fold, 
parameters are selected on train data only, then applied to unseen test data. 
The rolling hedge ratio and z-score are computed on all prior bars, so each test 
window starts with correct rolling state. No fees; 2 bps slippage per leg.

## Aggregated out-of-sample results

| Pair | OOS net | OOS max DD | OOS trades | Folds | Full-sample best |
|---|---:|---:|---:|---:|---|
| XAU_USDT / SILVER_USDT | 1.76 | -2.40 | 5 | 3 | 90/2.0 (4.48) |
| XPT_USDT / XPD_USDT | 0.57 | -1.79 | 4 | 3 | 30/2.4 (4.87) |
| XPT_USDT / COPPER_USDT | -3.08 | -7.35 | 4 | 3 | 90/1.8 (10.11) |
| XAU_USDT / COPPER_USDT | -1.15 | -2.87 | 3 | 3 | 120/2.2 (7.26) |
| SILVER_USDT / COPPER_USDT | 6.00 | -3.87 | 5 | 3 | 120/2.4 (10.17) |

## Per-fold detail

### XAU_USDT / SILVER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 120 | 1.8 | 2.39 | 4.509 | 1.95 | -0.09 | 1 |
| 2 | 720 | 180 | 120 | 1.8 | 4.35 | 8.208 | -1.45 | -2.40 | 2 |
| 3 | 900 | 180 | 90 | 2.0 | 3.22 | 2.439 | 1.26 | -0.55 | 2 |

### XPT_USDT / XPD_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 30 | 2.2 | 3.92 | 3.806 | 1.55 | -0.04 | 2 |
| 2 | 720 | 180 | 30 | 2.2 | 5.47 | 5.311 | -0.97 | -1.79 | 2 |
| 3 | 900 | 180 | 30 | 2.4 | 4.87 | 4.387 | 0.00 | 0.00 | 0 |

### XPT_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 60 | 1.8 | 7.18 | 7.479 | 1.01 | -0.78 | 3 |
| 2 | 720 | 180 | 60 | 1.8 | 8.19 | 8.531 | -4.78 | -5.95 | 0 |
| 3 | 900 | 180 | 90 | 1.8 | 9.42 | 9.515 | 0.69 | -2.05 | 1 |

### XAU_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 30 | 2.0 | 3.13 | 3.640 | 0.76 | -0.40 | 1 |
| 2 | 720 | 180 | 30 | 2.2 | 4.13 | 4.802 | 0.00 | 0.00 | 0 |
| 3 | 900 | 180 | 30 | 2.2 | 4.13 | 4.802 | -1.91 | -2.87 | 2 |

### SILVER_USDT / COPPER_USDT

| Fold | Train bars | Test bars | Chosen LB | Chosen entry | Train net | Train score | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 540 | 180 | 120 | 2.4 | 3.28 | 1.616 | 0.93 | -1.66 | 1 |
| 2 | 720 | 180 | 120 | 1.8 | 4.71 | 2.320 | 2.91 | -2.98 | 3 |
| 3 | 900 | 180 | 120 | 2.0 | 8.27 | 3.549 | 2.16 | -2.83 | 1 |

## Interpretation

Compare OOS net to the full-sample best. If OOS net is positive and drawdown is 
acceptable, the strategy may generalize. If OOS is negative or much worse than 
the in-sample best, the in-sample result was likely parameter overfitting.
