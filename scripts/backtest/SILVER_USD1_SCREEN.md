# SILVER_USD1 / SILVER_USDT pair screen (MEXC 4H, 180d, $50/trade, 2bps slip)

Same strategy + walk-forward harness as screen_pair.py / UNTESTED_PAIRS_SCREEN.md: rolling OLS residual of log(A) on log(B), crossing-back entries, exit z=0, stop +/-3.5. In-sample grid LB 30/60/120 x entry 2.0/2.4. Walk-forward 90d train / 30d test, grid LB 30/60/90/120 x entry 1.8/2.0/2.2/2.4.

| Pair | Bars | Best in-sample (net @ params) | OOS net | OOS DD | OOS trades | Full-sample best | Params chosen by folds |
|---|---:|---|---:|---:|---:|---|---|
| SILVER_USD1/SILVER_USDT | 1080 | 2.13 @ 120/2.0 | 1.51 | -0.02 | 1 | 30/2.4 (1.51) | 30/2.2 |
| XAU_USDT/SILVER_USD1 | 1080 | 3.19 @ 60/2.0 | 0.35 | -2.44 | 4 | 60/2.0 (3.19) | 120/1.8, 60/2.0 |
| XAU_USDT/SILVER_USDT | 1080 | 3.85 @ 60/2.0 | 1.41 | -2.40 | 5 | 90/2.0 (4.48) | 120/1.8, 90/2.0 |
| SILVER_USD1/XPT_USDT | 1080 | 7.49 @ 30/2.0 | 1.59 | -0.59 | 4 | 30/2.4 (4.29) | 30/2.4 |
| SILVER_USDT/XPT_USDT | 1080 | 10.44 @ 30/2.0 | -0.75 | -3.06 | 6 | 90/2.2 (5.08) | 120/2.0, 30/2.4, 90/2.2 |
| SILVER_USD1/XPD_USDT | 1080 | 6.92 @ 60/2.0 | 1.63 | -2.60 | 5 | 60/2.2 (6.30) | 60/2.0, 90/2.4 |
| SILVER_USDT/XPD_USDT | 1080 | 7.90 @ 60/2.0 | -1.34 | -4.27 | 4 | 60/2.4 (4.53) | 60/2.4, 90/2.2, 90/2.4 |

## Per-pair detail

### SILVER_USD1/SILVER_USDT
In-sample best 120/2.0 = 2.13. OOS net 1.51, DD -0.02, trades 1. Full-sample best 30/2.4 = 1.51.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | 1.53 | 3 | -0.21 |
| 30 | 2.4 | 1.51 | 1 | -0.02 |
| 60 | 2.0 | 1.72 | 7 | -0.25 |
| 60 | 2.4 | 1.48 | 5 | -0.25 |
| 120 | 2.0 | 2.13 | 7 | -0.29 |
| 120 | 2.4 | 1.51 | 5 | -0.24 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 2.2 | 0.06 | 0.00 | 0.00 | 0 |
| 2 | 30 | 2.2 | 0.06 | 0.00 | 0.00 | 0 |
| 3 | 30 | 2.2 | 0.06 | 1.51 | -0.02 | 1 |

### XAU_USDT/SILVER_USD1
In-sample best 60/2.0 = 3.19. OOS net 0.35, DD -2.44, trades 4. Full-sample best 60/2.0 = 3.19.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | -1.60 | 15 | -2.70 |
| 30 | 2.4 | -0.62 | 9 | -1.85 |
| 60 | 2.0 | 3.19 | 12 | -1.26 |
| 60 | 2.4 | 0.90 | 7 | -1.33 |
| 120 | 2.0 | 2.93 | 6 | -2.06 |
| 120 | 2.4 | 1.45 | 5 | -2.06 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 120 | 1.8 | 2.87 | 1.48 | -0.25 | 1 |
| 2 | 120 | 1.8 | 4.35 | -1.57 | -2.44 | 2 |
| 3 | 60 | 2.0 | 2.75 | 0.44 | -0.18 | 1 |

