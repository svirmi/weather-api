#!/usr/bin/env bash
# Validate that true ratio extremes are consistent across nested history
# windows. Uses the uncached extremes endpoint so cache TTL cannot skew the
# comparison, then cross-checks each returned price against raw book_l1 rows.
set -uo pipefail

BASE="${RAWPROXY_URL:-https://p01--weather-api--cn5bkwlzyqr9.code.run}"
PAIR="${PAIR:-XAU-XAG}"
python3 - "$BASE" "$PAIR" <<'PY'
import json, sys, time, urllib.request, urllib.error

BASE, PAIR = sys.argv[1].rstrip("/"), sys.argv[2]
LEGS = {
    "XAU-XAG": ("XAUUSDT", "XAGUSDT"),
    "XPT-XPD": ("XPTUSDT", "XPDUSDT"),
    "XAG-XPT": ("XAGUSDT", "XPTUSDT"),
    "OP-AVAX": ("OPUSDT", "AVAXUSDT"),
}
WINDOWS = {"1h": 3600, "8h": 8 * 3600, "1d": 86400, "7d": 7 * 86400, "45d": 45 * 86400}
ORDER = ["1h", "8h", "1d", "7d", "45d"]

if PAIR not in LEGS:
    print("FAIL: unknown pair", PAIR)
    sys.exit(1)
leg_a, leg_b = LEGS[PAIR]

def get(path, retries=4):
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(BASE + path, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt + 1 < retries:
                time.sleep(1)
                continue
            raise
        except Exception:
            if attempt + 1 == retries:
                raise
            time.sleep(1)

responses = []
starts = []
for range_id in ORDER:
    starts.append(int(time.time()))
    path = (f"/api/v1/spread/extremes/fresh?pair={PAIR}&range={range_id}")
    try:
        responses.append((range_id, get(path)))
    except Exception as e:
        print(f"FAIL: {range_id}: {e}")
        sys.exit(1)
    time.sleep(0.6)  # respect the fresh endpoint's 2 req/s limit

if max(starts) - min(starts) > 10:
    print(f"WARN: request start spread {max(starts)-min(starts)}s; windows are not perfectly aligned")

ok = True
prev = None
for (range_id, r), started in zip(responses, starts):
    if "error" in r:
        print(f"FAIL: {range_id}: {r['error']}")
        ok = False
        continue
    lo = started - WINDOWS[range_id]
    hi = started + 2
    for key in ("min", "max"):
        p = r[key]
        if not (lo <= p["ts"] < hi):
            print(f"FAIL: {range_id} {key}: ts {p['ts']} outside [{lo},{hi})")
            ok = False
        ratio = p["price_a"] / p["price_b"]
        if abs(ratio - p["ratio"]) > 1e-9:
            print(f"FAIL: {range_id} {key}: ratio {p['ratio']} != {ratio}")
            ok = False
    if prev is not None:
        pl, pm = prev[1]["min"], prev[1]["max"]
        if (r["min"]["ratio"] > pl["ratio"] or r["max"]["ratio"] < pm["ratio"]
                or r["range_pct"] < prev[1]["range_pct"] - 1e-9
                or r["points"] < prev[1]["points"]):
            print(f"FAIL: {range_id} drifted vs {prev[0]}")
            ok = False
    prev = (range_id, r)
    print(f"{range_id:<4} points={r['points']:<8} min={r['min']['ratio']:.6f}@{r['min']['ts']} "
          f"max={r['max']['ratio']:.6f}@{r['max']['ts']} range={r['range_pct']:.4f}%")

# Cross-check each extreme against raw rows.
for range_id, r in responses:
    for key in ("min", "max"):
        p = r[key]
        for leg, wanted in ((leg_a, p["price_a"]), (leg_b, p["price_b"])):
            path = (f"/api/v1/rows?symbol={leg}&from={p['ts']-2}&to={p['ts']+3}"
                    "&order=asc&limit=10")
            try:
                rows = get(path)["rows"]
            except Exception as e:
                print(f"FAIL: {range_id} {key} raw {leg}: {e}")
                ok = False
                continue
            match = next((row for row in rows if row["ts"] == p["ts"]), None)
            if match is None or abs(match["ask"] - wanted) > 1e-6:
                print(f"FAIL: {range_id} {key} {leg}: raw ask mismatch ({match})")
                ok = False
            time.sleep(0.05)

print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
PY
