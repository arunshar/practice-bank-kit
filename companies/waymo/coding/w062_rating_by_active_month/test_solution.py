import random
import sqlite3
import unittest

from solution import (
    active_month_rating_query,
    average_ratings_by_active_month,
    calendar_month_query,
    same_users_query,
    support_counts_query,
    user_average_query,
)

COLUMNS = ["city", "first_active_month_avg_rating", "third_active_month_avg_rating"]

USERS = [(1, "Phoenix"), (2, "Phoenix"), (3, "Austin")]
RIDES = [
    (1, "2025-11-05", 5, 1),
    (2, "2025-11-20", 4, 1),
    (3, "2025-11-25", 3, 1),
    (4, "2026-01-10", 2, 1),
    (5, "2026-04-02", 5, 1),
    (6, "2026-05-01", 1, 1),
    (7, "2026-02-01", 2, 2),
    (8, "2026-03-03", 4, 3),
    (9, "2026-04-04", 5, 3),
]


def run(sql, users, rides):
    """Load the two tables into a fresh database and return (column names, rows)."""
    con = sqlite3.connect(":memory:")
    try:
        con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, city TEXT)")
        con.execute(
            "CREATE TABLE rides (ride_id INTEGER PRIMARY KEY, ride_date TEXT, "
            "ride_rating INTEGER, user_id INTEGER)"
        )
        con.executemany("INSERT INTO users VALUES (?, ?)", users)
        con.executemany("INSERT INTO rides VALUES (?, ?, ?, ?)", rides)
        cur = con.execute(sql)
        return [d[0] for d in cur.description], cur.fetchall()
    finally:
        con.close()


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def brute(users, rides, mode="rides"):
    """Slow reference. It rescans every ride for every user."""
    by_city = {}
    for user_id, city in users:
        mine = [r for r in rides if r[3] == user_id and r[1] is not None]
        if mine:
            by_city.setdefault(city, []).append(mine)
    result = []
    for city in sorted(by_city, key=lambda c: (c is not None, c or "")):
        row = [city]
        for wanted in (1, 3):
            pool = []
            for mine in by_city[city]:
                months = sorted({r[1][:7] for r in mine})
                if mode == "same" and len(months) < 3:
                    continue
                if mode == "calendar":
                    index = [int(m[:4]) * 12 + int(m[5:]) for m in months]
                    start = index[0]
                    picked = [
                        r[2] for r in mine
                        if int(r[1][:4]) * 12 + int(r[1][5:7]) - start == wanted - 1
                    ]
                else:
                    if len(months) < wanted:
                        continue
                    picked = [r[2] for r in mine if r[1][:7] == months[wanted - 1]]
                if mode == "user":
                    pool.append(mean(picked))
                else:
                    pool.extend(picked)
            row.append(mean(pool))
        result.append(tuple(row))
    return result


def random_tables(rng):
    cities = ["Austin", "Phoenix", "SF", None]
    users = [(u, rng.choice(cities)) for u in range(1, rng.randint(1, 7) + 1)]
    rides = []
    for ride_id in range(1, rng.randint(0, 40) + 1):
        when = f"{rng.choice((2025, 2026))}-{rng.choice((1, 2, 3, 11, 12)):02d}-{rng.randint(1, 28):02d}"
        if rng.random() < 0.05:
            when = None
        rating = rng.choice((1, 2, 3, 4, 5, None))
        rides.append((ride_id, when, rating, rng.randint(1, 9)))  # ids 8 and 9 are unknown
    return users, rides


class Base(unittest.TestCase):
    def assertRows(self, got, want):
        self.assertEqual(len(got), len(want), (got, want))
        for g, w in zip(got, want):
            self.assertEqual(len(g), len(w), (got, want))
            for a, b in zip(g, w):
                if isinstance(b, float):
                    self.assertIsNotNone(a, (got, want))
                    self.assertAlmostEqual(a, b, places=9, msg=(got, want))
                else:
                    self.assertEqual(a, b, (got, want))

    def check(self, sql, users, rides, want):
        columns, rows = run(sql, users, rides)
        self.assertEqual(columns, COLUMNS)
        self.assertRows(rows, want)

    def both(self, users, rides, want):
        """The query and the Python version must agree with the expected rows."""
        self.check(active_month_rating_query(), users, rides, want)
        self.assertRows(average_ratings_by_active_month(users, rides), want)