### XAU_USDT/SILVER_USDT
In-sample best 60/2.0 = 3.85. OOS net 1.41, DD -2.40, trades 5. Full-sample best 90/2.0 = 4.48.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | -3.77 | 15 | -4.27 |
| 30 | 2.4 | -1.51 | 8 | -2.03 |
| 60 | 2.0 | 3.85 | 14 | -1.29 |
| 60 | 2.4 | 0.52 | 8 | -1.36 |
| 120 | 2.0 | 2.38 | 6 | -2.40 |
| 120 | 2.4 | 2.75 | 6 | -2.03 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 120 | 1.8 | 2.74 | 1.61 | -0.07 | 1 |
| 2 | 120 | 1.8 | 4.35 | -1.45 | -2.40 | 2 |
| 3 | 90 | 2.0 | 3.22 | 1.26 | -0.55 | 2 |

### SILVER_USD1/XPT_USDT
In-sample best 30/2.0 = 7.49. OOS net 1.59, DD -0.59, trades 4. Full-sample best 30/2.4 = 4.29.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | 7.49 | 13 | -1.90 |
| 30 | 2.4 | 4.29 | 6 | -0.59 |
| 60 | 2.0 | -1.33 | 17 | -6.12 |
| 60 | 2.4 | 1.51 | 10 | -3.73 |
| 120 | 2.0 | 3.70 | 7 | -2.98 |
| 120 | 2.4 | 3.47 | 4 | -2.98 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 2.4 | 2.71 | 0.53 | -0.59 | 3 |
| 2 | 30 | 2.4 | 3.24 | 1.06 | -0.10 | 1 |
| 3 | 30 | 2.4 | 4.29 | 0.00 | 0.00 | 0 |

### SILVER_USDT/XPT_USDT
In-sample best 30/2.0 = 10.44. OOS net -0.75, DD -3.06, trades 6. Full-sample best 90/2.2 = 5.08.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | 10.44 | 17 | -2.86 |
| 30 | 2.4 | 6.61 | 7 | -1.55 |
| 60 | 2.0 | -1.41 | 15 | -6.16 |
| 60 | 2.4 | 1.39 | 10 | -3.67 |
| 120 | 2.0 | 3.25 | 8 | -2.82 |
| 120 | 2.4 | 3.32 | 4 | -1.81 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 2.4 | 5.48 | 0.18 | -0.48 | 3 |
| 2 | 90 | 2.2 | 3.23 | 1.85 | -0.91 | 2 |
| 3 | 120 | 2.0 | 6.03 | -2.78 | -2.78 | 1 |

### SILVER_USD1/XPD_USDT
In-sample best 60/2.0 = 6.92. OOS net 1.63, DD -2.60, trades 5. Full-sample best 60/2.2 = 6.30.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | -0.38 | 13 | -5.82 |
| 30 | 2.4 | 2.53 | 9 | -1.87 |
| 60 | 2.0 | 6.92 | 13 | -4.43 |
| 60 | 2.4 | 4.75 | 5 | -2.23 |
| 120 | 2.0 | -2.43 | 6 | -11.35 |
| 120 | 2.4 | 0.67 | 4 | -7.57 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 2.0 | 6.71 | -0.39 | -2.23 | 1 |
| 2 | 60 | 2.0 | 6.32 | 1.84 | -1.38 | 3 |
| 3 | 90 | 2.4 | 3.40 | 0.18 | -2.60 | 1 |

### SILVER_USDT/XPD_USDT
In-sample best 60/2.0 = 7.90. OOS net -1.34, DD -4.27, trades 4. Full-sample best 60/2.4 = 4.53.

| LB | Entry | In-sample net | Trades | MaxDD |
|---:|---:|---:|---:|---:|
| 30 | 2.0 | -2.07 | 14 | -5.75 |
| 30 | 2.4 | 2.79 | 9 | -1.82 |
| 60 | 2.0 | 7.90 | 11 | -7.80 |
| 60 | 2.4 | 4.53 | 4 | -2.36 |
| 120 | 2.0 | -2.18 | 6 | -11.44 |
| 120 | 2.4 | 0.24 | 4 | -7.66 |

