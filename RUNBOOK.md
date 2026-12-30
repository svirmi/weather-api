# Runbook — metals L1 collector v1.0

## Normal operation

```
docker compose up -d --build
curl http://127.0.0.1:9090/healthz
curl http://127.0.0.1:9090/metrics
docker compose logs -f collector
```

`bootstrap` runs migrations, ensures partitions, then starts the pipeline.
Calling the binary with no subcommand defaults to `run`, which also migrates,
so platforms that launch the image with no arguments still self-initialise.
The container is distroless: no shell, no curl. All probes use the binary.

Port 9090 is published on all host interfaces (`"9090:9090"`) and the
Northflank port is currently **public with no credentials**. It now serves the
whole `/api/v1/*` read-only data surface, not just non-sensitive counters —
treat the public URL as an open data source. Northflank terminates TLS at the
edge and routes plain HTTP to container port 9090, so the public URL is
`https://<generated-host>/metrics` — do **not** append `:9090` to it. Before
exposing this widely, either make the port private or enable platform
basic-auth/SSO on it.

## Verification

```
docker compose exec -T collector /collector verify --window-sec=180 --fixtures
docker compose exec -T collector /collector report --window-sec=180
```

`--fixtures` is only valid when the collector points at the built-in `fake`.
`--pause-sec` excludes known IP-ban pause intervals from the coverage denominator.
`verify` exits non-zero on any failed check.

## Test matrix

```
./scripts/test.sh                             # full 180 s windows
VERIFY_WINDOW_SEC=60 CHECK_WINDOW_SEC=30 DB_OUTAGE_SEC=45 ./scripts/test.sh
```

T1–T8 must be green before a live pilot. The driver tears down with `down -v`.

## Adding a symbol

Set `SYMBOLS` on both the collector and (in tests) the fake, then recreate.
No DDL is needed: partition names are per day, not per symbol. Check that
`weight_budget_per_min` stays below the `exchangeInfo` `REQUEST_WEIGHT` limit
(16 symbols is the hard startup cap).

Removing a symbol leaves orphan rows. Wipe the volume:

```
docker compose down -v && docker compose up -d --build
```

## DB outage

Rows accumulate in the bounded in-memory ring (`BUFFER_MAX_MINUTES`, default
10 min). Watch `buffer_rows` and `dropped_ticks_total`. When PostgreSQL
returns, the next flush drains the ring. If `dropped_ticks_total > 0`,
the pilot has failed its acceptance criterion. There is no disk spill in v1.0.

## IP bans (429 / 418)

A ban pauses **all** symbols for `Retry-After` seconds; `api_bans_total`
increments. Do not retry individual symbols — the limit is IP-scoped. No
backfill is performed for paused seconds. Confirm a dedicated egress IP
before the live pilot; this is the highest residual risk.

## Skew interpretation

Two distinct metrics are exported:

- `cycle_fetch_skew_ms` — spread of the concurrent GET completion times.
  This is the evidence that legs were sampled together; `verify` check 8
  enforces `SKEW_MAX_MS` (default 250 ms) against this metric.
- `cycle_skew_ms` — `max(exch_time) - min(exch_time)` from the payload.
  This is **informational**. Thin instruments such as XPTUSDT carry a stale
  transaction time (observed ~75 s behind wall clock) even when all legs were
  fetched in the same cycle.

## Ingest staleness gate

The coordinator compares each leg's exchange timestamp against the cycle
boundary. Legs drifting more than 250 ms increment `stale_ticks_total` (always
on, observe-only). Rows are **dropped at ingest only when `SKEW_MAX_MS` is
positive** (default `0` = observe without dropping). Do not enable enforcement
with a sub-second value on this symbol set: XPT/XPD exceed 250 ms on ~44% of
cycles and even XAU on ~13%, so a 250 ms drop threshold would destroy T9
coverage. Calibrate from `stale_ticks_total` first, then set a seconds-scale
value if the downstream joins actually need it.

## Retention

`retention --once` or the hourly partition manager drops partitions whose
entire UTC day ends before `now - RETENTION_DAYS`, and creates
`PARTITION_AHEAD_DAYS` future partitions. Today's partition is never dropped.
Production collects seven symbols (`XAUUSDT`/`XAGUSDT` delisted 2026-12-16)
with `RETENTION_DAYS=60` (~36 M rows); monitor `pg_total_relation_size('book_l1')`
against the addon's 6 GB cap and drop to 45 if it approaches ~5 GB.

## Graceful shutdown

`docker compose stop collector` sends SIGTERM. The collector stops intake,
waits for in-flight HTTP, flushes with a **fresh** 10 s context, then closes
ops and the pool. `stop_grace_period: 30s` covers the worst case.
`docker compose kill -s SIGKILL collector` loses at most one flush window
(≤2 s) but must not create duplicates (PK on `ts_sec, symbol`).

## Remote deployment (Northflank)

Northflank does not run `docker compose`; `northflank.json` is a GitOps
template describing the remote pilot:

