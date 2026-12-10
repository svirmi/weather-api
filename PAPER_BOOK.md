# Paper book (emulated fills, $50/trade, read-only — nothing executes)

Log an entry by pinging the assistant ("log the book"): fresh `/api/v1/signals`
are pulled, events appended, open tickets re-marked. 4H bars held for days —
gaps between checks lose nothing.

## Open tickets

### #2 — XPT/XPD LONG XPT / SHORT XPD (live engine position, logged 2026-12-10)
- Entry: z = −2.30 crossing back (≥ entry 2.2 in absolute value), beta 0.595,
  engine state LONG_A_SHORT_B, position +1, 79 bars. This is the engine's real
  holding, not an emulation.
- LONG 0.0379 XPTUSDT @ 1,318.34 ($50.00) / SHORT 0.0327 XPDUSDT @ 910.25 ($29.75)
  Placeable (integer lots, min 1): LONG 38 XPT ($50.10) / SHORT 33 XPD ($30.04).
- Plan: exit at z → 0 (target ≈ +$0.41 net on full close of the 0.0089-log residual),
  stop at z → −3.5 (≈ −$0.26 net). Costs 2bps + live taker fees.
- Status: OPEN. Next: re-mark on ping; close on z ≥ 0 print or z ≤ −3.5 print.

## Closed tickets

### #1 — XPT/XPD SHORT XPT / LONG XPD (emulated 2026-12-09) — CLOSED WIN
- Entry mark: z = 2.65 (≥ entry 2.2), beta 0.54. NOTE: front-ran the
  crossing-back confirmation (engine itself still FLAT awaiting the turn)
  and rested on ~12 valid z values (minimum history).
- SHORT 36 XPTUSDT @ 1,379.49 ($49.66) / LONG 29 XPDUSDT @ 944.64 ($27.39), placeable lots.
- Exit: z ≤ 0 print between Dec 9–10 checks (exact crossing bar unobserved —
  daily sampling vs 4H bars). Residual closed the full 0.0156 log.
- Realized ≈ +$0.70–0.75 net (target was +$0.75) vs stop risk −$0.28. Textbook exit.
