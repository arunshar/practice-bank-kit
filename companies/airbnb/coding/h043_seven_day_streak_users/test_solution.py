import random
import sqlite3
import unittest
from datetime import date, timedelta

from solution import (
    SCHEMA,
    active_streak_users,
    fixed_length_windows,
    longest_streak_per_user,
    streaks_with_missed_days,
    super_user_since,
    super_user_streaks,
)


def database(rows):
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO impressions VALUES (?, ?)", rows)
    return conn


def days(user, first, count):
    start = date.fromisoformat(first)
    return [(user, (start + timedelta(i)).isoformat()) for i in range(count)]


# The table of Example 2 in question.md.
EXAMPLE = (
    days(1, "2024-01-01", 7) + [(1, "2024-01-03"), (1, "2024-01-03")]
    + days(2, "2024-01-01", 6) + [(2, "2024-01-06")]
    + days(3, "2024-02-25", 8) + days(3, "2024-03-10", 7)
    + days(4, "2024-01-01", 3) + days(4, "2024-01-05", 4)
)


def brute_windows(rows, length):
    """Check every possible window, one calendar day at a time."""
    seen = set(rows)
    found = []
    for user, first in sorted(seen):
        window = days(user, first, length)
        if all(day in seen for day in window):
            found.append((user, first, window[-1][1]))
    return found


def brute_streaks(rows, min_days, allowed=0):
    """Walk the calendar from each user's first day to the last day."""
    seen = set(rows)
    found = []
    for user in sorted({user for user, _ in seen}):
        dates = [date.fromisoformat(d) for u, d in seen if u == user]
        day, last = min(dates), max(dates)
        current, missed = [], 0
        while day <= last:
            if (user, day.isoformat()) in seen:
                if current and missed > allowed:
                    found.append((user, current))
                    current = []
                current.append(day.isoformat())
                missed = 0
            else:
                missed += 1
            day += timedelta(1)
        found.append((user, current))
    return [(u, run[0], run[-1], len(run)) for u, run in found if len(run) >= min_days]


class DatabaseCase(unittest.TestCase):
    def db(self, rows):
        conn = database(rows)
        self.addCleanup(conn.close)
        return conn


