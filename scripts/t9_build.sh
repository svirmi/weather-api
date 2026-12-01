#!/usr/bin/env bash
# T9 for a deployed build. Pass the build's start epoch seconds and, optionally,
# an end epoch (default: now). Both are seconds since the Unix epoch.
#
# The read API caps /api/v1/stats windows at 24h (MaxWindow in types.go), so the
# window is split into <=23h chunks and aggregated. Without this, a check run
# just after build+24h gets HTTP 400 — which is how the previous T9 failed.
#
# Usage:
#   ./scripts/t9_build.sh <build-start-epoch>            # current build, up to now
#   ./scripts/t9_build.sh <build-start-epoch> <end-epoch> # fixed/finished window
#   RAWPROXY_URL=http://127.0.0.1:9090 ./scripts/t9_build.sh <start>
set -uo pipefail

BASE="${RAWPROXY_URL:-https://p01--weather-api--cn5bkwlzyqr9.code.run}"
START="${1:?build start epoch required}"
END="${2:-$(date +%s)}"

BASE="$BASE" START="$START" END="$END" python3 - <<'PY'
import json, os, re, time, urllib.request

base = os.environ["BASE"].rstrip("/")
start, end = int(os.environ["START"]) + 1, int(os.environ["END"])
if end <= start:
    raise SystemExit("FAIL: end must be greater than build start")
CHUNK = 23 * 3600  # leave margin under the API's exact 24h MaxWindow

def get(url, timeout=60):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()

agg, future, partitions, aged = {}, None, None, []
a, chunks = start, 0
while a < end:
    b = min(a + CHUNK, end)
    d = json.loads(get(f"{base}/api/v1/stats?from={a}&to={b}"))
    chunks += 1
    for s in d["symbols"]:
        x = agg.setdefault(s["symbol"], {"rows": 0, "dup": 0, "good": 0.0,
                                         "maxgap": 0, "first": None, "last": None})
        rows = s["rows"]
        x["rows"] += rows
        x["dup"] += s["duplicates"]
        x["good"] += s["bid_lt_ask_ratio"] * rows
        x["maxgap"] = max(x["maxgap"], s["max_gap_sec"])
        for key, source in (("first", "first_ts"), ("last", "last_ts")):
            v = s.get(source)
            if v:
                x[key] = v if x[key] is None else (min(x[key], v) if key == "first" else max(x[key], v))
    future = d.get("future_ok", future)
    partitions = d.get("future_partitions", partitions)
    aged = d.get("aged_partitions", aged)
    a = b
    if a < end:
        time.sleep(1.2)  # /api/v1/stats is limited to 1 req/s (burst 2)

metrics = get(f"{base}/metrics", timeout=10).decode()
def metric(name):
    m = re.search(rf"^{re.escape(name)}(?:[^\s]*)\s+([0-9.eE+-]+)$", metrics, re.M)
    return float(m.group(1)) if m else -1

now = int(time.time())
historical = end < now - 300
dropped = metric("dropped_ticks_total")
skew = metric("cycle_fetch_skew_ms")
bans = metric("api_bans_total")
window = end - start
fmt = lambda t: time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t)) if t else "-"

print(f"build_start={start-1} end={end} window_sec={window} stats_chunks={chunks}")
if historical:
    # Counters are process-lifetime. After a redeploy they describe a different
    # process, so they cannot verify drops/bans for a finished historical window.
    print(f"dropped_ticks_total=n/a (historical window; /metrics is current process only)")
    print(f"cycle_fetch_skew_ms={skew:g} api_bans_total={bans:g} (current process, informational)")
else:
    print(f"dropped_ticks_total={dropped:g} cycle_fetch_skew_ms={skew:g} api_bans_total={bans:g}")

ok = (historical or dropped == 0) and bool(future) and not aged
print("symbol          rows   coverage%  dup  bid<ask  maxgap   first..last (UTC)")
for sym, x in sorted(agg.items()):
    cov = 100 * x["rows"] / window
    ratio = x["good"] / x["rows"] if x["rows"] else 0.0
    print(f"{sym:<12} {x['rows']:>7} {cov:>10.4f} {x['dup']:>4} "
          f"{ratio:>8.4f} {x['maxgap']:>6}   {fmt(x['first'])}..{fmt(x['last'])}")
    ok = ok and cov >= 99.5 and x["dup"] == 0 and ratio >= 0.99
print(f"partitions: future={partitions} ok={future} aged={aged}")
if historical:
    print("note: drop/ban acceptance could not be verified for a finished window; DB checks only")
print("RESULT:", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
PY
