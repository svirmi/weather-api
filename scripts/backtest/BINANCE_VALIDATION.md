# Binance-venue validation (public 4H klines, $50/trade, 2bps slip)

Same strategy and walk-forward harness as the MEXC screens, but on Binance USDT-M data — the venue the live engine trades. Kline closes stand in for asks (klines carry no bid/ask). Contract listing dates bound history length (XPT/XPD ~Jan-30, XAG ~Jan-07).

| Pair | Aligned bars | OOS net | OOS DD | OOS trades | Folds |
|---|---:|---:|---:|---:|---:|
| XAUUSDT / XAGUSDT | 1260 | 4.50 | -1.28 | 16 | 7 |
| XPTUSDT / XPDUSDT | 1260 | 4.62 | -6.80 | 19 | 7 |
| XAGUSDT / XPTUSDT | 1260 | 8.96 | -2.37 | 6 | 7 |
| OPUSDT / AVAXUSDT | 1620 | 18.77 | -11.97 | 22 | 9 |

## Per-fold detail

### XAUUSDT / XAGUSDT
| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 2.4 | 1.85 | 0.13 | -0.24 | 1 |
| 2 | 60 | 2.4 | 1.98 | 0.50 | -0.17 | 2 |
| 3 | 60 | 2.0 | 2.57 | 0.98 | -0.44 | 2 |
| 4 | 60 | 2.0 | 3.56 | 0.57 | -0.29 | 1 |
| 5 | 60 | 2.0 | 4.13 | 1.93 | -0.88 | 6 |
| 6 | 60 | 2.0 | 6.06 | 1.07 | -0.15 | 2 |
| 7 | 60 | 2.0 | 7.13 | -0.68 | -1.28 | 2 |

### XPTUSDT / XPDUSDT
| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 2.2 | 7.64 | -0.72 | -4.81 | 3 |
| 2 | 120 | 2.2 | 4.43 | -2.36 | -4.24 | 5 |
| 3 | 60 | 2.2 | 3.99 | 1.61 | -0.92 | 2 |
| 4 | 120 | 2.2 | 5.22 | -3.54 | -5.08 | 3 |
| 5 | 60 | 2.2 | 4.55 | 5.54 | -2.56 | 2 |
| 6 | 60 | 2.2 | 10.09 | 1.64 | -0.68 | 2 |
| 7 | 60 | 2.2 | 11.73 | 2.45 | -1.18 | 2 |

### XAGUSDT / XPTUSDT
| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 120 | 2.2 | 1.26 | 3.83 | -1.06 | 2 |
| 2 | 120 | 2.2 | 5.09 | -1.30 | -2.37 | 0 |
| 3 | 120 | 2.2 | 3.79 | 2.69 | -0.65 | 1 |
| 4 | 120 | 2.2 | 6.48 | 0.72 | -1.10 | 1 |
| 5 | 120 | 2.2 | 7.20 | 0.79 | -0.80 | 1 |
| 6 | 120 | 2.2 | 7.99 | 1.61 | -0.89 | 1 |
| 7 | 120 | 2.2 | 9.60 | 0.62 | -0.61 | 0 |

### OPUSDT / AVAXUSDT
| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 1.8 | 5.29 | 5.84 | -1.73 | 3 |
| 2 | 60 | 1.8 | 11.13 | -1.52 | -5.54 | 1 |
| 3 | 60 | 1.8 | 9.62 | 5.47 | -3.72 | 5 |
| 4 | 60 | 1.8 | 15.09 | -0.90 | -7.86 | 5 |
| 5 | 60 | 1.8 | 14.19 | 2.74 | -2.58 | 2 |
| 6 | 60 | 1.8 | 16.93 | -6.33 | -11.25 | 1 |
| 7 | 60 | 1.8 | 10.59 | 4.62 | -11.27 | 3 |
| 8 | 90 | 1.8 | 19.97 | 8.99 | -3.17 | 1 |
| 9 | 90 | 1.8 | 28.96 | -0.15 | -3.94 | 1 |

Caveats: kline closes, not asks; no funding; OOS trade counts are small (1-22 per pair).
