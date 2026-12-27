import os
import random
import sqlite3
import unittest

from solution import (
    TIME_PER_USER_SQL,
    UNIQUE_USERS_SQL,
    average_time_on_site,
    time_on_site_per_user,
    unique_users_per_activity,
)


def rec(user_id, clock, activity, date="2024-07-26"):
    return {"user_id": user_id, "timestamp": f"{date} {clock}", "activity": activity}


SOURCE = [
    rec(1, "10:00:00", "login"),
    rec(2, "10:05:00", "login"),
    rec(1, "10:10:00", "view"),
    rec(1, "10:15:00", "purchase"),
    rec(2, "10:20:00", "view"),
    rec(3, "10:25:00", "login"),
    rec(1, "10:30:00", "logout"),
]


def one_user(*pairs):
    """Records for user 1 from (second offset, activity) pairs."""
    return [rec(1, f"00:{s // 60:02d}:{s % 60:02d}", a) for s, a in pairs]


def run_sql(query, records):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE events (user_id INTEGER, ts TEXT, activity TEXT)")
    db.executemany(
        "INSERT INTO events VALUES (?, ?, ?)",
        [(r["user_id"], r["timestamp"], r["activity"]) for r in records],
    )
    rows = dict(db.execute(query).fetchall())
    db.close()
    return rows


def brute_times(events, horizon):
    """Walk every second. events is a list of (user, second, activity)."""
    result = {}
    for user in {u for u, _, _ in events}:
        seen = {(s, a) for u, s, a in events if u == user}
        start, total = None, None
        for second in range(horizon):
            came = (second, "login") in seen
            left = (second, "logout") in seen
            if start is not None and left:
                total = (total or 0) + second - start
                start, left = None, False
            if start is None and came:
                start = second
                if left:
                    total = total or 0
                    start = None
        if total is not None:
            result[user] = total
    return result


class ExampleTests(unittest.TestCase):
    def test_source_records(self):
        self.assertEqual(
            unique_users_per_activity(SOURCE),
            {"login": 3, "view": 2, "purchase": 1, "logout": 1},
        )
        self.assertEqual(time_on_site_per_user(SOURCE), {1: 1800})
        self.assertEqual(average_time_on_site(SOURCE), 1800.0)
        self.assertEqual(average_time_on_site(SOURCE, count_all_users=True), 600.0)

    def test_two_sessions(self):
        records = [
            rec(1, "09:00:00", "login"),
            rec(1, "09:10:00", "logout"),
            rec(1, "12:00:00", "login"),
            rec(1, "12:05:00", "logout"),
        ]
        self.assertEqual(time_on_site_per_user(records), {1: 900})

    def test_messy_log(self):
        records = [
            rec(7, "10:20:00", "logout"),
            rec(7, "10:05:00", "login"),
            rec(7, "10:00:00", "login"),
        ]
        self.assertEqual(average_time_on_site(records), 1200.0)


