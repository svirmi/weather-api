# Binance-venue validation (public 4H klines, $50/trade, 2bps slip)

Same strategy and walk-forward harness as the MEXC screens, but on Binance USDT-M data — the venue the live engine trades. Kline closes stand in for asks (klines carry no bid/ask). Contract listing dates bound history length (XPT/XPD ~Jan-30, XAG ~Jan-07).

| Pair | Aligned bars | OOS net | OOS DD | OOS trades | Folds |
|---|---:|---:|---:|---:|---:|
| OPUSDT / APTUSDT | 1620 | 29.34 | -13.60 | 16 | 9 |
| OPUSDT / ARBUSDT | 1620 | 19.14 | -11.72 | 24 | 9 |

## Per-fold detail

### OPUSDT / APTUSDT
| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 90 | 2.4 | -4.22 | 6.85 | -2.50 | 0 |
| 2 | 90 | 2.4 | 2.63 | -0.51 | -7.06 | 0 |
| 3 | 90 | 2.4 | 2.12 | -4.64 | -8.67 | 1 |
| 4 | 30 | 2.0 | 0.74 | 4.59 | -10.08 | 2 |
| 5 | 30 | 2.0 | 5.33 | -2.36 | -4.02 | 2 |
| 6 | 30 | 2.0 | 2.98 | 0.91 | -1.84 | 2 |
| 7 | 30 | 2.0 | 3.88 | 11.85 | -5.84 | 3 |
| 8 | 30 | 2.0 | 15.73 | 8.04 | -0.02 | 2 |
| 9 | 30 | 2.0 | 23.77 | 4.62 | -1.93 | 4 |

### OPUSDT / ARBUSDT
| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 1.8 | 9.30 | -0.45 | -4.07 | 4 |
| 2 | 30 | 1.8 | 8.85 | -0.70 | -2.10 | 2 |
| 3 | 30 | 1.8 | 8.15 | -0.17 | -6.21 | 2 |
| 4 | 30 | 1.8 | 7.98 | -2.03 | -11.05 | 5 |
| 5 | 120 | 2.4 | 7.74 | 0.00 | 0.00 | 0 |
| 6 | 120 | 2.4 | 7.74 | 1.58 | -0.80 | 1 |
| 7 | 30 | 1.8 | 16.26 | 19.31 | -7.80 | 2 |
| 8 | 30 | 1.8 | 35.56 | 7.88 | -1.24 | 4 |
| 9 | 30 | 1.8 | 43.44 | -6.29 | -11.72 | 4 |

Caveats: kline closes, not asks; no funding; OOS trade counts are small (1-22 per pair).
