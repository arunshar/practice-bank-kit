"""Tests for h042. The SQL text runs in SQLite."""
import random
import re
import sqlite3
import unittest
from datetime import datetime, timedelta

from solution import (
    page_dwell_basic_sql,
    page_dwell_capped_sql,
    page_dwell_rows,
    page_dwell_sql,
    page_dwell_with_last_sql,
    page_summary_sql,
)

SCHEMA = """
CREATE TABLE page_events (
    session_id TEXT NOT NULL,
    user_id    TEXT NOT NULL,
    page_id    TEXT NOT NULL,
    event_time TEXT NOT NULL,
    UNIQUE (session_id, event_time)
)
"""
COLUMNS = ["session_id", "user_id", "page_id", "event_time", "dwell_seconds"]

EXAMPLE_1 = [
    ("s1", "u1", "search", "2026-09-01 10:00:30"),
    ("s2", "u2", "home", "2026-09-01 10:00:10"),
    ("s1", "u1", "home", "2026-09-01 10:00:00"),
    ("s3", "u1", "home", "2026-09-01 12:00:00"),
    ("s1", "u1", "listing", "2026-09-01 10:02:00"),
    ("s2", "u2", "listing", "2026-09-01 10:00:15"),
]
ANSWER_1 = [
    ("s1", "u1", "home", "2026-09-01 10:00:00", 30),
    ("s1", "u1", "search", "2026-09-01 10:00:30", 90),
    ("s2", "u2", "home", "2026-09-01 10:00:10", 5),
]


def run(sql, events, params=None):
    """Load the events, run the query, and return (column names, rows)."""
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(SCHEMA)
        connection.executemany("INSERT INTO page_events VALUES (?, ?, ?, ?)", events)
        cursor = connection.execute(sql, params or {})
        return [c[0] for c in cursor.description], cursor.fetchall()
    finally:
        connection.close()


def seconds_of(text):
    return int((datetime.fromisoformat(text) - datetime(2000, 1, 1)).total_seconds())


def brute_force(events, keep_last=False):
    """For each event, scan the whole log for the closest later event."""
    rows = []
    for session, user, page, time in events:
        gaps = [
            seconds_of(t) - seconds_of(time)
            for s, _, _, t in events
            if s == session and t > time
        ]
        if gaps or keep_last:
            rows.append((session, user, page, time, min(gaps) if gaps else None))
    return sorted(rows, key=lambda r: (r[0], r[3]))


def random_log(rng):
    """A shuffled log. The times are unique in a session but not across sessions."""
    start = datetime(2026, 8, 31, 23, 59, 30)
    events = []
    for number in range(rng.randint(0, 5)):
        offsets = rng.sample(range(90), rng.randint(1, 8))
        for offset in offsets:
            time = (start + timedelta(seconds=offset)).strftime("%Y-%m-%d %H:%M:%S")
            events.append((f"s{number}", rng.choice("uv"), rng.choice("abc"), time))
    rng.shuffle(events)
    return events


