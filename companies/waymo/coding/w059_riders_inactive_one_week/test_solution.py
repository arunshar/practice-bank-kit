import random
import sqlite3
import unittest
from datetime import date, timedelta

from solution import (
    SCHEMA,
    count_inactive_users,
    count_lapsed_users,
    inactive_users_by_city,
    list_inactive_users,
    split_inactive_users,
)

ALL_QUERIES = (count_inactive_users, list_inactive_users, inactive_users_by_city,
               split_inactive_users, count_lapsed_users)


OPEN = []


def tearDownModule():
    while OPEN:
        OPEN.pop().close()


def database(users, rides):
    """users holds (user_id, city). rides holds (user_id, ride_date)."""
    conn = sqlite3.connect(":memory:")
    OPEN.append(conn)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO users VALUES (?, ?)", users)
    conn.executemany(
        "INSERT INTO rides (ride_date, ride_rating, user_id) VALUES (?, NULL, ?)",
        [(day, user) for user, day in rides])
    return conn


def rows(cursor):
    return [column[0] for column in cursor.description], cursor.fetchall()


def value(cursor):
    return cursor.fetchall()[0][0]


# The table of the example in question.md.
USERS = [(1, "Phoenix"), (2, "Phoenix"), (3, "Austin"),
         (4, "Austin"), (5, "Austin"), (6, "Phoenix")]
RIDES = [(1, "2024-07-03"), (2, "2024-07-01"), (2, "2024-07-07"),
         (3, "2024-06-30"), (3, "2024-07-08"), (5, "2024-07-07 18:30:00"),
         (6, "2024-05-10")]


class ExampleTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(rows(count_inactive_users(database(USERS, RIDES))),
                         (["inactive_user_count"], [(3,)]))

    def test_variants_on_example(self):
        conn = database(USERS, RIDES)
        self.assertEqual(rows(list_inactive_users(conn)),
                         (["user_id"], [(3,), (4,), (6,)]))
        self.assertEqual(rows(inactive_users_by_city(conn)),
                         (["city", "inactive_user_count"], [("Austin", 2), ("Phoenix", 1)]))
        self.assertEqual(rows(split_inactive_users(conn)),
                         (["never_rode_count", "rode_other_days_count"], [(1, 2)]))
        # Only user 3 rode in 06-24 to 06-30 and then stopped.
        self.assertEqual(rows(count_lapsed_users(conn)), (["lapsed_user_count"], [(1,)]))


