# Absolute-spread range breakout vs z-score entries (Binance 4H, $50/trade, 2bps slip)

Same rolling OLS residual, same walk-forward (90d train / 30d test). Only the
entry/exit rule differs:
- **z-score** (current default): enter on |z| crossing back from beyond threshold, exit at zero cross, stop ±3.5.
- **range**: enter on trailing-window breakout (short spread at new trailing high, long at new trailing low), exit at trailing-mean cross, stop at 1.5x entry range.

## Walk-forward OOS net (worst DD in brackets, trades)

| Pair | z-score | Range breakout |
|---|---:|---:|
| XAU/XAG 60 | +4.50 (-1.28, 16) | +0.78 (-2.47, 29) |
| XPT/XPD 30 | +4.62 (-6.80, 19) | +2.90 (-4.21, 57) |
| XAG/XPT 90 | +8.96 (-2.37, 6) | +5.31 (-3.14, 20) |
| OP/AVAX 90 | +18.77 (-11.97, 22) | +29.69 (-11.47, 22) |

## Reading

- On metals the z-score wins or ties everywhere, with 2-3x fewer trades (fewer costs, less churn). Breakout entries fire on every new extreme — including the start of trends — while crossing-back entries wait for the turn.
- OP/AVAX is the exception: range-breakout earns more (+29.69 vs +18.77) at the same drawdown. Crypto pairs trend harder; waiting for the cross back leaves money on the table there.
- Verdict: **keep z-score as the default for metals; range-breakout is a legitimate alternative specifically for OP/AVAX.** A per-pair entry rule (z-score for the three metals pairs, breakout for OP/AVAX) is supported by this test and stays implemented as an option, not the default.