class BaseProblem(DatabaseCase):
    def test_source_three_consecutive_dates(self):
        conn = self.db([(1, "2024-01-01"), (1, "2024-01-02"), (1, "2024-01-03")])
        self.assertEqual(super_user_streaks(conn, 3), [(1, "2024-01-01", "2024-01-03")])
        self.assertEqual(super_user_streaks(conn), [])

    def test_example_2(self):
        self.assertEqual(super_user_streaks(self.db(EXAMPLE)), [
            (1, "2024-01-01", "2024-01-07"),
            (3, "2024-02-25", "2024-03-03"),
            (3, "2024-03-10", "2024-03-16"),
        ])

    def test_empty_table(self):
        self.assertEqual(super_user_streaks(self.db([])), [])

    def test_six_seven_and_eight_days(self):
        for count, expected in ((6, []), (7, [(1, "2024-05-01", "2024-05-07")]),
                                (8, [(1, "2024-05-01", "2024-05-08")])):
            with self.subTest(count=count):
                conn = self.db(days(1, "2024-05-01", count))
                self.assertEqual(super_user_streaks(conn), expected)

    def test_repeated_rows_do_not_lengthen_or_break_a_run(self):
        self.assertEqual(super_user_streaks(self.db(days(1, "2024-05-01", 6) * 3)), [])
        self.assertEqual(super_user_streaks(self.db(days(1, "2024-05-01", 7) * 3)),
                         [(1, "2024-05-01", "2024-05-07")])

    def test_one_missed_day_splits_a_run(self):
        rows = days(1, "2024-05-01", 7) + days(1, "2024-05-09", 7)
        self.assertEqual(super_user_streaks(self.db(rows)),
                         [(1, "2024-05-01", "2024-05-07"), (1, "2024-05-09", "2024-05-15")])

    def test_users_do_not_share_days(self):
        rows = days(1, "2024-05-01", 4) + days(2, "2024-05-05", 4)
        self.assertEqual(super_user_streaks(self.db(rows)), [])

    def test_month_leap_day_and_year_edges(self):
        for first, last in (("2023-12-28", "2024-01-03"), ("2024-02-26", "2024-03-03"),
                            ("2023-02-26", "2023-03-04"), ("2024-04-27", "2024-05-03")):
            with self.subTest(first=first):
                conn = self.db(days(1, first, 7))
                self.assertEqual(super_user_streaks(conn), [(1, first, last)])

    def test_users_with_the_same_dates_stay_separate(self):
        # These users share every run key. Ids can also be zero or negative.
        rows = [row for user in (0, -5, 9) for row in days(user, "2024-05-01", 7)]
        self.assertEqual(super_user_streaks(self.db(rows)),
                         [(u, "2024-05-01", "2024-05-07") for u in (-5, 0, 9)])
        short = [row for user in (0, -5) for row in days(user, "2024-05-01", 4)]
        self.assertEqual(super_user_streaks(self.db(short)), [])

    def test_seven_active_days_that_are_never_neighbors(self):
        rows = [(1, f"2024-05-{day:02d}") for day in range(1, 15, 2)]
        self.assertEqual(super_user_streaks(self.db(rows)), [])

    def test_last_date_that_sqlite_supports(self):
        rows = [(1, f"9999-12-{day}") for day in range(25, 32)]
        conn = self.db(rows)
        self.assertEqual(super_user_streaks(conn), [(1, "9999-12-25", "9999-12-31")])
        self.assertEqual(super_user_since(conn), [(1, "9999-12-31")])

    def test_rows_in_any_order(self):
        rows = list(EXAMPLE)
        random.Random(4).shuffle(rows)
        self.assertEqual(super_user_streaks(self.db(rows)),
                         super_user_streaks(self.db(EXAMPLE)))

    def test_min_days_one_returns_every_run(self):
        conn = self.db([(2, "2024-01-01"), (1, "2024-01-01"), (1, "2024-01-03")])
        self.assertEqual(super_user_streaks(conn, 1), [
            (1, "2024-01-01", "2024-01-01"), (1, "2024-01-03", "2024-01-03"),
            (2, "2024-01-01", "2024-01-01")])

    def test_schema_rejects_bad_rows(self):
        conn = self.db([])
        for row in ((1, "2024-02-30"), (1, "2024-1-1"), (1, "20240101"), (1, None),
                    (1, "2024-01-01 10:00:00"), (None, "2024-01-01")):
            with self.subTest(row=row), self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO impressions VALUES (?, ?)", row)


