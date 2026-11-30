# Code Review — `svirmi/weather-api` (metals-collector + signal engine)

Reviewed at commit `556cfc2` ("feat: emit live signals for all four collected pairs").

Verification performed in a clean clone with Go 1.25.4:

| Check | Result |
|---|---|
| `gofmt -l .` | clean |
| `go vet ./...` | clean |
| `go build ./...` | clean |
| `go test ./...` | all packages pass |
| `python3 -m unittest discover scripts/backtest` | 10/10 pass |

No new third-party dependencies were introduced by the signal work (still only
`pgx/v5` + `golang.org/x/sync`); the Python research layer uses numpy/pandas/requests.

---

## Part 1 — What this code is and does

Despite the repository name and its GitHub description ("API aggregator server
for weather"), this repo contains **a metals/crypto market-data platform**: a
1 Hz Binance USDT-M futures L1 quote collector with a PostgreSQL time-series
store, a read-only public data API, an embedded dashboard, and — as of the last
week of commits — a live pairs-trading signal engine plus a Python backtesting
research suite.

### System map

```
Binance fapi (futures REST, public, IP-weight-limited)
   │  1 Hz, second-aligned cycles, N concurrent single-symbol bookTicker GETs
   ▼
collector (cmd/collector, Go, distroless, :9090)
   ├─ coordinator   — fan-out per cycle; any-leg-ban drops the whole cycle
   ├─ writer        — 2 s batched INSERT … ON CONFLICT DO NOTHING, bounded
   │                  in-memory ring (10 min) for DB outages
   ├─ partitions    — daily book_l1_YYYYMMDD; 7 ahead, drop aged (60 d)
   ├─ session       — hourly COMMODITY tradingSchedule → session_window
   └─ ops :9090     — /healthz /metrics /chart (embedded dashboard)
                      /api/v1/{rows,stats,sessions,spread,…} (read-only,
                      token-bucket limited, own 2-conn pgx pool)
   ▼
PostgreSQL 16 (book_l1: PK (ts_sec, symbol), numeric(20,8) prices as strings,
               daily range partitions, ~18 M rows / 35 d at 6 symbols)
   ▼ (read-only, own 2-conn pool, 60 s cache)
signal-engine (cmd/signalengine, Go, distroless, :9093)
   └─ /api/v1/signals — per-pair state (FLAT / LONG_A_SHORT_B / SHORT_A_LONG_B),
      z-score, hedge beta, latest 4H bar ts, both ask prices
   ▼ parameters sourced from
research (scripts/backtest/*.py — MEXC 4H klines, not the local DB)
   └─ in-sample grids → anchored walk-forward validation → per-pair params
```

### The trading logic (the newest and most important part)

`internal/signal/calculate.go` implements, per pair:

1. **Resample** the collected 1 Hz asks into 4H bars (last ask per bucket,
   `internal/signal/store.go` SQL) over the last 35 days.
2. **Align** the two legs by bar timestamp, take logs.
3. **Rolling OLS hedge**: regress `log(A)` on `log(B)` over a per-pair lookback
   (30/60/90 bars), keep only positive betas.
4. **Residual + z-score**: residual of the latest bar against its rolling
   regression; z = (resid − mean)/std over the same window.
5. **State machine**: enter when |z| ≥ entry **and** the z-score is crossing
   back toward zero (falling z above +entry → short the ratio; rising z below
   −entry → long the ratio); exit at the zero crossing; hard stop at ±3.5.
   The final state after replaying all bars is what `/api/v1/signals` serves.
6. **Pairs & parameters** (`internal/signal/types.go:18-23`): XPT-XPD 30/2.2,
   XAU-XAG 60/2.0, XAG-XPT 90/2.2, OP-AVAX 90/2.4 (lookback bars / entry z;
   exit 0, stop 3.5 for all).

The collector side (coordinator/writer/partitions/binance client/verify/fake)
is mature v1.0 code that already passed its full T1–T9 test matrix; the recent
changes to it were: symbol set switched from 5 metals (incl. COPPERUSDT) to
4 metals + OP/AVAX, retention 45→60 days, and the new `internal/signal` +
`cmd/signalengine` growth from a no-DB scaffold into a DB-reading service.

---

## Part 2 — Findings

Severity: **P0** blocks correct deployment/operation · **P1** should be fixed
before relying on the signals · **P2** correctness/robustness risk · **P3** polish.

### P0-1 · signal-engine cannot boot on Northflank: no `DB_DSN` in its service spec

- `cmd/signalengine/main.go:46` — the service now hard-requires the database:
  `return config{}, errors.New("DB_DSN (or DATABASE_URL) is required")`, and
  `run()` exits non-zero before listening.
- `northflank.json:189-270` — the `signal-engine` CombinedService ships only
  `SIGNAL_ADDR` and `LOG_LEVEL` (`:249-250`) and references no secret group.
  The `API-KEYS` group that maps the addon's `POSTGRES_URI` to `DB_DSN` is
  defined at `northflank.json:56-73` but is not attached to *either* service
  spec (the collector evidently receives it through a manual UI attachment
  that the template does not capture — production works, so it exists
  somewhere the file doesn't describe).

Consequence: the next deploy of signal-engine crash-loops before the liveness
probe even matters. Worse, because the service specs use `updateMode: "put"`
and GitOps is bidirectional (RUNBOOK's own warning), **any manual UI fix will
be wiped on the next template apply** unless it is committed here.

Fix: add the secret-group link to the signal-engine service spec (and to the
collector's, to make the existing manual attachment declarative), e.g. a
`"secrets": [{"name": "API-KEYS", "provideRuntimeEnvironment": true}]` block
per Northflank's CombinedService schema, then apply the template once. A
docker-compose parity note: local `docker-compose.yml` has no signal-engine
service at all, so nothing offline would have caught this.

### P0-2 · The "validated strategy" is validated on different data than the engine consumes

Every backtest report in `scripts/backtest/` (REPORT.md, WALK_FORWARD.md,
UNTESTED_PAIRS_SCREEN.md, per-pair screens) was produced from **MEXC contract
4H klines** (`backtest.py:7` `BASE_URL = "https://contract.mexc.com"`), while
the live engine computes from **Binance USDT-M futures quotes resampled from
1 Hz L1 snapshots**. The repo is honest about this in a caveat
(`REPORT.md`: "MEXC 4H klines are not the 1 Hz L1 feed collected by this
project") — but the conclusion deserves to be stated as a finding:

- Different venue → different prices, different funding, different microstructure.
- Kline *close* vs *last sampled ask in bucket* (`internal/signal/store.go:14`
  takes the last ask; a 4H kline close is the last trade price of the bucket).
- The z-score scale (and therefore entry thresholds 2.0-2.4) is data-dependent;
  a basis difference between venues shifts the residual distribution.
- RUNBOOK.md advertises "the validated strategy" and per-pair parameters "fixed
  from the walk-forward screen" — the validation does not transfer as-is.

Fix (minimum): re-run the same walk-forward grid on data resampled from
`book_l1` itself (the repo already has 60 days of it; a small Go or Python
exporter over `/api/v1/rows` or direct SQL gives true Binance 4H ask-close
bars) and re-pick parameters before trusting any emitted signal. Until then,
treat `/api/v1/signals` as unvalidated output.

### P1-1 · `FetchBars` re-scans ~18 M rows every 60 s

`internal/signal/store.go:11-19`:

```sql
SELECT extract(epoch FROM date_bin('4 hours', ts_sec, …)) AS t, symbol,
       (array_agg(ask ORDER BY ts_sec DESC))[1] AS ask
FROM book_l1 WHERE symbol = ANY($1) AND ts_sec >= $2 GROUP BY 1, 2
```

35 days × 86,400 s × 6 symbols ≈ **18.1 M heap rows** read per refresh, and
`array_agg` materializes all ~14,400 elements per (bucket × symbol) just to
keep one. There is no secondary index (PK is `(ts_sec, symbol)`; `ask` needs
a heap visit), the addon is a small shared-CPU Postgres, and the query
timeout is 30 s (`store.go:23`). The 60 s cache TTL means this runs
continuously; as retention grows to 60 days the scan stays at 35 days
(`historyDays`), but growth in symbol count scales it linearly. If the query
times out, `snapshot()` returns no negative cache — every request then
triggers a fresh 30 s attempt while holding `e.mu`
(`cmd/signalengine/main.go:75-94`), so requests queue behind a dying query.

Fix options, in increasing effort:
1. Cheap: `DISTINCT ON (symbol, bucket) … ORDER BY symbol, bucket, ts_sec DESC`
   — same scan, no array building.
2. Right: make the snapshot **incremental** — persist the last consumed
   `(bucket, ts_sec)` per symbol and query only `ts_sec > cursor`, folding new
   rows into the cached bar set (matches how `/api/v1/spread/live` pages with
   a cursor). Steady-state cost drops to ~6 × 14,400 rows/minute.
3. Alternative: a rollup table maintained by the collector or a nightly job.

### P1-2 · Live trading signals on a public, unauthenticated port

The runbook's own precondition is now violated: RUNBOOK.md:147-148 says "The
scaffold port is public for the initial two-service test; make it private or
authenticated **before adding real signal data**" — commit `556cfc2` added the
real signal data, and `northflank.json` still declares port 9093
`"public": true` with no credentials. Anyone who discovers the URL can read
positioning intent. Fix: flip the port to private (or add platform basic
auth/SSO) in the same template change as P0-1 — one apply covers both.

### P1-3 · XAU-XAG live parameters contradict the walk-forward evidence

Walk-forward folds for XAU_USDT/SILVER_USDT (WALK_FORWARD.md:20-27) selected
**120/1.8, 120/1.8, 90/2.0**; the live config is **Lookback 60, EntryZ 2.0**
(`internal/signal/types.go:20`). 60/2.0 is the *in-sample* grid winner
(REPORT.md: 60 → 68.25 net vs 120 → 43.95) — exactly the kind of choice the
walk-forward layer was built to police (the other three pairs do match their
fold selections: XPT-XPD 30/2.2, XAG-XPT 90/2.2, OP-AVAX 90/2.4). Re-derive
XAU-XAG's parameters from the walk-forward table (or from the re-validation
in P0-2), and record the provenance of each pair's numbers next to `Configs`.

### P2-1 · Go signal diverges from the validated backtest on degenerate windows

Two behavioral differences between `internal/signal/calculate.go` and the
reference `backtest.py` loop:

1. **Sentinel-zero residuals.** `calculate.go:95-101`: when a window has
   `varB == 0` or `beta <= 0`, the code `continue`s, leaving `resid[i] = 0`
   (the zero value) and `betaAt[i] = 0`. A later z-window
   (`resid[lo : i+1]`, line 114) **includes that fake 0** in its mean/std —
   the guard on line 117 only checks the *current* bar. Python instead
   computes a real residual (beta `fillna(1.0).clip(0.05, 20.0)`,
   `backtest.py:204`). Rare on real data (needs L bars of exactly flat
   prices) but it silently corrupts z near such windows.
2. **Stale `prevZ` across skipped bars.** In Go, `zseries` contains only
   usable points and `prevZ` is updated every iteration
   (`calculate.go:131-152`), so an entry can compare across a gap. Python
   sets `prev_z = NaN` on a non-finite bar (`backtest.py:222`), which blocks
   entry on the next bar. After a data gap the live engine can enter one bar
   earlier than the backtest would have.

Fix: mirror the Python semantics — on an unusable window mark the residual
as NaN and exclude NaN entries from z-windows (or adopt the beta-clip
fallback so residuals are always defined); update `prevZ` to a "skip" marker
that forces `crossingBack = false` on the next point. Then add a
golden-path test that replays a fixture through both the Go engine and the
Python backtest and asserts identical event sequences.

### P2-2 · The core state machine has no Go tests

`internal/signal/signal_test.go` covers insufficient-data, constant ratio,
finite-ness of fields, and the Configs count — but **entry (crossing-back),
exit (zero-cross), and stop (±3.5) are never exercised in Go**. These are the
only lines in the repo that decide trading positions, and they were hand-
ported from Python. Add table-driven tests: a synthetic z path that crosses
+entry downward → SHORT_A_LONG_B; zero-cross → FLAT; spike past stop → FLAT;
z retreat inside the band without crossing back → no entry.

### P2-3 · Partial 4H bars are indistinguishable from complete ones

`FetchBars` includes the current, still-forming 4H bucket; the "close" is the
latest ask and `Signal.TS` is the bucket start. Consumers cannot tell whether
a bar is complete, and the final replayed z can move intra-bar. Consider
emitting a `bar_complete` flag (or only evaluating closed buckets) in the
response.

### P3 — smaller items

- **Stale docs after the pivot:** README.md:4 and scripts/test.sh:2 reference
  `binance-metals-docs/DEV_PLAN.md`, which does not exist (it's
  `docs/DEV_PLAN.md`); tools/spread-view/SPEC.md:416 still describes
  "XPT over COPPER" (the pair set is now XAU-XAG, XPT-XPD, XAG-XPT, OP-AVAX);
  scripts/test.sh:166 says "5th symbol" but T8 now adds a **7th** (6 base +
  XCUUSDT).
- **T9 label collision:** scripts/test.sh:70-83 calls the API-contention drill
  "T9", which the RUNBOOK/README reserve for the 24 h live pilot. Rename the
  drill (e.g. T10).
- **422 counted as an error:** `internal/spread/http.go:310-313` records
  "not enough data" (422) into `spread_errors_total`, polluting the error
  metric with an expected client-observable condition.
- **Orphaned COPPERUSDT rows:** the symbol was dropped from the collector, but
  the production DB keeps its rows until the 60-day retention ages them out;
  during the transition the sizing math in RUNBOOK.md:89-92 effectively covers
  7 symbols' rows. Harmless for queries (allow-lists exclude it), but worth a
  runbook sentence.
- **`allSymbols()` slice aliasing** (`cmd/signalengine/main.go:96-110`):
  `unique := out[:0]` then appending overwrites `out`'s elements in place.
  Correct today, fragile under refactoring — a plain second slice (6 items!)
  is clearer.
- **Walk-forward scoring nits:** `score()` treats zero drawdown as 1.0
  (`walk_forward.py:14`), inflating scores for lucky short windows;
  `segment_metrics` counts trades with `// 2` truncation when a segment ends
  mid-position (`walk_forward.py:37`).
- **No per-pair metrics on the signal engine:** `/metrics` exposes only
  request counters (`cmd/signalengine/main.go:138-146`). Without
  `signal_state{pair}` / `signal_z{pair}` gauges you cannot alert on state
  changes without scraping JSON.

### What is genuinely good

- **Decimal discipline end-to-end**: prices stay strings until SQL
  `::numeric(20,8)`; ratios cast to double only at the read boundary.
- **Cycle-aligned sampling** with fetch-skew vs exchange-time-skew correctly
  separated, and the whole-cycle drop on any-leg ban (IP-scoped limits).
- **Idempotency everywhere**: `ON CONFLICT DO NOTHING`, partition
  create-if-missing with a repair path on insert, `to_regclass` checks.
- **Shutdown correctness**: the "never flush with a cancelled context" trap
  is handled with a fresh final-flush context, and stop ordering is documented.
- **Honest research layer**: caveats sections call out in-sample bias,
  missing funding, and the venue mismatch; the anchored walk-forward harness
  itself (train-only selection, rolling state carried into test windows,
  OOS aggregation) is methodologically sound and unit-tested.
- **Testability culture**: deterministic fake with fault scenarios, fixture
  round-trip verification, contract tests with fake stores, everything
  runnable offline.

---

## Part 3 — Recommended order of work

1. **Template fix (P0-1 + P1-2)**: attach `API-KEYS` to both services in
   `northflank.json`, make 9093 private, apply once, verify both services
   healthy. Until then, do not deploy `main` — signal-engine will crash-loop.
2. **Re-validate on own data (P0-2 + P1-3)**: export 4H ask-close bars from
   `book_l1`, re-run `walk_forward.py` on them, re-pick all four pairs'
   parameters; document provenance beside `Configs`.
3. **Harden the engine (P1-1, P2-1, P2-2)**: incremental bar fetching,
   NaN-safe residual handling matching Python, and real state-machine tests
   including a Go-vs-Python golden replay.
4. **Cleanup sweep (P3)**: doc paths, T-labels, 422 metric, per-pair gauges.

The collector core is production-grade; the risk is concentrated in the
newest 10% — the signal engine's deployment wiring and the unproven bridge
from research (MEXC klines) to production (Binance L1).
