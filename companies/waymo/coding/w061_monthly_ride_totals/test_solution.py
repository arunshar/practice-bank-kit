import random
import sqlite3
import unittest
from fractions import Fraction

from solution import (
    monthly_ride_stats,
    monthly_ride_stats_all_months,
    monthly_ride_stats_from_rows,
    monthly_ride_stats_with_rated,
)

EXAMPLE = [
    (1, "2024-03-05", 5, 10),
    (2, "2024-03-28", 4, 11),
    (3, "2024-03-31", 4, 10),
    (4, "2024-01-02", None, 12),
    (5, "2024-01-20", 3, 10),
    (6, "2023-03-15", 2, 11),
]
EXPECTED = [("2024-03", 3, 4.33), ("2024-01", 2, 3.0), ("2023-03", 1, 2.0)]


def on_table(function, rides):
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            "CREATE TABLE rides (ride_id INTEGER PRIMARY KEY, ride_date TEXT NOT NULL,"
            " ride_rating INTEGER, user_id INTEGER NOT NULL)"
        )
        connection.executemany("INSERT INTO rides VALUES (?, ?, ?, ?)", rides)
        return function(connection)
    finally:
        connection.close()


def brute_force(rides):
    """Return (month, total, average, rated) rows, one filter pass per month."""
    rows = []
    for month in sorted({date[:7] for _, date, _, _ in rides}, reverse=True):
        group = [rating for _, date, rating, _ in rides if date.startswith(month)]
        rated = [rating for rating in group if rating is not None]
        average = None
        if rated:
            exact = Fraction(sum(rated), len(rated)) * 100
            hundredths = exact.numerator // exact.denominator
            if exact - hundredths >= Fraction(1, 2):
                hundredths += 1
            average = hundredths / 100
        rows.append((month, len(group), average, len(rated)))
    return rows


def brute_force_all_months(rides):
    present = {row[0]: row[:3] for row in brute_force(rides)}
    if not present:
        return []
    numbers = [int(m[:4]) * 12 + int(m[5:]) - 1 for m in present]
    rows = []
    for number in range(max(numbers), min(numbers) - 1, -1):
        month = f"{number // 12:04d}-{number % 12 + 1:02d}"
        rows.append(present.get(month, (month, 0, None)))
    return rows


def rides_on_one_day(ratings):
    return [(i, "2024-05-10", rating, 1) for i, rating in enumerate(ratings)]


class Base(unittest.TestCase):
    def both(self, rides, expected):
        self.assertEqual(on_table(monthly_ride_stats, rides), expected)
        self.assertEqual(monthly_ride_stats_from_rows(rides), expected)

    def test_example_1(self):
        self.both(EXAMPLE, EXPECTED)

    def test_example_2_exact_half_goes_up(self):
        self.both(rides_on_one_day([2] + [1] * 39), [("2024-05", 40, 1.03)])

    def test_just_below_and_above_a_half(self):
        # 42 / 41 = 1.0244 and 40 / 39 = 1.0256
        self.both(rides_on_one_day([2] + [1] * 40), [("2024-05", 41, 1.02)])
        self.both(rides_on_one_day([2] + [1] * 38), [("2024-05", 39, 1.03)])

    def test_empty_table(self):
        self.both([], [])

    def test_month_without_any_rating(self):
        self.both(rides_on_one_day([None, None]), [("2024-05", 2, None)])

    def test_month_and_year_edges(self):
        rides = [
            (1, "2023-12-31", 1, 1),
            (2, "2024-01-01", 2, 1),
            (3, "2024-01-31", 3, 1),
            (4, "2024-02-01", 4, 1),
            (5, "2024-02-29", 5, 1),
            (6, "2023-01-15", 5, 1),
        ]
        self.both(
            rides,
            [("2024-02", 2, 4.5), ("2024-01", 2, 2.5), ("2023-12", 1, 1.0), ("2023-01", 1, 5.0)],
        )

    def test_repeating_decimal(self):
        self.both(rides_on_one_day([5, 5, 4]), [("2024-05", 3, 4.67)])