class Variants(DatabaseCase):
    def test_super_user_since(self):
        self.assertEqual(super_user_since(self.db(EXAMPLE)),
                         [(1, "2024-01-07"), (3, "2024-03-02")])
        self.assertEqual(super_user_since(self.db([])), [])

    def test_longest_streak_per_user(self):
        self.assertEqual(longest_streak_per_user(self.db(EXAMPLE)), [
            (1, "2024-01-01", "2024-01-07", 7),
            (2, "2024-01-01", "2024-01-06", 6),
            (3, "2024-02-25", "2024-03-03", 8),
            (4, "2024-01-05", "2024-01-08", 4),
        ])

    def test_longest_streak_tie_takes_the_earlier_start(self):
        rows = days(1, "2024-05-10", 2) + days(1, "2024-05-01", 2)
        self.assertEqual(longest_streak_per_user(self.db(rows)),
                         [(1, "2024-05-01", "2024-05-02", 2)])

    def test_fixed_length_windows(self):
        self.assertEqual(fixed_length_windows(self.db(EXAMPLE)), [
            (1, "2024-01-01", "2024-01-07"),
            (3, "2024-02-25", "2024-03-02"),
            (3, "2024-02-26", "2024-03-03"),
            (3, "2024-03-10", "2024-03-16"),
        ])
        self.assertEqual(fixed_length_windows(self.db([(1, "2024-01-01")] * 2), 1),
                         [(1, "2024-01-01", "2024-01-01")])

    def test_active_streak_users(self):
        conn = self.db(EXAMPLE)
        for as_of, expected in (("2024-01-06", []), ("2024-01-07", [1]),
                                ("2024-01-08", []), ("2024-03-02", [3]),
                                ("2024-03-03", [3]), ("2024-03-04", [])):
            with self.subTest(as_of=as_of):
                self.assertEqual(active_streak_users(conn, as_of), expected)
        self.assertEqual(active_streak_users(conn, "2024-01-06", 6), [1, 2])

    def test_missed_days(self):
        conn = self.db(EXAMPLE)
        self.assertEqual(streaks_with_missed_days(conn), [
            (1, "2024-01-01", "2024-01-07", 7),
            (3, "2024-02-25", "2024-03-03", 8),
            (3, "2024-03-10", "2024-03-16", 7),
            (4, "2024-01-01", "2024-01-08", 7),
        ])
        # User 3 missed the six days from 4 to 9 March.
        self.assertNotIn((3, "2024-02-25", "2024-03-16", 15),
                         streaks_with_missed_days(conn, 7, 5))
        self.assertIn((3, "2024-02-25", "2024-03-16", 15),
                      streaks_with_missed_days(conn, 7, 6))

    def test_bad_arguments(self):
        conn = self.db(EXAMPLE)
        for bad in (0, -7, 7.0, "7", None, True):
            for call in (super_user_streaks, super_user_since, fixed_length_windows,
                         streaks_with_missed_days,
                         lambda c, n: active_streak_users(c, "2024-01-07", n)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call(conn, bad)
        for bad in (-1, 1.0, "1", None, False):
            with self.subTest(allowed=bad), self.assertRaises(ValueError):
                streaks_with_missed_days(conn, 7, bad)
        for bad in ("2024-02-30", "2024-1-7", "20240107", "", None, "now",
                    "\u0662\u0660\u0662\u0664-01-07"):
            with self.subTest(as_of=bad), self.assertRaises(ValueError):
                active_streak_users(conn, bad)

    def test_huge_numbers(self):
        conn = self.db(EXAMPLE)
        huge = 10 ** 30
        self.assertEqual(super_user_streaks(conn, huge), [])
        self.assertEqual(super_user_since(conn, huge), [])
        self.assertEqual(fixed_length_windows(conn, huge), [])
        self.assertEqual(active_streak_users(conn, "2024-01-07", huge), [])
        self.assertEqual(len(streaks_with_missed_days(conn, 1, huge)), 4)


class RandomAgainstBruteForce(DatabaseCase):
    def test_random_tables(self):
        rng = random.Random(43)
        start = date(2023, 12, 20)
        for trial in range(250):
            density = rng.choice((0.5, 0.8, 0.95))
            rows = []
            for user in range(1, rng.randint(1, 4) + 1):
                for offset in range(rng.randint(1, 80)):
                    if rng.random() < density:
                        day = (start + timedelta(offset)).isoformat()
                        rows += [(user, day)] * rng.randint(1, 3)
            rng.shuffle(rows)
            conn = self.db(rows)
            n = rng.choice((1, 2, 3, 7, 7, 8))
            allowed = rng.randint(0, 3)
            as_of = (start + timedelta(rng.randint(0, 80))).isoformat()
            with self.subTest(trial=trial, n=n, allowed=allowed, as_of=as_of):
                runs = brute_streaks(rows, n)
                windows = brute_windows(rows, n)
                self.assertEqual(super_user_streaks(conn, n), [r[:3] for r in runs])
                self.assertEqual(fixed_length_windows(conn, n), windows)
                since = {}
                for user, _, last in windows:
                    since.setdefault(user, last)
                self.assertEqual(super_user_since(conn, n), sorted(since.items()))
                self.assertEqual(active_streak_users(conn, as_of, n),
                                 [u for u, _, last in windows if last == as_of])
                self.assertEqual(streaks_with_missed_days(conn, n, allowed),
                                 brute_streaks(rows, n, allowed))
                best = {}
                for run in brute_streaks(rows, 1):
                    if run[0] not in best or run[3] > best[run[0]][3]:
                        best[run[0]] = run
                self.assertEqual(longest_streak_per_user(conn), list(best.values()))


if __name__ == "__main__":
    unittest.main()
