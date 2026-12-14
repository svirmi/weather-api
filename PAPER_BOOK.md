# Paper book (emulated fills, $50/trade, read-only — nothing executes)

Log an entry by pinging the assistant ("log the book"): fresh `/api/v1/signals`
are pulled, events appended, open tickets re-marked. 4H bars held for days —
gaps between checks lose nothing.

## Open tickets

(none — book is flat; next signal will open #3)

## Closed tickets

### #2 — XPT/XPD LONG XPT / SHORT XPD (live engine position, logged 2026-12-10) — CLOSED WIN
- Entry: z = −2.30 crossing back, beta 0.595, LONG 38 XPT @ 1,318.34 ($50.10) /
  SHORT 33 XPD @ 910.25 ($30.04), placeable lots.
- Exit: z ≥ 0 print between Dec 12–14 checks (exact crossing bar unobserved).
  Residual closed the full 0.0089 log: +$0.44 gross − ~$0.03 costs.
- Realized ≈ +$0.41 net (target was +$0.41). Held ~2–4 days.
- Post-exit state (Dec 14): z = +0.97 and rising; a +2.2 tag-and-turn would flip SHORT.

## Closed tickets

### #1 — XPT/XPD SHORT XPT / LONG XPD (emulated 2026-12-09) — CLOSED WIN
- Entry mark: z = 2.65 (≥ entry 2.2), beta 0.54. NOTE: front-ran the
  crossing-back confirmation (engine itself still FLAT awaiting the turn)
  and rested on ~12 valid z values (minimum history).
- SHORT 36 XPTUSDT @ 1,379.49 ($49.66) / LONG 29 XPDUSDT @ 944.64 ($27.39), placeable lots.
- Exit: z ≤ 0 print between Dec 9–10 checks (exact crossing bar unobserved —
  daily sampling vs 4H bars). Residual closed the full 0.0156 log.
- Realized ≈ +$0.70–0.75 net (target was +$0.75) vs stop risk −$0.28. Textbook exit.