| Fold | Chosen LB | Chosen entry | Train net | Test net | Test DD | Test trades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 2.4 | 2.67 | -0.81 | -2.36 | 0 |
| 2 | 90 | 2.2 | 1.89 | -0.43 | -2.54 | 3 |
| 3 | 90 | 2.4 | 2.30 | -0.11 | -1.86 | 1 |

### SILVER_USD1/SILVER_USDT — direct-pair deep dive

Same metal, different margin currency (beta 1.001–1.002 at every lookback).
Log-spread: mean −11 bps, std 23.8 bps, extremes −291/+271 bps. ADF t-stat
−7.4 (strongly stationary — trivially, it is the same silver), OU half-life
~0.2 days: deviations snap back within about one 4H bar. Only 48 of 962
finite-z bars sit beyond ±2.0, and the book holds a position 1–3% of the time.

| LB | Entry | Net @2bps | Trades | Net @realistic 35bps/leg | Costs @35bps |
|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | +1.53 | 3 | −0.59 | 2.24 |
| 30 | 2.4 | +1.51 | 1 | +0.80 | 0.75 |
| 60 | 2.0 | +1.72 | 7 | −3.20 | 5.20 |
| 60 | 2.4 | +1.48 | 5 | −2.04 | 3.72 |
| 120 | 2.0 | +2.13 | 7 | −2.78 | 5.18 |
| 120 | 2.4 | +1.51 | 5 | −1.99 | 3.70 |

Reading: at fantasy 2 bps costs the pair "earns" $1.50–2 over six months on
1–7 trades — dust, not a strategy. At realistic costs (USD1 leg quoted
~66 bps wide, so ~35 bps/leg all-in) every configuration goes negative
except one single 1-bar trade. The typical signal (~20–25 bps deviation on
$50 ≈ cents) is smaller than the crossable spread on the USD1 leg alone.
The ±270 bps prints are USD1-leg illiquidity, not executable edge. This is
stablecoin-basis trading (USDT vs USD1) with silver as the vehicle, not a
metals spread — **reject as untradable**.

## Liquidity (MEXC contract ticker, 2026-12-02)

| Symbol | Last | 24h volume | Open interest | Bid / Ask | Spread |
|---|---|---:|---:|---|---:|
| SILVER_USDT | 44.58 | 786,852,560 | 202,528,455 | 44.57 / 44.58 | ~2 bps |
| SILVER_USD1 | 43.97 | 233,597 | 8,184,352 | 43.91 / 44.20 | ~66 bps |
| XAU_USDT | 3658.29 | 109,667,152 | 73,749,427 | 3658.05 / 3658.06 | ~0 bps |
| XPT_USDT | 1337.09 | 708,771 | 12,423,420 | 1336.84 / 1337.11 | ~2 bps |
| XPD_USDT | 973.60 | 3,681,242 | 15,181,170 | 973.59 / 973.69 | ~1 bps |

SILVER_USD1 volume is ~3400x thinner than SILVER_USDT and its quoted spread is
~66 bps vs ~2 bps — the 2 bps slippage used in every backtest above does not
apply to the USD1 leg. Return correlation USD1 vs USDT is 0.956; log-spread
std is 23.8 bps around a -11 bps mean.

## Verdict

- **SILVER_USD1/SILVER_USDT: reject.** Same underlying, 24 bps spread
  volatility, 1 OOS trade in 6 months — there is nothing to trade.
- **XAU or XPT/XPD paired with SILVER_USD1 instead of SILVER_USDT: reject.**
  The USD1 legs show similar-or-slightly-better OOS in this window, but on
  4–5 OOS trades (noise), and the backtest costs them at 2 bps while the live
  spread is ~66 bps. Real net would be deeply negative.
- **Same underlying, no diversification, far worse execution — stick with
  SILVER_USDT.**

Caveats: one 180d in-sample window; MEXC 4H klines (closes, not asks); no funding; OOS trade counts small.
