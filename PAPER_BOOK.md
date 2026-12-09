# Paper book (emulated fills, $50/trade, read-only — nothing executes)

Log an entry by pinging the assistant ("log the book"): fresh `/api/v1/signals`
are pulled, events appended, open tickets re-marked. 4H bars held for days —
gaps between checks lose nothing.

## Open tickets

### #1 — XPT/XPD SHORT XPT / LONG XPD (emulated 2026-12-09)
- Entry mark: z = 2.65 (≥ entry 2.2), beta 0.54. NOTE: front-ran the
  crossing-back confirmation (engine itself still FLAT awaiting the turn)
  and rests on ~12 valid z values (minimum history).
- SHORT 0.0362 XPTUSDT @ 1,379.49 ($50.00) / LONG 0.0285 XPDUSDT @ 944.64 ($26.93)
  Placeable (integer lots, min 1): SHORT 36 XPT ($49.66) / LONG 29 XPD ($27.39).
- Plan: exit at z → 0 (target ≈ +$0.75 net), stop at z → 3.5 (≈ −$0.28 net).
  Costs 2bps (~$0.03) + live taker fees.
- Status: OPEN. Next: re-mark on ping; close on z ≤ 0 print or z ≥ 3.5 print.

## Closed tickets

(none yet)
