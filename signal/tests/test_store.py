"""Unit tests for incremental bar merging (no network or DB access)."""

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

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


class FakeCursor:
    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params):
        self.calls.append((sql, params))

    def fetchall(self):
        return [("X", 1.25)]


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return self._cursor


class BucketTests(unittest.TestCase):
    def test_bucket_windows_clip_partial_edges(self):
        lo = datetime(2026, 1, 1, 1, 30, tzinfo=timezone.utc)
        hi = datetime(2026, 1, 1, 9, 10, tzinfo=timezone.utc)
        got = list(store._bucket_windows(lo, hi))
        expected = [
            (
                datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
                lo,
                datetime(2026, 1, 1, 4, 0, tzinfo=timezone.utc),
            ),
            (
                datetime(2026, 1, 1, 4, 0, tzinfo=timezone.utc),
                datetime(2026, 1, 1, 4, 0, tzinfo=timezone.utc),
                datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc),
            ),
            (
                datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc),
                datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc),
                hi,
            ),
        ]
        self.assertEqual(got, expected)

    def test_bucket_windows_empty(self):
        ts = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(list(store._bucket_windows(ts, ts)), [])

    def test_last_asks_uses_one_bounded_lookup_per_bucket(self):
        lo = datetime(2026, 1, 1, 1, 30, tzinfo=timezone.utc)
        hi = datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc)
        cur = FakeCursor()
        conn = FakeConnection(cur)
        with mock.patch.object(store.psycopg, "connect", return_value=conn) as connect:
            rows = store._last_asks("dsn", lo, hi)

        self.assertEqual(connect.call_args.kwargs["options"], store.QUERY_OPTIONS)
        self.assertEqual(len(cur.calls), 2)
        self.assertIn("ORDER BY ts_sec DESC", cur.calls[0][0])
        self.assertNotIn("array_agg", cur.calls[0][0])
        self.assertEqual(
            cur.calls[0][1][1:],
            (lo, datetime(2026, 1, 1, 4, 0, tzinfo=timezone.utc)),
        )
        self.assertEqual(
            cur.calls[1][1][1:],
            (
                datetime(2026, 1, 1, 4, 0, tzinfo=timezone.utc),
                datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc),
            ),
        )
        self.assertEqual(
            rows,
            [
                (int(datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc).timestamp()), "X", 1.25),
                (int(datetime(2026, 1, 1, 4, 0, tzinfo=timezone.utc).timestamp()), "X", 1.25),
            ],
        )


if __name__ == "__main__":
    unittest.main()