class RuleTests(unittest.TestCase):
    def check(self, records, expected):
        self.assertEqual(time_on_site_per_user(records), expected)
        self.assertEqual(run_sql(TIME_PER_USER_SQL, records), expected)

    def test_empty(self):
        self.assertEqual(unique_users_per_activity([]), {})
        self.assertEqual(average_time_on_site([]), 0.0)
        self.assertEqual(average_time_on_site([], count_all_users=True), 0.0)
        self.check([], {})

    def test_no_finished_session(self):
        records = one_user((5, "login"), (9, "view"))
        self.check(records, {})
        self.assertEqual(average_time_on_site(records), 0.0)
        self.assertEqual(average_time_on_site(records, count_all_users=True), 0.0)

    def test_stray_logout_is_ignored(self):
        self.check(one_user((1, "logout"), (5, "login"), (9, "logout")), {1: 4})
        self.check(one_user((5, "login"), (9, "logout"), (30, "logout")), {1: 4})

    def test_trailing_login_adds_nothing(self):
        self.check(one_user((0, "login"), (10, "logout"), (20, "login")), {1: 10})

    def test_touching_sessions(self):
        records = one_user((0, "login"), (10, "logout"), (10, "login"), (15, "logout"))
        self.check(records, {1: 15})
        self.check(records[::-1], {1: 15})

    def test_reopened_at_same_second_and_never_closed(self):
        self.check(one_user((0, "login"), (10, "logout"), (10, "login")), {1: 10})

    def test_zero_length_session(self):
        records = one_user((5, "logout"), (5, "login")) + [rec(2, "00:00:00", "view")]
        self.check(records, {1: 0})
        self.assertEqual(average_time_on_site(records), 0.0)
        # The zero-length session is closed, so a later logout has no partner.
        self.check(records + one_user((50, "logout")), {1: 0})

    def test_zero_length_user_is_counted(self):
        records = one_user((5, "login"), (5, "logout")) + [
            rec(2, "00:00:00", "login"),
            rec(2, "00:01:00", "logout"),
        ]
        self.assertEqual(average_time_on_site(records), 30.0)

    def test_duplicates(self):
        records = one_user((0, "login"), (10, "logout"))
        self.check(records * 3, {1: 10})
        self.assertEqual(unique_users_per_activity(records * 3), {"login": 1, "logout": 1})

    def test_across_days_and_leap_day(self):
        records = [
            rec(1, "23:59:00", "login", "2024-02-28"),
            rec(1, "00:01:00", "logout", "2024-03-01"),
        ]
        self.check(records, {1: 86400 + 120})

    def test_before_1970(self):
        records = [
            rec(1, "10:00:00", "login", "1969-01-01"),
            rec(1, "10:00:07", "logout", "1969-01-01"),
        ]
        self.check(records, {1: 7})

    def test_zero_and_negative_ids_and_case(self):
        records = [rec(0, "00:00:00", "Login"), rec(-4, "00:00:01", "login")]
        self.assertEqual(unique_users_per_activity(records), {"Login": 1, "login": 1})
        self.check(records + [rec(0, "00:00:09", "logout")], {})

    def test_accepts_a_one_shot_iterator(self):
        self.assertEqual(average_time_on_site(iter(SOURCE), count_all_users=True), 600.0)
        self.assertEqual(unique_users_per_activity(iter(SOURCE))["login"], 3)

    def test_bad_records(self):
        good = rec(1, "10:00:00", "login")
        bad = [
            {"user_id": 1, "activity": "login"},
            {**good, "user_id": "1"},
            {**good, "user_id": True},
            {**good, "activity": ""},
            {**good, "activity": None},
            {**good, "timestamp": 100},
            {**good, "timestamp": "2024-07-26T10:00:00"},
            {**good, "timestamp": "2024-7-26 10:00:00"},
            {**good, "timestamp": "2024-07-26 10:00:00\n"},
            {**good, "timestamp": "2024-13-01 10:00:00"},
            {**good, "timestamp": "2023-02-29 10:00:00"},
            {**good, "timestamp": "2024-07-26 24:00:00"},
            {**good, "timestamp": "\u0662\u0660\u0662\u0664-07-26 10:00:00"},
            None,
        ]
        functions = (
            unique_users_per_activity,
            time_on_site_per_user,
            average_time_on_site,
        )
        for record in bad:
            for function in functions:
                with self.subTest(record=record, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([record])


class AdversarialTests(unittest.TestCase):
    def test_join_in_solution_notes(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solution.md")
        with open(path, encoding="utf-8") as handle:
            blocks = handle.read().split("```sql\n")[1:]
        join = [b.split("```")[0] for b in blocks if "LEFT JOIN" in b]
        self.assertEqual(len(join), 1)
        query = f"WITH per_user AS ({TIME_PER_USER_SQL}) " + join[0].strip().rstrip(";")
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE events (user_id INTEGER, ts TEXT, activity TEXT)")
        db.executemany(
            "INSERT INTO events VALUES (:user_id, :timestamp, :activity)", SOURCE
        )
        self.assertEqual(db.execute(query).fetchone()[0], 600.0)
        db.close()

    def test_three_events_in_the_closing_second_of_a_new_year(self):
        records = [
            rec(1, "23:59:59", "login", "2024-12-31"),
            rec(1, "00:00:00", "logout", "2025-01-01"),
            rec(1, "00:00:00", "login", "2025-01-01"),
            rec(1, "00:00:00", "logout", "2025-01-01"),
        ]
        self.assertEqual(time_on_site_per_user(records), {1: 1})
        self.assertEqual(run_sql(TIME_PER_USER_SQL, records), {1: 1})

    def test_year_zero_and_huge_id(self):
        with self.assertRaises(ValueError):
            time_on_site_per_user([rec(1, "00:00:00", "login", "0000-01-01")])
        big = 2**62
        records = [rec(big, "00:00:00", "login"), rec(big, "00:00:02", "logout")]
        self.assertEqual(time_on_site_per_user(records), {big: 2})


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(111)
        horizon = 12
        kinds = ["login", "logout", "view", "purchase"]
        for _ in range(1500):
            events = [
                (rng.randrange(1, 4), rng.randrange(horizon), rng.choice(kinds))
                for _ in range(rng.randrange(0, 16))
            ]
            records = [rec(u, f"00:00:{s:02d}", a) for u, s, a in events]
            times = brute_times(events, horizon)
            users = {u for u, _, _ in events}
            counts = {
                a: len({u for u, _, b in events if b == a}) for _, _, a in events
            }
            self.assertEqual(unique_users_per_activity(records), counts, events)
            self.assertEqual(time_on_site_per_user(records), times, events)
            self.assertEqual(run_sql(UNIQUE_USERS_SQL, records), counts, events)
            self.assertEqual(run_sql(TIME_PER_USER_SQL, records), times, events)
            total = sum(times.values())
            self.assertAlmostEqual(
                average_time_on_site(records), total / len(times) if times else 0.0
            )
            self.assertAlmostEqual(
                average_time_on_site(records, count_all_users=True),
                total / len(users) if users else 0.0,
            )


if __name__ == "__main__":
    unittest.main()
