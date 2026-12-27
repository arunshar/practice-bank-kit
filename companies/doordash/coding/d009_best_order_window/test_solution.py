"""Tests for d009. The examples are mine, because the source shows none."""
import random
import sqlite3
import unittest
from datetime import date, datetime, timedelta

from solution import (
    BestRunTracker,
    all_best_run_start_days,
    best_run_of_at_least,
    best_run_start_date,
    best_run_start_day,
    best_run_start_day_sql,
    best_run_start_days_any_length,
)


def brute_starts(values, length):
    """Every best 1-based start day, by adding up each run from scratch."""
    sums = [sum(values[i:i + length]) for i in range(len(values) - length + 1)]
    return [i + 1 for i, s in enumerate(sums) if s == max(sums)]


def brute_start(values, length):
    starts = brute_starts(values, length)
    return starts[0] if starts else None


def brute_at_least(values, length):
    runs = [(-sum(values[i:j + 1]), i + 1, j + 1)
            for i in range(len(values)) for j in range(i + length - 1, len(values))]
    return min(runs)[1:] if runs else None


def brute_any_length(values):
    runs = [(sum(values[i:j + 1]), i + 1)
            for i in range(len(values)) for j in range(i, len(values))]
    return sorted({day for total, day in runs if total == max(runs)[0]})


def make_table(values, seed=0):
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE daily_totals (day INTEGER PRIMARY KEY, total INTEGER NOT NULL)")
    rows = list(enumerate(values, start=1))
    random.Random(seed).shuffle(rows)
    connection.executemany("INSERT INTO daily_totals VALUES (?, ?)", rows)
    return connection


def run_sql(values, length):
    connection = make_table(values)
    try:
        return best_run_start_day_sql(connection, length)
    finally:
        connection.close()


def random_cases(seed, count):
    rng = random.Random(seed)
    for _ in range(count):
        # Small totals make ties common. Lengths go past the end of the data.
        values = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
        yield values, rng.randint(1, len(values) + 2)


EXAMPLES = [
    ([3, 1, 4, 1, 5, 9, 2, 6], 3, 6),
    ([1, 4, 4, 1, 4, 4], 2, 2),
    ([-5, -2, -3, -9], 2, 2),
    ([4, 9, 9], 1, 2),
    ([7, 8], 3, None),
]