1. A project (`weather api`, `europe-west`) and a PostgreSQL 16 addon (`pg-1`,
   TLS enabled, 6 GB storage).
2. A secret group `API-KEYS` that maps the addon's `POSTGRES_URI` to `DB_DSN`.
   Its `restricted: false` setting makes it inherited by **all** services and
   jobs in the project, so no service-level secret link is required — adding a
   manual UI attachment is redundant and can be wiped by a template apply.
   Credentials live only in Northflank — never in this repository.
3. A combined service (`weather-api`) built from this repo on `main`, public
   HTTP port 9090, 1 instance, **CI disabled**, build cache disabled.
4. A second combined service (`signal-engine`) built from the same repo on
   `main`, using `/Dockerfile.signal` (now a Python image), public HTTP port
   9093, 1 instance, **CI disabled**.

One-time setup: create a template linked to this repository/branch `main` with
path `/northflank.json`. GitOps is linked, but **template autorun is disabled**
(`options.autorun: false`) and **service CI is disabled** (`disabledCI: true`,
`ciIgnoreFlagsEnabled: true`). Pushes to `main` do not rebuild or redeploy the
pilot. To ship a change, trigger a build manually from the service menu, then
deploy that build (confirm in the UI whether a manual build on a combined
service deploys automatically). The collector's `run` subcommand self-migrates
a fresh addon database automatically.

The commit that switches `autorun` off may itself be the last automatic template
run, so expect one final restart when you apply this change. Make template
changes in one place only: GitOps is bidirectional and UI edits are committed
back to `main`.

If you no longer want a template, disable GitOps in Northflank **before**
deleting `northflank.json`.

The binary defaults to the `run` subcommand, which now self-migrates, so no
platform command override is needed. `DATABASE_URL` is accepted as an alias
for `DB_DSN` if a platform injects that name instead.

## Second service scaffold (`signal-engine`)

The `signal/` Python package plus `Dockerfile.signal` build the signal engine
on port 9093 with `/healthz`, `/metrics`, `/api/v1/info`, `/api/v1/signals` and
`/api/v1/cointegration`. It reads `book_l1` with a read-only connection,
resamples to 4H ask closes, and emits the current state for all four configured
pairs (XPT/XPD, OP/AVAX, OP/APT, OP/NEAR) using the shared Python strategy. It
writes nothing and places no orders. Signals and diagnostics are cached 60 s.
Bar fetches are incremental: a full 35-day scan runs once on cold start, then
each refresh re-scans only the 8-hour overlap window plus new rows and merges
by bucket (≈86k rows vs ≈18M). Only completed 4H buckets are used — the
forming bucket is excluded so signals cannot flicker on partial data. A
background loop refreshes the snapshot every 60 s without holding the serving
lock; responses carry explicit `stale` and `data_as_of` fields so a consumer
can refuse to trade on a stale snapshot. On refresh failure the previous
snapshot is served stale and counted, instead of failing every request.
The residual turbulence score is exposed as `resid_tstat` (with `adf_stat`
kept as a deprecated alias); it is a tuned heuristic, not a stationarity
test, and no `stationary` flag is emitted. The guard is evaluated on every
fresh entry bar during replay: a suppressed entry stays flat and is
re-checked on the next bar, so it cannot reappear without passing the guard.
Held positions and exits are never blocked.
`Dockerfile.signal` is a **drop-in replacement**: the Northflank path stays
`/Dockerfile.signal`; the old Go implementation in `cmd/signalengine` and
`internal/signal` is retained only as rollback.

`northflank.json` defines it as a second `CombinedService` using
`/Dockerfile.signal`; the collector still uses `/Dockerfile` and is unchanged.
The port remains public for now by explicit decision; treat the signal URL as
sensitive and make it private/authenticated before exposing it widely. Expected
public URL pattern: `https://p01--signal-engine--<project-id>.code.run/healthz`.

Because `autorun` and `disabledCI` are both false, apply the template manually,
then build and deploy both services manually from the Northflank UI. Applying
the template will also restart the collector and reset the T9 baseline.

## Live pilot (T9)

```
docker compose down -v
docker compose up -d --build
# after 24 h:
docker compose exec -T collector /collector verify --window-sec=86400
docker compose exec -T collector /collector report --window-sec=86400
```

Acceptance: ≥99.5 % coverage per symbol-day and `dropped_ticks_total = 0`.
Optional agreement test: a second collector writing to a **separate** DB for
a fixed 1 h window, agreement ≥99 % (two writers into one table would collide
on the primary key).

## Dev data proxy (`/api/v1/*`)

The read-only data proxy is mounted on the collector's existing ops server, so
it needs no second service, image, port, URL or secret. It is available at the
same public URL as `/healthz` and `/metrics`, for example:

- `/api/v1/rows?symbol=XAUUSDT&from=…&to=…&order=asc&limit=5000` — raw rows;
  when a full page is returned, feed the response's `next_cursor` into the next
  request's `cursor=` parameter to page without slicing time windows.