class BaseCases:
    """Cases that every form of the base question must pass."""

    def answer(self, events):
        raise NotImplementedError

    def test_example_1(self):
        self.assertEqual(self.answer(EXAMPLE_1), ANSWER_1)

    def test_example_2_midnight_and_repeated_page(self):
        events = [
            ("s9", "u1", "home", "2026-08-31 23:59:50"),
            ("s9", "u1", "home", "2026-09-01 00:00:05"),
            ("s9", "u1", "help", "2026-09-01 00:00:25"),
        ]
        self.assertEqual([r[2:] for r in self.answer(events)], [
            ("home", "2026-08-31 23:59:50", 15),
            ("home", "2026-09-01 00:00:05", 20),
        ])

    def test_empty_log(self):
        self.assertEqual(self.answer([]), [])

    def test_only_single_event_sessions(self):
        events = [("s1", "u1", "home", "2026-09-01 10:00:00"),
                  ("s2", "u1", "home", "2026-09-01 10:00:01")]
        self.assertEqual(self.answer(events), [])

    def test_same_user_and_same_times_in_two_sessions(self):
        events = [("s1", "u1", "a", "2026-09-01 10:00:00"),
                  ("s2", "u1", "b", "2026-09-01 10:00:00"),
                  ("s2", "u1", "c", "2026-09-01 10:00:03"),
                  ("s1", "u1", "d", "2026-09-01 10:00:07")]
        self.assertEqual(self.answer(events), [
            ("s1", "u1", "a", "2026-09-01 10:00:00", 7),
            ("s2", "u1", "b", "2026-09-01 10:00:00", 3),
        ])

    def test_user_changes_inside_a_session(self):
        events = [("s1", "guest", "home", "2026-09-01 10:00:00"),
                  ("s1", "u7", "login", "2026-09-01 10:00:04"),
                  ("s1", "u7", "home", "2026-09-01 10:00:10")]
        self.assertEqual(self.answer(events), [
            ("s1", "guest", "home", "2026-09-01 10:00:00", 4),
            ("s1", "u7", "login", "2026-09-01 10:00:04", 6),
        ])

    def test_long_and_short_gaps(self):
        events = [("s1", "u1", "a", "2028-02-28 12:00:00"),
                  ("s1", "u1", "b", "2028-03-01 12:00:00"),
                  ("s1", "u1", "c", "2028-03-01 12:00:01")]
        # 2028 is a leap year, so the first gap is two days.
        self.assertEqual([r[4] for r in self.answer(events)], [172800, 1])

    def test_ids_compare_as_text(self):
        # "10" comes before "2", and upper case comes before lower case.
        events = [(s, "u1", "a", f"2026-09-01 10:00:0{i}")
                  for s in ("a", "2", "B", "10") for i in (4, 1)]
        self.assertEqual([(r[0], r[4]) for r in self.answer(events)],
                         [("10", 3), ("2", 3), ("B", 3), ("a", 3)])

    def test_year_end_and_clock_change_days(self):
        # 1 November 2026 has 25 hours in some US zones, but UTC has 24.
        events = [("s1", "u1", "a", "2026-12-31 23:59:59"),
                  ("s1", "u1", "b", "2027-01-01 00:00:00"),
                  ("s2", "u1", "a", "2026-11-01 00:00:00"),
                  ("s2", "u1", "b", "2026-11-02 00:00:00")]
        self.assertEqual([r[4] for r in self.answer(events)], [1, 86400])

    def test_random_logs_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(200):
            events = random_log(rng)
            self.assertEqual(self.answer(events), brute_force(events), events)


class TestPageDwellSql(BaseCases, unittest.TestCase):
    def answer(self, events):
        return run(page_dwell_sql(), events)[1]

    def test_column_names_and_integer_type(self):
        names, rows = run(page_dwell_sql(), EXAMPLE_1)
        self.assertEqual(names, COLUMNS)
        self.assertTrue(all(type(r[4]) is int for r in rows))


class TestPageDwellBasicSql(BaseCases, unittest.TestCase):
    def answer(self, events):
        return run(page_dwell_basic_sql(), events)[1]

    def test_column_names(self):
        self.assertEqual(run(page_dwell_basic_sql(), EXAMPLE_1)[0], COLUMNS)

    def test_only_old_features(self):
        self.assertIsNone(re.search(r"\b(OVER|WITH)\b", page_dwell_basic_sql(), re.IGNORECASE))


