"""Batch-screen OP/AVAX-like alt-L1/L2 pairs (reuses batch_screen harness + gate)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest
import batch_screen

PAIRS = [
    ("OP_USDT", "ARB_USDT"),
    ("OP_USDT", "NEAR_USDT"),
    ("OP_USDT", "APT_USDT"),
    ("OP_USDT", "SOL_USDT"),
    ("ARB_USDT", "AVAX_USDT"),
    ("ARB_USDT", "NEAR_USDT"),
    ("ARB_USDT", "APT_USDT"),
    ("ARB_USDT", "SOL_USDT"),
    ("AVAX_USDT", "NEAR_USDT"),
    ("AVAX_USDT", "APT_USDT"),
    ("AVAX_USDT", "SOL_USDT"),
    ("NEAR_USDT", "APT_USDT"),
    ("NEAR_USDT", "SOL_USDT"),
    ("APT_USDT", "SOL_USDT"),
]


def prefetch():
    for a, b in PAIRS:
        for s in (a, b):
            path = os.path.join(batch_screen.CACHE, f"{s}_{batch_screen.DAYS}.csv")
            if not os.path.exists(path):
                print(f"fetching {s} ...", flush=True)
                backtest.fetch_mexc_4h_klines(s, days_back=batch_screen.DAYS).to_csv(path)


if __name__ == "__main__":
    prefetch()
    batch_screen.main(PAIRS)
