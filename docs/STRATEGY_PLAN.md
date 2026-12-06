# Strategy development plan — focused pairs program (2026-12-05)

Target strategy: rolling-OLS-hedge-ratio residual z-score, no-confirmation
entries, regime gate, 60 s freshness gate. Universe: XAU/XAG (primary, sized),
XPT/XPD + XAU/XPT (candidates, small size only). XAG/XPT and OP-AVAX stay
monitor-only. Live engine params are provisional (MEXC-fitted) until the
February own-data walk-forward.

## 1. Current application state

### Services (both live, both healthy, post-PR-22)

| Service | Version | State |
|---|---|---|
| Collector (`weather-api`) | 0.4.0-four-pairs | 1 Hz × 6 symbols, 0 drops / 0 bans, skew ~2 ms |
| Signal engine (`signal-engine`) | 0.4.1-python | `resid_tstat` + alias, no `stationary`, forming-bucket excluded, `stale`/`data_as_of` on responses |

Collector build start: epoch 1796492438 (2026-12-05 17:40:38 UTC / 19:40 local).
Full 24h T9 scheduled 2026-12-06 19:42 local. 10-day signal warm-up check
scheduled 2026-12-09 22:00 local.

### Data on hand

- Own Binance L1: growing daily since 2026-11-27 (60-day retention, ~5 GB ceiling, currently ~200 MB). Powers: freshness stats, spread checks, and — from ~Dec 9 — first live z-behavior.
- MEXC 4H/1H kline caches (180d, five metals + USOIL/UKOIL 4H + 1H resample base).
- Staleness distribution measured on own feed: XPT/XPD exceed 250 ms on ~44% of cycles, 60 s on 5–9%; XAU/XAG max 6 s observed.
- Top-of-book depth measured: XAU ~$100k, XAG ~$76k, AVAX ~$2.9k, OP ~$350, XPT ~$214, XPD ~$100 (p50, per side). **$500 orders are invisible on XAU/XAG and larger than the book on XPT/XPD.**

### Evidence ledger (all $50 sizing, 2 bps slip/leg unless noted)

- Walk-forward OOS (4H): XAU/XAG +2.15, XPT/XPD +0.15 (→ +2.23 / +6.33 on 1H without confirmation), XAU/XPT +1.38 (→ +2.72 without), USOIL/UKOIL −1.87 (rejected), copper pairs rejected.
- Timeframes 4H ≈ 6H > 1H for candidates; fixed-3% threshold rejected (7× churn, same net); exit time-caps help only rejected pairs — baseline exits kept.
- Sep 1 → now reconstruction at live params: 14 trades, +$8.16 net, dominated by one OP-AVAX trade; XPT-XPD −$0.02.
- Dec 2 live event: ratio z hit −3.15 with no entry (confirmation rule) — motivated the no-confirmation change.

### Known gaps

- Engine still runs confirmation entries; regime gate (5% threshold) is in-sample-only; freshness gate not implemented; backtest duplicates strategy code (parity-tested, not shared); Go engine mirrors Python with drift risk; dashboard shows 4 pairs without XAU-XPT and without signal state; two screen reports + XAU/XPT report uncommitted.

## 2. Data we need (have vs. missing)

| Need | Status | How to get it |
|---|---|---|
| 30d own 4H bars (warm-up read) | accumulating, ready ~Dec 9 | wait; no action |
| 90d own 4H bars (full revalidation) | accumulating, ready ~Feb 2026 | wait; no action |
| Funding rates (cost model hole) | **missing** | start collecting now (Binance `premiumIndex` 8h marks) into a small table or CSV log; backfill history via API where available |
| Fill/slippage truth | **missing** | shadow ledger: log signals + next-bar hypothetical fills from day one of new logic |
| Regime-threshold validation | in-sample only | anchored walk-forward with threshold as the single new degree of freedom |
| Depth ladders beyond top level | missing (bookTicker is L1-only) | periodic `@depth20` snapshots for XPT/XPD only, to size the small-book problem precisely |

## 3. Development plan

### Phase 1 — Validate the last unvalidated piece (no deploy)
- Walk-forward-validate the 5% regime threshold (single new degree of freedom, same folds/scoring). Lock the value or drop the gate.
- Acceptance: OOS improves or holds on XAU/XAG + XPT/XPD + XAU/XPT without fold-selection instability.

### Phase 2 — One strategy codebase (review, then merge)
- `signal/strategy.py` becomes the single source: `require_reversion=False`, regime gate, freshness gate via `max(ts_sec)` sidecar query, XAU-XPT pair config (90/2.0–2.2 per screen).
- Research backtest imports it (delete the duplicate); Go engine mirrors; parity tests extended; version bump.
- Acceptance: `go test ./...`, 34+ Python tests, both Docker images build, container smoke (graceful 503 on DB failure).

### Phase 3 — Signal-only deploy + shadow mode (no T9 reset)
- Build + deploy `signal-engine` only. Collector and template frozen.
- Verify: new version string, payload shapes, one clean 60 s refresh cycle, 0 errors.
- Start shadow ledger (signals + hypothetical fills) and funding collection from the same day.
- Acceptance: 7 clean days of snapshots, shadow fills within modeled slippage on XAU/XAG.

### Phase 4 — Reads, not changes
- Dec 9 warm-up check: confirm live z-behavior sane on new logic (informational; new-behavior baseline).
- Dec 6 T9: leave the schedule alone (collector untouched by this plan).
-kill rule armed from deploy day: halt new entries if trailing-30d realized net < −$15 or DD > $25.

### Phase 5 — February decision gate (own-data walk-forward)
- Export 90d of own Binance 4H ask closes per pair; re-run anchored walk-forward; re-pick lookbacks/entries; document provenance (replaces MEXC-fitted params).
- GO (tiny-live, XAU/XAG only, $50→$500 sizing per depth table) only if: OOS net positive after costs *including measured funding*, folds stable, shadow fills track modeled slippage.
- Otherwise: keep researching or kill the live ambition; the collector keeps value as a dataset regardless.

### Explicitly deferred
Dashboard pair/state alignment (rides a future collector deploy; static page blocks nothing), Go/Python dedup beyond the strategy module, auth/private-port (accepted risk, revisit before wider exposure), new pairs beyond XAU/XPT (BTC/ETH stays a candidate for later).

## 4. Risks

- Overfitting the same 180d window with each added gate — mitigated by frozen scoring and the February independent revalidation.
- XPT beta drift (0.8 → 0.45 observed) — regime gate should catch it; if not, the pair drops to monitor-only.
- Funding dominates the edge — Phase 3 collection exists precisely to find this out before money.
- Thin-book fills at any size above $50 on XPT/XPD/OP — depth table is the sizing law; no overrides.