class TestPageDwellRows(BaseCases, unittest.TestCase):
    def answer(self, events):
        return page_dwell_rows(events)

    def test_reads_an_iterator_once(self):
        self.assertEqual(page_dwell_rows(iter(EXAMPLE_1)), ANSWER_1)

    def test_equal_times_in_a_session(self):
        with self.assertRaises(ValueError):
            page_dwell_rows([("s1", "u1", "a", "2026-09-01 10:00:00"),
                             ("s1", "u1", "b", "2026-09-01 10:00:00")])

    def test_bad_rows(self):
        good = ("s1", "u1", "a", "2026-09-01 10:00:00")
        bad_rows = [
            good[:3],
            good + ("extra",),
            ("", "u1", "a", good[3]),
            ("s1", None, "a", good[3]),
            ("s1", "u1", 5, good[3]),
            ("s1", "u1", "a", ""),
            ("s1", "u1", "a", "2026-9-1 10:00:00"),
            ("s1", "u1", "a", "2026-09-01"),
            ("s1", "u1", "a", "2026-02-30 10:00:00"),
            ("s1", "u1", "a", "2026-09-01 24:00:00"),
            ("s1", "u1", "a", "2026-09-01 10:00:60"),
            ("s1", "u1", "a", "\u0662\u0660\u0662\u0666-09-01 10:00:00"),
        ]
        for bad in bad_rows:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                page_dwell_rows([bad])


class TestKeepLast(unittest.TestCase):
    def test_example_1(self):
        names, rows = run(page_dwell_with_last_sql(), EXAMPLE_1)
        self.assertEqual(names, COLUMNS)
        self.assertEqual([(r[0], r[2], r[4]) for r in rows], [
            ("s1", "home", 30), ("s1", "search", 90), ("s1", "listing", None),
            ("s2", "home", 5), ("s2", "listing", None), ("s3", "home", None),
        ])

    def test_random(self):
        rng = random.Random(7)
        for _ in range(100):
            events = random_log(rng)
            self.assertEqual(run(page_dwell_with_last_sql(), events)[1],
                             brute_force(events, keep_last=True))


class TestCapped(unittest.TestCase):
    def capped(self, limit, events=EXAMPLE_1):
        return run(page_dwell_capped_sql(), events, {"max_gap_seconds": limit})

    def test_limit_is_included(self):
        self.assertEqual(self.capped(90), (COLUMNS, ANSWER_1))
        self.assertEqual([r[4] for r in self.capped(89)[1]], [30, 5])
        self.assertEqual([r[4] for r in self.capped(5)[1]], [5])
        self.assertEqual(self.capped(4)[1], [])

    def test_dropped_row_does_not_change_its_neighbors(self):
        events = [("s1", "u1", "a", "2026-09-01 10:00:00"),
                  ("s1", "u1", "b", "2026-09-01 10:00:05"),
                  ("s1", "u1", "c", "2026-09-01 11:00:00"),
                  ("s1", "u1", "d", "2026-09-01 11:00:05")]
        self.assertEqual([(r[2], r[4]) for r in self.capped(5, events)[1]],
                         [("a", 5), ("c", 5)])

    def test_random(self):
        rng = random.Random(11)
        for _ in range(100):
            events, limit = random_log(rng), rng.randint(1, 40)
            expected = [r for r in brute_force(events) if r[4] <= limit]
            self.assertEqual(self.capped(limit, events)[1], expected)


class TestSummary(unittest.TestCase):
    def test_example_1(self):
        names, rows = run(page_summary_sql(), EXAMPLE_1)
        self.assertEqual(names, ["page_id", "measured_visits", "average_dwell_seconds"])
        self.assertEqual(rows, [("search", 1, 90.0), ("home", 2, 17.5)])

    def test_equal_averages_sort_by_page(self):
        events = [("s1", "u1", "b", "2026-09-01 10:00:00"),
                  ("s1", "u1", "a", "2026-09-01 10:00:05"),
                  ("s1", "u1", "end", "2026-09-01 10:00:10")]
        self.assertEqual(run(page_summary_sql(), events)[1], [("a", 1, 5.0), ("b", 1, 5.0)])

    def test_random(self):
        rng = random.Random(13)
        for _ in range(100):
            events = random_log(rng)
            gaps = {}
            for row in brute_force(events):
                gaps.setdefault(row[2], []).append(row[4])
            expected = [(p, len(g), sum(g) / len(g)) for p, g in gaps.items()]
            expected.sort(key=lambda r: (-r[2], r[0]))
            self.assertEqual(run(page_summary_sql(), events)[1], expected)


if __name__ == "__main__":
    unittest.main()
