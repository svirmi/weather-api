# Paper book (emulated fills, $50/trade, read-only — nothing executes)

Log an entry by pinging the assistant ("log the book"): fresh `/api/v1/signals`
are pulled, events appended, open tickets re-marked. 4H bars held for days —
gaps between checks lose nothing.

## Open tickets

### #3 — OP/APT SHORT OP / LONG APT (live engine position, entry bar 00:00 UTC close 04:00, logged 2026-12-23)
- Entry: z = +2.95 (Tue 20:00 bar) → +2.03 (00:00 bar), crossing back down while
  ≥ entry 2.0, beta 0.694, engine state SHORT_A_LONG_B, position −1.
- SHORT 806.6 OPUSDT @ 0.06199 ($50.00) / LONG 101.8 APTUSDT @ 0.341 ($34.71),
  placeable (step 0.1, min 0.1). Actual beta 0.694.
- ⚠ GUARD-BLOCKED ENTRY: tstat at the 00:00 entry bar was −0.71, above the −1.0
  turbulence guard — the guard was designed to suppress this fresh entry. It shows
  as a position because the guard is only checked when the entry is the newest bar
  (`prevPos == 0`); on the next bar the replay already holds the position, so the
  check is skipped (same logic in the Go engine `internal/signal/calculate.go`).
  Logged to trace what the guard was trying to block.
- Plan: exit at z → 0 (exit_z 0), stop at z → 3.5. Costs 2bps + live taker fees.
- Status: OPEN. Mark 16:55 UTC: live 0.06310 / 0.34370, ratio +0.99% vs entry,
  mark ≈ −$0.62 pre-cost, live-implied z ≈ +1.8. Current bar: corr 0.721,
  HL 25.4 bars, tstat −0.35 (still above the guard bar). Next bar close 20:00 UTC.

### #4 — XPT/XPD SHORT XPT / LONG XPD (live engine position, entry bar 12:00 UTC close 16:00, logged 2026-12-23)
- Entry: z = +2.73 (08:00 bar) → +2.24 (12:00 bar), crossing back down while
  ≥ entry 2.2, beta 0.461, engine state SHORT_A_LONG_B, position −1.
- SHORT 0.038 XPTUSDT @ 1,332.46 ($50.63) / LONG 0.025 XPDUSDT @ 915.97 ($22.90),
  placeable (step 0.001): SHORT 38 XPT / LONG 25 XPD. Actual beta 0.452.
- Guard: tstat −2.59 (below −1.0 bar; allowed). Entry stats: corr 0.846,
  HL 0.97 bars.
- Plan: exit at z → 0 (exit_z 0), stop at z → 3.5. Costs 2bps + live taker fees.
- Status: OPEN. Mark 16:55 UTC: live 1,342.90 / 923.56, ratio −0.05% vs entry,
  mark ≈ −$0.21 pre-cost, live-implied z ≈ +3.0 (approaching stop 3.5).
  Next bar close 20:00 UTC.

## Closed tickets

### #2 — XPT/XPD LONG XPT / SHORT XPD (live engine position, logged 2026-12-10) — CLOSED WIN
- Entry: z = −2.30 crossing back, beta 0.595, LONG 38 XPT @ 1,318.34 ($50.10) /
  SHORT 33 XPD @ 910.25 ($30.04), placeable lots.
- Exit: z ≥ 0 print between Dec 12–14 checks (exact crossing bar unobserved).
  Residual closed the full 0.0089 log: +$0.44 gross − ~$0.03 costs.
- Realized ≈ +$0.41 net (target was +$0.41). Held ~2–4 days.
- Post-exit state (Dec 14): z = +0.97 and rising; a +2.2 tag-and-turn would flip SHORT.

### #1 — XPT/XPD SHORT XPT / LONG XPD (emulated 2026-12-09) — CLOSED WIN
- Entry mark: z = 2.65 (≥ entry 2.2), beta 0.54. NOTE: front-ran the
  crossing-back confirmation (engine itself still FLAT awaiting the turn)
  and rested on ~12 valid z values (minimum history).
- SHORT 36 XPTUSDT @ 1,379.49 ($49.66) / LONG 29 XPDUSDT @ 944.64 ($27.39), placeable lots.
- Exit: z ≤ 0 print between Dec 9–10 checks (exact crossing bar unobserved —
  daily sampling vs 4H bars). Residual closed the full 0.0156 log.
- Realized ≈ +$0.70–0.75 net (target was +$0.75) vs stop risk −$0.28. Textbook exit.