class BadRows(unittest.TestCase):
    def test_bad_dates(self):
        for date in [
            "2024-00-10", "2024-13-01", "2024-01-00", "2024-01-32", "2023-02-29",
            "1900-02-29", "2024-04-31", "2024-1-01", "2024/01/01", "20240101",
            "2024-01-01 ", "-024-01-01", "\uff12024-01-01", "", None,
        ]:
            with self.subTest(date=date), self.assertRaises(ValueError):
                monthly_ride_stats_from_rows([(1, date, 3, 1)])

    def test_leap_days_are_valid(self):
        for date in ["2024-02-29", "2000-02-29"]:
            self.assertEqual(monthly_ride_stats_from_rows([(1, date, 3, 1)]), [(date[:7], 1, 3.0)])

    def test_bad_ratings(self):
        for rating in [0, 6, -1, 4.5, True, "4"]:
            with self.subTest(rating=rating), self.assertRaises(ValueError):
                monthly_ride_stats_from_rows([(1, "2024-01-01", rating, 1)])

    def test_wrong_length(self):
        for ride in [(1, "2024-01-01", 3), (1, "2024-01-01", 3, 1, 1)]:
            with self.subTest(ride=ride), self.assertRaises(ValueError):
                monthly_ride_stats_from_rows([ride])


class FollowUps(unittest.TestCase):
    def test_gaps_are_filled_across_a_year(self):
        rides = [(1, "2023-11-30", 5, 1), (2, "2024-02-01", 4, 1)]
        self.assertEqual(
            on_table(monthly_ride_stats_all_months, rides),
            [("2024-02", 1, 4.0), ("2024-01", 0, None), ("2023-12", 0, None), ("2023-11", 1, 5.0)],
        )

    def test_one_month_and_empty_table(self):
        self.assertEqual(on_table(monthly_ride_stats_all_months, []), [])
        self.assertEqual(
            on_table(monthly_ride_stats_all_months, rides_on_one_day([None])),
            [("2024-05", 1, None)],
        )

    def test_exact_half_in_follow_ups(self):
        rides = rides_on_one_day([2] + [1] * 39)
        self.assertEqual(on_table(monthly_ride_stats_all_months, rides), [("2024-05", 40, 1.03)])
        self.assertEqual(on_table(monthly_ride_stats_with_rated, rides), [("2024-05", 40, 1.03, 40)])

    def test_rated_column(self):
        self.assertEqual(
            on_table(monthly_ride_stats_with_rated, EXAMPLE),
            [("2024-03", 3, 4.33, 3), ("2024-01", 2, 3.0, 1), ("2023-03", 1, 2.0, 1)],
        )
        self.assertEqual(
            on_table(monthly_ride_stats_with_rated, rides_on_one_day([None])),
            [("2024-05", 1, None, 0)],
        )


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(61)
        for _ in range(300):
            rides = []
            for ride_id in range(rng.randrange(0, 60)):
                date = (
                    f"{rng.choice([2023, 2024])}-{rng.choice([1, 2, 6, 11, 12]):02d}"
                    f"-{rng.randrange(1, 29):02d}"
                )
                rating = rng.choice([None, 1, 2, 3, 4, 5])
                rides.append((ride_id, date, rating, rng.randrange(5)))
            full = brute_force(rides)
            short = [row[:3] for row in full]
            self.assertEqual(on_table(monthly_ride_stats, rides), short)
            self.assertEqual(monthly_ride_stats_from_rows(rides), short)
            self.assertEqual(on_table(monthly_ride_stats_with_rated, rides), full)
            self.assertEqual(on_table(monthly_ride_stats_all_months, rides), brute_force_all_months(rides))


class Adversarial(unittest.TestCase):
    both = Base.both  # reuse the helper without running the Base tests again

    def test_year_zero_is_not_a_date(self):
        with self.assertRaises(ValueError):
            monthly_ride_stats_from_rows([(1, "0000-01-01", 3, 1)])
        self.both([(1, "0001-01-01", 3, 1)], [("0001-01", 1, 3.0)])

    def test_calendar_at_the_last_representable_month(self):
        rides = [(-1, "9999-10-31", 3, 0), (0, "9999-12-31", 4, -1)]
        self.assertEqual(
            on_table(monthly_ride_stats_all_months, rides),
            [("9999-12", 1, 4.0), ("9999-11", 0, None), ("9999-10", 1, 3.0)],
        )

    def test_unrated_rides_do_not_move_an_exact_half(self):
        rides = rides_on_one_day([2] + [1] * 39 + [None] * 5)
        self.both(rides, [("2024-05", 45, 1.03)])


if __name__ == "__main__":
    unittest.main()