- `/api/v1/stats?from=…&to=…` — one shot with per-symbol row counts, first/last
  ts, max gap, duplicates, `bid<ask` ratio and partition state. This covers all
  DB-backed T9 checks without pulling ~235 k rows locally.
- `/api/v1/sessions`.

The pair-spread API used by `tools/spread-view/index.html` is also mounted on
the same server: `/api/v1/spread?pair=XPT-XPD&range=1d` and
`/api/v1/spread/live?pair=XPT-XPD&after=<ts>`. Extremes (min/max ask/ask ratio
with both ask prices, ask basis, earliest-`ts_sec` tie-break) are at
`/api/v1/spread/extremes?pair=XPT-XPD&range=1d`; periods are the same chart
presets. The dashboard now uses the uncached
`/api/v1/spread/extremes/fresh?...` for its markers and per-pair cells so they
never lag a new raw extreme; it is limited to 2 req/s (burst 4) and retries on
429. The cached `/api/v1/spread/extremes?...` remains available on the general
20 req/s limit. Open the page directly — it defaults to the deployed public
URL, or override with `?api=<base-url>`.
The same page is now a compact dashboard: four pair columns (numerator above
denominator: XPT/XPD, OP/AVAX, OP/APT, OP/NEAR) built from `/api/v1/rows`,
each carrying its own true min/max extremes, range % and gap from
`/api/v1/spread/extremes`; a fifth column holds the 1 h health strip from
`/api/v1/stats` (refreshed every 60 s to respect the rate limit). Chart markers
use the active pair's extremes.
Session windows are no longer shown in the UI, though `/api/v1/sessions`
remains available. The page is embedded in the collector binary and served at
`/chart` on the same public endpoint, so there is no separate static host and
no need for the `?api=` override there.

`/api/v1/signals` returns `as_of`, the six symbols used by the four signal
pairs, and one signal per pair with `state` (`FLAT`, `LONG_A_SHORT_B`,
`SHORT_A_LONG_B`), `position`, latest 4H-bar UTC `ts`, `z`, `hedge_beta`, both
ask prices, `notional_a`/`notional_b` sized at the $50-per-trade standard
(`notional_b = 50 × beta`), thresholds, and a reason when flat. Per-pair
lookbacks/entries are fixed from the screen: 30/2.2, 90/2.4, 30/2.0 and 90/2.0
(4H bars). With less than two full lookback windows, the state is `FLAT` with
reason `insufficient data`.

`/api/v1/cointegration?pair=XPT-XPD` (omit `pair` for all) exposes realtime
diagnostics from the same cached bars: hedge beta/alpha, correlation, residual,
z-score, AR(1), half-life in 4H bars, a simplified ADF statistic and a
stationary flag. For a proper offline study, export 4H ask bars from `book_l1`
using the COPY query in `scripts/backtest/cointegration_research.py`, then run
that script to write `COINTEGRATION_RESEARCH.md`. The realtime ADF is a
simplified approximation; the offline script is the research reference.

API-specific counters are mirrored into `/metrics` and are also exposed at
`/api/v1/rawproxy-metrics` and `/api/v1/spread-metrics` (including
`spread_last_query_ms`). The data APIs use their own `pgxpool` with
`MaxConns=2` so public queries cannot starve the writer's pool.

The endpoints are unauthenticated and only issue the read-only SQL above, but
they are public — treat them as an open data source. An in-process token bucket
limits general API traffic to 20 req/s (burst 40) and `/api/v1/stats` to 1 req/s
(burst 2). This is a mitigation, **not** authentication: all clients behind the
ingress share the bucket, and a determined caller can still reach the data.

## Ratio consistency check

`scripts/check_ratio_consistency.sh` verifies that true extremes do not drift
between nested history windows: for each preset it compares min/max/range/point
counts, checks each timestamp against the window, confirms `ratio = price_a /
price_b`, and cross-checks both asks against raw `/api/v1/rows` records. It uses
the uncached `/fresh` endpoint and prints `PASS`/`FAIL`.

## Local daily report

`cmd/analyze` turns the proxy endpoints into a compact JSON report: per-symbol
coverage/gaps/duplicates from `/stats`, plus paged spread statistics (mean,
median, p95, min/max and basis points) for one symbol.

```
go run ./cmd/analyze --days=1 --symbol=XAUUSDT
RAWPROXY_URL=http://127.0.0.1:9090 go run ./cmd/analyze --days=7
```

It defaults to the deployed public URL and streams pages, so a 24 h run needs
only ~18 requests instead of downloading the whole table at once.

## Known limitations

RPI orders are invisible in `bookTicker`; `"volume at L1"` means resting
`bidQty`/`askQty`, not traded volume. No mark/index/funding, no historical
backfill, no alerting stack, no disk spill. The backfill archive is
CC BY-NC-SA 4.0 — commercial use needs a separate written Binance agreement.
