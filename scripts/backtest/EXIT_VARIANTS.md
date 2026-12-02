# Exit-rule variants — anchored walk-forward (2026-12-01)

Per-pair lookback/entry are pre-registered from the live config (or 60/2.0 for copper pairs); only the exit rule varies. Walk-forward: 90d train / 30d test, 3 folds, no fees, 2 bps slippage per leg. Lookbacks are scaled x4 for 1H to keep the same time horizon.

Funding is NOT modeled (not collected). The holding column is only a proxy for funding exposure.

## 4H

| Variant | Sum OOS net | Worst pair DD | OOS trades | Avg hold (bars) |
|---|---:|---:|---:|---:|
| baseline | 2.68 | -7.45 | 19 | 35.2 |
| time_cap_5d | -1.50 | -3.90 | 21 | 15.4 |
| time_cap_10d | 7.93 | -4.28 | 20 | 20.7 |
| z_band_0.5 | 5.08 | -5.03 | 23 | 16.6 |
| z_band_1.0 | 3.34 | -5.03 | 23 | 14.5 |
| band0.5_cap10d | 7.18 | -2.82 | 23 | 13.0 |

OOS net by pair:

| Pair | baseline | time_cap_5d | time_cap_10d | z_band_0.5 | z_band_1.0 | band0.5_cap10d |
|---|---:|---:|---:|---:|---:|---:|
| XAU_USDT/SILVER_USDT | 1.36 | 1.36 | 1.36 | 0.71 | 0.19 | 0.71 |
| XPT_USDT/XPD_USDT | 0.15 | 0.15 | 0.15 | -0.39 | -0.90 | -0.39 |
| XPT_USDT/COPPER_USDT | 2.37 | -3.05 | 1.81 | -0.64 | -0.40 | -0.64 |
| XAU_USDT/COPPER_USDT | -1.40 | -2.42 | 0.40 | -0.13 | -1.06 | 0.94 |
| SILVER_USDT/COPPER_USDT | 0.20 | 2.46 | 4.21 | 5.53 | 5.51 | 6.56 |

## 1H

| Variant | Sum OOS net | Worst pair DD | OOS trades | Avg hold (bars) |
|---|---:|---:|---:|---:|
| baseline | -2.72 | -10.55 | 53 | 89.5 |
| time_cap_5d | -12.57 | -7.63 | 55 | 41.9 |
| time_cap_10d | -0.02 | -7.44 | 53 | 54.5 |
| z_band_0.5 | 1.79 | -6.06 | 57 | 60.7 |
| z_band_1.0 | 0.76 | -5.09 | 58 | 42.7 |
| band0.5_cap10d | 2.03 | -6.06 | 57 | 41.9 |

OOS net by pair:

| Pair | baseline | time_cap_5d | time_cap_10d | z_band_0.5 | z_band_1.0 | band0.5_cap10d |
|---|---:|---:|---:|---:|---:|---:|
| XAU_USDT/SILVER_USDT | -0.64 | -0.80 | -0.64 | 0.23 | -1.54 | 0.23 |
| XPT_USDT/XPD_USDT | 0.75 | 0.75 | 0.75 | -0.39 | -2.25 | -0.39 |
| XPT_USDT/COPPER_USDT | 2.72 | -3.16 | 1.74 | 2.98 | 2.61 | 2.07 |
| XAU_USDT/COPPER_USDT | -1.74 | -2.87 | -0.86 | -1.14 | -1.48 | -0.26 |
| SILVER_USDT/COPPER_USDT | -3.81 | -6.49 | -1.01 | 0.11 | 3.42 | 0.38 |