class TestBase(Base):
    def test_example(self):
        self.both(USERS, RIDES, [("Austin", 4.0, None), ("Phoenix", 3.5, 5.0)])

    def test_empty_tables(self):
        self.both([], [], [])
        self.both([(1, "A")], [], [])

    def test_ride_order_in_the_table_does_not_matter(self):
        self.both(USERS, RIDES[::-1], [("Austin", 4.0, None), ("Phoenix", 3.5, 5.0)])

    def test_same_month_number_in_two_years_is_two_months(self):
        rides = [(1, "2025-01-31", 1, 1), (2, "2025-02-01", 2, 1), (3, "2026-01-01", 4, 1)]
        self.both([(1, "A")], rides, [("A", 1.0, 4.0)])

    def test_several_rides_in_a_month_use_one_month_number(self):
        rides = [(1, "2026-01-01", 1, 1), (2, "2026-01-02", 2, 1), (3, "2026-01-03", 3, 1),
                 (4, "2026-02-01", 5, 1)]
        self.both([(1, "A")], rides, [("A", 2.0, None)])

    def test_third_month_averages_rides_not_users(self):
        users = [(1, "A"), (2, "A")]
        rides = [(1, "2026-01-01", 3, 1), (2, "2026-02-01", 3, 1), (3, "2026-03-01", 5, 1),
                 (4, "2026-03-02", 5, 1), (5, "2026-03-03", 5, 1), (6, "2026-01-01", 3, 2),
                 (7, "2026-02-01", 3, 2), (8, "2026-03-01", 1, 2)]
        self.both(users, rides, [("A", 3.0, 4.0)])
        self.check(user_average_query(), users, rides, [("A", 3.0, 3.0)])

    def test_null_rating_keeps_the_month_active(self):
        rides = [(1, "2026-01-01", 2, 1), (2, "2026-02-01", None, 1), (3, "2026-03-01", 4, 1)]
        self.both([(1, "A")], rides, [("A", 2.0, 4.0)])

    def test_all_null_ratings_give_null(self):
        self.both([(1, "A")], [(1, "2026-01-01", None, 1)], [("A", None, None)])

    def test_null_date_is_ignored(self):
        rides = [(1, None, 1, 1), (2, "2026-01-01", 5, 1), (3, "2026-02-01", 3, 1)]
        self.both([(1, "A")], rides, [("A", 5.0, None)])
        self.both([(1, "A")], [(1, None, 1, 1)], [])

    def test_unknown_user_and_null_city(self):
        users = [(1, None), (2, "A")]
        rides = [(1, "2026-01-01", 3, 1), (2, "2026-01-01", 4, 2), (3, "2026-01-01", 1, 99)]
        self.both(users, rides, [(None, 3.0, None), ("A", 4.0, None)])

    def test_fractions_are_not_truncated(self):
        rides = [(1, "2026-01-01", 4, 1), (2, "2026-01-02", 5, 1)]
        self.both([(1, "A")], rides, [("A", 4.5, None)])


class TestVariants(Base):
    def test_user_average_on_example(self):
        self.check(user_average_query(), USERS, RIDES,
                   [("Austin", 4.0, None), ("Phoenix", 3.0, 5.0)])

    def test_calendar_months_on_example(self):
        self.check(calendar_month_query(), USERS, RIDES,
                   [("Austin", 4.0, None), ("Phoenix", 3.5, 2.0)])

    def test_calendar_months_cross_a_year(self):
        rides = [(1, "2025-11-30", 1, 1), (2, "2026-01-01", 5, 1)]
        self.check(calendar_month_query(), [(1, "A")], rides, [("A", 1.0, 5.0)])

    def test_same_users_on_example(self):
        self.check(same_users_query(), USERS, RIDES,
                   [("Austin", None, None), ("Phoenix", 4.0, 5.0)])

    def test_support_counts_on_example(self):
        columns, rows = run(support_counts_query(), USERS, RIDES)
        self.assertEqual(columns, ["city", "first_users", "first_rated_rides",
                                   "third_users", "third_rated_rides"])
        self.assertEqual(rows, [("Austin", 1, 1, 0, 0), ("Phoenix", 2, 4, 1, 1)])

    def test_support_counts_skip_unrated_rides(self):
        users = [(1, "A"), (2, "A")]
        rides = [(1, "2026-01-01", None, 1), (2, "2026-01-01", 4, 2), (3, "2026-01-02", None, 2)]
        self.assertEqual(run(support_counts_query(), users, rides)[1], [("A", 1, 1, 0, 0)])


class TestPythonInput(unittest.TestCase):
    def test_repeated_ids(self):
        with self.assertRaises(ValueError):
            average_ratings_by_active_month([(1, "A"), (1, "B")], [])
        with self.assertRaises(ValueError):
            average_ratings_by_active_month(
                [(1, "A")], [(7, "2026-01-01", 1, 1), (7, "2026-01-02", 1, 1)])

    def test_bad_dates(self):
        arabic_indic = "\u0662\u0660\u0662\u0666-01-01"
        for bad in ("2026-13-01", "2026-02-30", "2026-1-01", "20260101", "2026/01/01",
                    "2026-01/01", arabic_indic, "", 20260101):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                average_ratings_by_active_month([(1, "A")], [(1, bad, 1, 1)])


class TestRandom(Base):
    def test_against_brute_force(self):
        rng = random.Random(62)
        cases = (
            (active_month_rating_query(), "rides"),
            (user_average_query(), "user"),
            (calendar_month_query(), "calendar"),
            (same_users_query(), "same"),
        )
        for trial in range(300):
            users, rides = random_tables(rng)
            with self.subTest(trial=trial):
                for sql, mode in cases:
                    self.check(sql, users, rides, brute(users, rides, mode))
                self.assertRows(average_ratings_by_active_month(users, rides), brute(users, rides))


class TestAdversarial(Base):
    def test_zero_and_negative_user_ids(self):
        users = [(0, "A"), (-1, "A")]
        rides = [(1, "2026-01-01", 2, 0), (2, "2026-01-01", 4, -1), (3, "2026-05-01", 5, -1),
                 (4, "2026-09-01", 1, -1)]
        self.both(users, rides, [("A", 3.0, 1.0)])

    def test_third_month_without_ratings_does_not_borrow_the_fourth(self):
        rides = [(1, "2026-01-01", 2, 1), (2, "2026-02-01", 3, 1), (3, "2026-03-01", None, 1),
                 (4, "2026-04-01", 5, 1)]
        self.both([(1, "A")], rides, [("A", 2.0, None)])

    def test_year_zero_is_not_a_date(self):
        with self.assertRaises(ValueError):
            average_ratings_by_active_month([(1, "A")], [(1, "0000-01-01", 1, 1)])


if __name__ == "__main__":
    unittest.main()