class TestBase(unittest.TestCase):
    def test_examples(self):
        for values, length, expected in EXAMPLES:
            with self.subTest(values=values, length=length):
                self.assertEqual(best_run_start_day(values, length), expected)

    def test_empty(self):
        self.assertIsNone(best_run_start_day([], 1))

    def test_length_equals_size(self):
        self.assertEqual(best_run_start_day([-1, -2, -3], 3), 1)

    def test_best_is_first_or_last(self):
        self.assertEqual(best_run_start_day([9, 9, 1, 1], 2), 1)
        self.assertEqual(best_run_start_day([1, 1, 9, 9], 2), 3)

    def test_all_zero_takes_day_one(self):
        self.assertEqual(best_run_start_day([0] * 5, 2), 1)

    def test_bad_length(self):
        for bad in (0, -1, 2.0, True, None, "2"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                best_run_start_day([1, 2, 3], bad)

    def test_bad_total(self):
        for bad in (1.5, None, "4", False):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                best_run_start_day([1, bad, 3], 2)

    def test_bad_total_when_no_run_fits(self):
        with self.assertRaises(ValueError):
            best_run_start_day([1.5], 3)

    def test_input_unchanged(self):
        values = [3, 1, 2]
        best_run_start_day(values, 2)
        self.assertEqual(values, [3, 1, 2])

    def test_very_large_totals(self):
        big = 10 ** 30
        self.assertEqual(best_run_start_day([big, 1, big, 2], 2), 3)

    def test_random(self):
        for values, length in random_cases(9, 3000):
            self.assertEqual(best_run_start_day(values, length), brute_start(values, length),
                             (values, length))

    def test_large_input(self):
        values = [1] * 200_000
        values[150_000] = 2
        # The first run that contains the raised day ends on it.
        self.assertEqual(best_run_start_day(values, 100_000), 150_001 - 100_000 + 1)


class TestVeryLongRun(unittest.TestCase):
    def test_every_version_reports_that_no_run_fits(self):
        for length in (4, 2 ** 63 - 1, 2 ** 63, 10 ** 30):
            with self.subTest(length=length):
                self.assertIsNone(best_run_start_day([5, 6, 7], length))
                self.assertEqual(all_best_run_start_days([5, 6, 7], length), [])
                self.assertIsNone(best_run_start_date([(date(2024, 1, 1), 5)], length))
                self.assertIsNone(run_sql([5, 6, 7], length))
                self.assertIsNone(best_run_of_at_least([5, 6, 7], length))

    def test_short_run_with_a_large_total_cannot_win(self):
        # Day 4 alone beats every full run, but it is not a full run.
        values = [1, 2, -50, 40]
        self.assertEqual(best_run_start_day(values, 2), 1)
        self.assertEqual(run_sql(values, 2), 1)


class TestAllTies(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(all_best_run_start_days([1, 4, 4, 1, 4, 4], 2), [2, 5])
        self.assertEqual(all_best_run_start_days([0, 0, 0], 1), [1, 2, 3])

    def test_no_run(self):
        self.assertEqual(all_best_run_start_days([], 1), [])
        self.assertEqual(all_best_run_start_days([5], 2), [])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            all_best_run_start_days([1], 0)
        with self.assertRaises(ValueError):
            all_best_run_start_days([1.0], 1)

    def test_random(self):
        for values, length in random_cases(10, 2000):
            self.assertEqual(all_best_run_start_days(values, length),
                             brute_starts(values, length), (values, length))


class TestDatedRows(unittest.TestCase):
    def test_gap_counts_as_zero(self):
        # The rows 5 and 5 are neighbors in the list but not on the calendar.
        rows = [(date(2024, 2, 27), 5), (date(2024, 3, 1), 5), (date(2024, 3, 2), 1)]
        self.assertEqual(best_run_start_date(rows, 2), date(2024, 3, 1))

    def test_unordered_and_repeated_dates(self):
        rows = [(date(2024, 1, 3), 2), (date(2024, 1, 1), 5),
                (date(2024, 1, 3), 2), (date(2024, 1, 2), 0), (date(2024, 1, 4), 3)]
        self.assertEqual(best_run_start_date(rows, 2), date(2024, 1, 3))

    def test_run_can_start_on_a_missing_date(self):
        rows = [(date(2024, 1, 1), -9), (date(2024, 1, 3), 4), (date(2024, 1, 4), -9)]
        self.assertEqual(best_run_start_date(rows, 2), date(2024, 1, 2))

    def test_no_run(self):
        self.assertIsNone(best_run_start_date([], 1))
        self.assertIsNone(best_run_start_date([(date(2024, 1, 1), 5)], 2))

    def test_bad_input(self):
        for rows, length in (
                ([(date(2024, 1, 1), 5)], 0),
                ([], 0),
                ([(date(2024, 1, 1), 5.0)], 1),
                ([("2024-01-01", 5)], 1),
                ([(datetime(2024, 1, 1), 5)], 1)):
            with self.subTest(rows=rows, length=length), self.assertRaises(ValueError):
                best_run_start_date(rows, length)

    def test_random(self):
        rng = random.Random(11)
        origin = date(2023, 12, 28)
        for _ in range(1500):
            offsets = [rng.randint(0, 9) for _ in range(rng.randint(1, 8))]
            pairs = [(offset, rng.randint(-3, 3)) for offset in offsets]
            low, high = min(offsets), max(offsets)
            filled = [sum(t for o, t in pairs if o == day) for day in range(low, high + 1)]
            length = rng.randint(1, len(filled) + 1)
            start = brute_start(filled, length)
            expected = None if start is None else origin + timedelta(days=low + start - 1)
            rows = [(origin + timedelta(days=o), t) for o, t in pairs]
            self.assertEqual(best_run_start_date(rows, length), expected, (pairs, length))


class TestTracker(unittest.TestCase):
    def test_steps(self):
        tracker = BestRunTracker(2)
        seen = [tracker.best_start_day()]
        for value in [1, 4, 4, 1, 4, 5]:
            tracker.add(value)
            seen.append(tracker.best_start_day())
        self.assertEqual(seen, [None, None, 1, 2, 2, 2, 5])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            BestRunTracker(0)
        tracker = BestRunTracker(1)
        with self.assertRaises(ValueError):
            tracker.add(1.5)
        # A rejected total must not use up a day.
        tracker.add(3)
        self.assertEqual(tracker.best_start_day(), 1)

    def test_random_every_prefix(self):
        for values, length in random_cases(12, 800):
            tracker = BestRunTracker(length)
            for count, value in enumerate(values, start=1):
                tracker.add(value)
                self.assertEqual(tracker.best_start_day(), brute_start(values[:count], length),
                                 (values[:count], length))


class TestSql(unittest.TestCase):
    def test_examples(self):
        for values, length, expected in EXAMPLES:
            with self.subTest(values=values, length=length):
                self.assertEqual(run_sql(values, length), expected)

    def test_empty_table(self):
        self.assertIsNone(run_sql([], 1))

    def test_bad_length(self):
        with self.assertRaises(ValueError):
            run_sql([1, 2], 0)

    def test_random(self):
        for values, length in random_cases(13, 400):
            self.assertEqual(run_sql(values, length), brute_start(values, length), (values, length))


class TestAtLeast(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_run_of_at_least([6, -1, 4, -9, 5, 1], 2), (1, 3))
        self.assertEqual(best_run_of_at_least([-5, -2, -3, -9], 2), (2, 3))

    def test_ties(self):
        self.assertEqual(best_run_of_at_least([0, 0, 0], 1), (1, 1))
        # Days 1 to 1, 1 to 3 and 3 to 3 all add up to 2.
        self.assertEqual(best_run_of_at_least([2, -2, 2], 1), (1, 1))

    def test_no_run_and_bad_input(self):
        self.assertIsNone(best_run_of_at_least([], 1))
        self.assertIsNone(best_run_of_at_least([5], 2))
        with self.assertRaises(ValueError):
            best_run_of_at_least([5], -1)
        with self.assertRaises(ValueError):
            best_run_of_at_least([None], 1)

    def test_random(self):
        for values, length in random_cases(14, 3000):
            self.assertEqual(best_run_of_at_least(values, length),
                             brute_at_least(values, length), (values, length))


class TestAnyLength(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_run_start_days_any_length([5, -5, 5]), [1, 3])
        self.assertEqual(best_run_start_days_any_length([0, 0]), [1, 2])
        self.assertEqual(best_run_start_days_any_length([-3, -1, -2, -1]), [2, 4])
        self.assertEqual(best_run_start_days_any_length([-9, 4, -1, 6, -9]), [2])

    def test_zero_before_the_run_adds_a_start(self):
        self.assertEqual(best_run_start_days_any_length([0, 5]), [1, 2])
        self.assertEqual(best_run_start_days_any_length([5, 0]), [1])

    def test_edges_and_bad_input(self):
        self.assertEqual(best_run_start_days_any_length([]), [])
        self.assertEqual(best_run_start_days_any_length([-7]), [1])
        for bad in (1.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                best_run_start_days_any_length([1, bad])

    def test_long_input(self):
        self.assertEqual(best_run_start_days_any_length([1] * 200_000), [1])

    def test_random(self):
        for values, _ in random_cases(15, 3000):
            self.assertEqual(best_run_start_days_any_length(values), brute_any_length(values), values)


class TestAdversarial(unittest.TestCase):
    def test_digit_strings_are_not_numbers(self):
        for bad in ("\u0665", "5"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    best_run_start_day([1, bad], 1)
                with self.assertRaises(ValueError):
                    best_run_start_day([1, 2], bad)

    def test_only_the_last_run_is_best_after_repeated_ties(self):
        values = [0] * 1000 + [1]
        self.assertEqual(best_run_start_day(values, 2), 1000)
        self.assertEqual(all_best_run_start_days(values, 2), [1000])
        self.assertEqual(run_sql(values, 2), 1000)


if __name__ == "__main__":
    unittest.main()
