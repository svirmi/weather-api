"""Unit tests for incremental bar merging (no network or DB access)."""

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from signal import store


def frame(rows):
    df = pd.DataFrame(rows, columns=["ts", "ask"]).astype({"ts": "int64"})
    return df.set_index("ts").sort_index()


class MergeTests(unittest.TestCase):
    def test_overwrite_and_trim(self):
        cached = {"X": frame([(1000, 1.0), (2000, 2.0), (3000, 3.0)])}
        delta = {"X": frame([(3000, 30.0), (4000, 4.0)])}
        out = store.merge_bars(cached, delta, datetime.fromtimestamp(1000, timezone.utc))
        self.assertEqual(list(out["X"].index), [1000, 2000, 3000, 4000])
        self.assertEqual(out["X"].loc[3000, "ask"], 30.0)

        out = store.merge_bars(
            {"X": out["X"]}, {}, datetime.fromtimestamp(3000, timezone.utc)
        )
        self.assertEqual(list(out["X"].index), [3000, 4000])

    def test_empty_delta_keeps_cache(self):
        cached = {"X": frame([(1000, 1.0)])}
        out = store.merge_bars(cached, {}, datetime.fromtimestamp(0, timezone.utc))
        self.assertEqual(list(out["X"].index), [1000])


if __name__ == "__main__":
    unittest.main()
