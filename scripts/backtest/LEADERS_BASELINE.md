# Leader baseline (pinned 2026-12-02, MEXC 4H, $50/trade, 0 fee + 2bps slip)

Live params from signal/strategy.py. Walk-forward 90d/30d. Gate v1: PASS iff 1.5 <= half-life bars <= 12 and resid/ratio >= 6.

| Pair | LB/Entry | Data window | Bars | In-sample net | Trades | MaxDD | OOS net | OOS DD | OOS trades | ADF(full) | HL(bars) | Resid/cost | Gate |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| XAU_USDT/SILVER_USDT | 60/2.0 | 2026-06-05->2026-12-02 | 1080 | 3.85 | 14 | -1.29 | 1.41 | -2.40 | 5 | -6.80 | 7.6 | 9.2 | PASS |
| XPT_USDT/XPD_USDT | 30/2.2 | 2026-06-05->2026-12-02 | 1080 | 4.08 | 9 | -2.56 | 0.57 | -1.79 | 4 | -9.96 | 3.8 | 9.7 | PASS |
| OP_USDT/AVAX_USDT | 90/2.4 | 2026-06-05->2026-12-02 | 1080 | 11.53 | 2 | -1.64 | 18.78 | -3.17 | 4 | -6.27 | 8.2 | 50.4 | PASS |

Pinned: re-run this script after engine/screen changes and diff the table.