class EdgeTests(unittest.TestCase):
    def one(self, day, **kwargs):
        return value(count_inactive_users(database([(1, "A")], [(1, day)]), **kwargs))

    def test_range_edges(self):
        for day, inactive in [("2024-06-30", 1), ("2024-06-30 23:59:59", 1),
                              ("2024-07-01", 0), ("2024-07-01 00:00:00", 0),
                              ("2024-07-07", 0), ("2024-07-07 23:59:59", 0),
                              ("2024-07-08", 1), ("2024-07-08 00:00:00", 1)]:
            with self.subTest(day=day):
                self.assertEqual(self.one(day), inactive)

    def test_one_day_range(self):
        self.assertEqual(self.one("2024-07-07", days=1), 0)
        self.assertEqual(self.one("2024-07-06", days=1), 1)

    def test_lapsed_edges(self):
        for day, lapsed in [("2024-06-23", 0), ("2024-06-24", 1), ("2024-06-30", 1),
                            ("2024-07-01", 0), ("2024-07-08", 0)]:
            with self.subTest(day=day):
                conn = database([(1, "A")], [(1, day)])
                self.assertEqual(value(count_lapsed_users(conn)), lapsed)

    def test_empty_tables(self):
        conn = database([], [])
        self.assertEqual(value(count_inactive_users(conn)), 0)
        self.assertEqual(list_inactive_users(conn).fetchall(), [])
        self.assertEqual(inactive_users_by_city(conn).fetchall(), [])
        self.assertEqual(split_inactive_users(conn).fetchall(), [(0, 0)])
        self.assertEqual(value(count_lapsed_users(conn)), 0)

    def test_no_rides(self):
        conn = database([(1, "A"), (2, "B")], [])
        self.assertEqual(value(count_inactive_users(conn)), 2)

    def test_null_and_unknown_riders(self):
        conn = database([(1, "A"), (2, "A")],
                        [(None, "2024-07-02"), (99, "2024-07-02"), (1, "2024-07-02")])
        self.assertEqual(value(count_inactive_users(conn)), 1)
        self.assertEqual(list_inactive_users(conn).fetchall(), [(2,)])

    def test_city_with_zero_and_null_city(self):
        conn = database([(1, "A"), (2, None), (3, None)], [(1, "2024-07-02")])
        self.assertEqual(inactive_users_by_city(conn).fetchall(), [(None, 2), ("A", 0)])

    def test_bad_input(self):
        conn = database([], [])
        bad = [{"days": 0}, {"days": -1}, {"days": True}, {"days": 7.0},
               {"end_date": "20240707"}, {"end_date": "2024-02-30"},
               {"end_date": None}, {"end_date": "2024-07-07 00:00:00"},
               {"end_date": "9999-12-31"}, {"end_date": "0001-01-03"},
               {"days": 10 ** 12}]
        for query in ALL_QUERIES:
            for kwargs in bad:
                with self.subTest(query=query.__name__, kwargs=kwargs):
                    with self.assertRaises(ValueError):
                        query(conn, **kwargs)

    def test_earlier_range_before_year_one(self):
        with self.assertRaises(ValueError):
            count_lapsed_users(database([], []), end_date="0001-01-10")

    def test_schema_rejects_malformed_date(self):
        with self.assertRaises(sqlite3.IntegrityError):
            database([(1, "A")], [(1, "7/1/2024")])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(59)
        base = date(2024, 6, 15)
        for _ in range(300):
            users = [(u, rng.choice(["A", "B", "C", None])) for u in range(rng.randint(0, 8))]
            rides = []
            for _ in range(rng.randint(0, 20)):
                day = (base + timedelta(rng.randint(0, 35))).isoformat()
                if rng.random() < 0.3:
                    day += rng.choice([" 00:00:00", " 12:00:00", " 23:59:59"])
                rides.append((rng.choice([None, 99] + list(range(8))), day))
            end = base + timedelta(rng.randint(10, 30))
            days = rng.randint(1, 10)

            def rode(user, newest_offset, oldest_offset):
                """Offsets count days back from end."""
                return any(u == user and
                           newest_offset <= (end - date.fromisoformat(d[:10])).days <= oldest_offset
                           for u, d in rides)

            inactive = [u for u, _ in users if not rode(u, 0, days - 1)]
            never = [u for u in inactive if all(r != u for r, _ in rides)]
            lapsed = [u for u in inactive if rode(u, days, 2 * days - 1)]
            cities = sorted({c for _, c in users}, key=lambda c: (c is not None, c or ""))
            by_city = [(c, sum(1 for u, x in users if x == c and u in inactive)) for c in cities]

            conn = database(users, rides)
            args = (conn, end.isoformat(), days)
            self.assertEqual(value(count_inactive_users(*args)), len(inactive))
            self.assertEqual(list_inactive_users(*args).fetchall(), [(u,) for u in inactive])
            self.assertEqual(inactive_users_by_city(*args).fetchall(), by_city)
            self.assertEqual(split_inactive_users(*args).fetchall(),
                             [(len(never), len(inactive) - len(never))])
            self.assertEqual(value(count_lapsed_users(*args)), len(lapsed))


class AdversarialTests(unittest.TestCase):
    def test_zero_and_negative_user_ids_and_repeat_rides(self):
        conn = database([(0, "A"), (-1, "A")],
                        [(0, "2024-07-07"), (0, "2024-07-07"), (-1, "2024-06-30")])
        self.assertEqual(list_inactive_users(conn).fetchall(), [(-1,)])
        self.assertEqual(value(count_inactive_users(conn)), 1)

    def test_window_across_a_leap_day(self):
        conn = database([(1, "A"), (2, "A")], [(1, "2024-02-29"), (2, "2024-02-23")])
        self.assertEqual(list_inactive_users(conn, "2024-03-01", 7).fetchall(), [(2,)])

    def test_non_ascii_digits_in_end_date(self):
        with self.assertRaises(ValueError):
            count_inactive_users(database([], []), end_date="\uff12024-07-07")


if __name__ == "__main__":
    unittest.main()
