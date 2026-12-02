# Raw ratio vs log spread (180d MEXC 4H, $50/trade, 2bps slip, crossing-back entries)

Spread definitions compared, everything else identical (rolling OLS hedge,
z-score, exit 0, stop 3.5):
- **log**: residual of `log(A)` on `log(B)` (current validated basis)
- **raw**: residual of plain prices `A` on `B`

## In-sample @ chosen params

| Pair | LB/entry | log net | raw net | log trades | raw trades | log DD | raw DD |
|---|---|---:|---:|---:|---:|---:|---:|
| XPT/XPD | 30/2.2 | 4.08 | 2.50 | 9 | 8 | -2.56 | -2.69 |
| XAU/SILVER | 60/2.0 | 3.85 | 294.68 | 14 | 16 | -1.29 | -75.87 |
| SILVER/XPT | 90/2.2 | 5.08 | 2.77 | 5 | 6 | -0.91 | -1.97 |
| OP/AVAX | 90/2.4 | 11.53 | 5.84 | 2 | 3 | -1.64 | -3.04 |

## Walk-forward, fixed chosen params (90d train / 30d test)

| Pair | log OOS | raw OOS | log DD | raw DD |
|---|---|---:|---:|---:|
| XPT/XPD | 0.15 | -0.55 | -2.56 | -2.69 |
| XAU/SILVER | 1.36 | 169.20 | -1.29 | -24.16 |
| SILVER/XPT | 2.86 | 3.11 | -0.91 | -1.77 |
| OP/AVAX | 8.55 | 1.04 | -0.02 | -1.11 |

## Walk-forward, full grid (lookback 30/60/90/120 x entry 1.8-2.4, XAU/SILVER)

| Basis | OOS net | OOS DD | Trades | Fold params |
|---|---|---:|---:|---|
| log | 1.62 | -2.40 | 5 | 120/1.8, 120/1.8, 90/2.0 |
| raw | -14.15 | -90.26 | 5 | 90/2.0, 120/1.8, 60/2.4 |

## Reading

- On 3 of 4 pairs raw is flat or worse, in-sample and out-of-sample.
- The XAU/SILVER raw spike (+294.68 in-sample, +169.20 fixed-param OOS) does
  **not** survive train-only parameter selection: full-grid raw OOS is -14.15
  with DD -90.26 and unstable fold params (90/2.0, 120/1.8, 60/2.4). Classic
  parameter-specific overfit to a trending window, caught by walk-forward.
- Z-shape diagnostics (mean/std/autocorr) are nearly identical between bases,
  as expected for standardized scores; the difference is which bars trigger.
- Verdict: **keep log basis**. The `spread_mode` flag stays in
  `backtest.py` for research, but live signals and defaults remain log.
