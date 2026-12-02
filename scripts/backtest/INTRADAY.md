# Intraday 1-minute mean reversion (own 1Hz L1 feed, executable prices)

Strategy: z-score of rolling OLS residual of log mid-ratio on 1-minute bars
resampled from `book_l1` (last bid/ask per minute), entry on |z| crossing back
from beyond threshold, exit at zero-cross, stop ±3.5. Trades executed at touch:
long A pays ask, short B receives bid (and reverse on exit) — the spread is the
cost model. No extra fees, matching the live $50/trade, no-fee setup.

Window: 2 days of collected data = 2881 one-minute bars.

## XPT/XPD ($50/trade)

| Lookback | Entry | Trades | Net | Wins |
|---:|---:|---:|---:|---:|
| 60 | 2.0 | 34 | -0.05 | 20 |
| 60 | 2.4 | 21 | -0.60 | 8 |
| 120 | 2.0 | 18 | 1.26 | 12 |
| 120 | 2.4 | 13 | 0.89 | 9 |
| 240 | 2.0 | 14 | -0.19 | 7 |
| 240 | 2.4 | 8 | -0.01 | 4 |

## XAU/XAG ($50/trade)

| Lookback | Entry | Trades | Net | Wins |
|---:|---:|---:|---:|---:|
| 60 | 2.0 | 41 | 0.46 | 30 |
| 60 | 2.4 | 20 | 0.38 | 16 |
| 120 | 2.0 | 25 | 0.44 | 19 |
| 120 | 2.4 | 18 | 0.26 | 12 |
| 240 | 2.0 | 26 | 0.45 | 16 |
| 240 | 2.4 | 22 | 0.32 | 12 |

## Reading

- After spread costs the edge is ~zero: best cells are +1.26 and +0.46 on $50
  notional over 2 days. Win rates are high (up to 73%) but wins are tiny vs
  losses — the classic signature of a spread-dominated book.
- Contrast with the same pairs on 4H bars, where a small but real edge survived
  costs. Faster is not better here: at 1-minute horizon the bid/ask cross eats
  the mean reversion.
- Thin sample: only 2 days of history (8–41 trades per cell). Re-run with more
  history before drawing a final line, but the cost math will not improve.
- Verdict: **do not trade the 1-minute version**. Keep signals on 4H.
