# XAU/XPT screen — gold vs platinum (2026-12-05)

Symbols `XAU_USDT` / `XPT_USDT`, MEXC contract 4H klines, 180 days
(2026-06-08 → 2026-12-05, 1,080 bars). $50/leg, no fees; slippage shown at
2 bps/leg. Same strategy everywhere else: rolling OLS hedge-ratio residual of
log(A) on log(B), entry |z|>threshold with crossing-back confirmation (unless
noted), exit at z=0, stop ±3.5.

## In-sample grid

| LB | Entry | Net (0 cost) | Net (2bps slip) | Trades | Max DD | Beta |
|---:|---:|---:|---:|---:|---:|---:|
| 30 | 2.0 | +0.43 | -0.10 | 17 | -2.33 | 0.548 |
| 30 | 2.4 | +0.04 | -0.24 | 9 | -1.95 | 0.548 |
| 60 | 2.0 | +0.32 | -0.14 | 14 | -2.69 | 0.558 |
| 60 | 2.4 | +0.96 | +0.77 | 6 | -1.79 | 0.558 |
| 90 | 2.0 | +2.77 | +2.46 | 10 | -1.95 | 0.573 |
| 90 | 2.4 | +3.53 | +3.28 | 8 | -1.95 | 0.573 |
| 120 | 2.0 | +3.52 | +3.21 | 10 | -2.12 | 0.590 |
| 120 | 2.4 | +3.58 | +3.33 | 8 | -2.12 | 0.590 |

Read: 90/120 positive at both entries with ~-2 drawdowns; 30/60 flat to
negative. No parameter cliff — unlike XPT/XPD, which flips sign between 60
and 120. Beta 0.55–0.59 across all lookbacks (stable hedge).

## Walk-forward (anchored 90d train / 30d test, 3 folds)

| Variant | OOS net | OOS max DD | OOS trades | Full-sample best |
|---|---:|---:|---:|---|
| with confirmation | +1.38 | -1.52 | 7 | 120/2.2 (+4.11) |
| without confirmation | +2.72 | -1.80 | 12 | 90/2.0 (+3.38) |

Per-fold (no confirmation): train +0.66/+2.28/+1.40 → test +1.62/-0.88/+1.99.
All three folds independently selected lookback 90 (90/2.0, 90/2.0, 90/2.0) —
stable parameter selection, the opposite of the overfitting pattern. Two of
three test folds positive; the losing fold (-0.88) stays inside the -1.80 max DD.

## Interpretation

Cleanest screen to date: consistent in-sample across 90/120, stable fold
selection, OOS positive under both entry rules, no-confirmation better on a
third pair (+1.38 → +2.72, 7 → 12 trades). Promoted to candidate #3 alongside
XAU/XAG and XPT/XPD under the same rules: no-confirmation entries (pending
engine change), regime filter (pending walk-forward validation of the 5%
threshold), 60 s freshness gate, **small size only** — the XPT leg top-of-book
is ~$214 (p50), so $500 orders are disqualifying for this pair. Both symbols
are already collected; no infrastructure changes needed.

Caveats: 12 OOS trades is still a small sample; same 180-day window family as
all other screens (not independent confirmation); live validation on own
Binance bars still pending (Feb walk-forward); funding unmodeled.
