# Entry-gate test: ADF stationarity + volatility filter (180d MEXC 4H, $50/trade)

Gates apply at the entry bar only; exits/stops unchanged (exit 0, stop 3.5,
crossing-back entries). `entry_gates` is a parameter of
`backtest_zscore_mean_reversion` in `backtest.py`.

## In-sample @ chosen params

| Pair | Gates | Net | Trades | Max DD |
|---|---|---:|---:|---:|
| XPT/XPD 30/2.2 | none | 4.08 | 9 | -2.56 |
| XPT/XPD 30/2.2 | adf | 0.00 | 0 | 0.00 |
| XPT/XPD 30/2.2 | vol | -0.61 | 3 | -1.79 |
| XAU/SILVER 60/2.0 | none | 3.85 | 14 | -1.29 |
| XAU/SILVER 60/2.0 | adf | 0.00 | 0 | 0.00 |
| XAU/SILVER 60/2.0 | vol | 1.29 | 5 | -1.29 |
| SILVER/XPT 90/2.2 | none | 5.08 | 5 | -0.91 |
| SILVER/XPT 90/2.2 | vol | 4.52 | 4 | -0.80 |
| OP/AVAX 90/2.4 | none | 11.53 | 2 | -1.64 |
| OP/AVAX 90/2.4 | vol | 8.55 | 1 | -0.02 |

## Walk-forward, fixed chosen params (90d train / 30d test)

Gate `none` = baseline; `vol` shown where it changed the outcome.

| Pair | Gates | OOS net | OOS DD | OOS trades |
|---|---|---:|---:|---:|
| XPT/XPD | none | 0.15 | -2.56 | 5 |
| XPT/XPD | vol | -0.98 | -1.79 | 2 |
| XAU/SILVER | none | 1.36 | -1.29 | 6 |
| XAU/SILVER | vol | -0.35 | -1.29 | 2 |
| SILVER/XPT | none | 2.86 | -0.91 | 3 |
| SILVER/XPT | vol | 2.30 | -0.80 | 2 |
| OP/AVAX | none | 8.55 | -0.02 | 1 |
| OP/AVAX | vol | 8.55 | -0.02 | 1 |

(`adf`, alone or combined, produced 0 trades everywhere and is omitted from
the walk-forward table.)

## Reading

- **ADF gate kills everything.** Requiring ADF < -2.86 on the entry window
  yields zero trades on all four pairs, in-sample and OOS. Verified the ADF
  implementation itself is sane (XAU/SILVER distribution: mean -2.04,
  15% of bars below -2.86) — the problem is conceptual: entries fire on |z|
  excursions, i.e. exactly when the residual looks *least* stationary over
  that window. "Deviating AND stationary right now" is nearly self-contradictory.
- **Vol filter cuts trades ~50-70% without improving net.** It trims losers and
  winners roughly equally (XAU/SILVER 3.85 -> 1.29, SILVER/XPT 5.08 -> 4.52).
  Fewer, no better.
- Verdict: **do not gate entries this way**. The base strategy stands.
  A sensible follow-up would be a *slow* cointegration check (ADF over 2-4x
  lookback as a pair health flag, not an entry condition) — that answers
  "is this pair tradable at all" instead of blocking individual entries.
