import math
import random
import sqlite3
import unittest
from collections import defaultdict
from datetime import date, timedelta

from solution import (
    SCHEMA,
    launch_funnel,
    launch_ranking,
    rebuild_user_day,
    subscription_conversion,
    viewer_retention,
    watch_time_percentiles,
    weekly_churn,
    weekly_completion,
)

MOVIES = [(1, "Glass Harbor", "2026-03-06", 6000), (2, "Old Road", "2026-02-01", 3000)]
USERS = [
    (1, "US", "2025-01-10"),
    (2, "US", "2026-02-20"),
    (3, "CA", "2025-01-25"),
    (4, "US", "2026-02-28"),
    (5, "CA", "2026-02-02"),
]
IMPRESSIONS = [
    (1, "2026-03-05 20:00:00", 1, 1, "US", "tv", 1),
    (2, "2026-03-06 09:00:00", 1, 1, "US", "tv", 0),
    (3, "2026-03-06 18:00:00", 1, 1, "US", "tv", 1),
    (4, "2026-03-06 19:00:00", 2, 1, "US", "phone", 1),
    (5, "2026-03-06 20:00:00", 3, 1, "CA", "tv", 1),
    (6, "2026-03-07 10:00:00", 4, 1, "US", "phone", 0),
    (7, "2026-03-07 11:00:00", 5, 1, "CA", "phone", 0),
]
WATCH = [
    (1, "2026-02-01 20:00:00", 1, 2, "s1", "US", "tv", "start", 0),
    (2, "2026-02-01 20:50:00", 1, 2, "s1", "US", "tv", "progress", 3000),
    (3, "2026-03-06 18:01:00", 1, 1, "s2", "US", "tv", "start", 0),
    (4, "2026-03-06 19:01:00", 1, 1, "s2", "US", "tv", "progress", 3600),
    (5, "2026-03-07 08:00:00", 1, 1, "s3", "US", "phone", "start", 0),
    (6, "2026-03-07 08:30:00", 1, 1, "s3", "US", "phone", "progress", 1800),
    (7, "2026-03-06 19:05:00", 2, 1, "s4", "US", "phone", "start", 0),
    (8, "2026-03-06 19:25:00", 2, 1, "s4", "US", "phone", "progress", 1200),
    (9, "2026-03-13 21:00:00", 2, 2, "s5", "US", "phone", "start", 0),
    (10, "2026-03-06 20:05:00", 3, 1, "s6", "CA", "tv", "start", 0),
    (11, "2026-03-06 21:45:00", 3, 1, "s6", "CA", "tv", "progress", 6000),
    (12, "2026-03-14 12:00:00", 4, 1, "s7", "US", "phone", "start", 0),
    (13, "2026-03-14 12:10:00", 4, 1, "s7", "US", "phone", "progress", 600),
]
SUBSCRIPTIONS = [
    (1, "2025-01-10 00:00:00", 1, "start"),
    (2, "2025-01-25 00:00:00", 3, "start"),
    (3, "2026-02-20 00:00:00", 2, "start"),
    (4, "2026-03-02 00:00:00", 2, "cancel"),
    (5, "2026-03-06 19:04:00", 2, "start"),
    (6, "2026-03-08 00:00:00", 3, "upgrade"),
    (7, "2026-03-15 00:00:00", 3, "cancel"),
]


def make_db(movies=(), users=(), impressions=(), watch=(), subscriptions=()):
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    for table, rows in (("movies", movies), ("users", users), ("impressions", impressions),
                        ("watch_events", watch), ("subscription_events", subscriptions)):
        for row in rows:
            conn.execute(f"INSERT INTO {table} VALUES ({', '.join('?' * len(row))})", row)
    conn.commit()
    return conn


def add_days(day, count):
    return (date.fromisoformat(day) + timedelta(days=count)).isoformat()


def week_of(launch, day):
    gap = (date.fromisoformat(day) - date.fromisoformat(launch)).days
    return add_days(launch, gap // 7 * 7)


class DbCase(unittest.TestCase):
    def db(self, *args, **kwargs):
        conn = make_db(*args, **kwargs)
        self.addCleanup(conn.close)
        return conn

    def assertRows(self, got, want):
        self.assertEqual([tuple(row) for row in got], want)


class ExampleTests(DbCase):
    def setUp(self):
        self.conn = self.db(MOVIES, USERS, IMPRESSIONS, WATCH, SUBSCRIPTIONS)

    def test_funnel_by_day_and_country(self):
        self.assertRows(launch_funnel(self.conn, 1), [
            ("2026-03-06", "CA", 1, 1, 1, 1),
            ("2026-03-06", "US", 3, 2, 2, 2),
            ("2026-03-07", "CA", 1, 0, 0, 0),
            ("2026-03-07", "US", 1, 0, 1, 1),
            ("2026-03-14", "US", 0, 0, 1, 1),
        ])

    def test_funnel_by_week_and_device(self):
        self.assertRows(launch_funnel(self.conn, 1, "week", "device"), [
            ("2026-03-06", "phone", 3, 1, 2, 2),
            ("2026-03-06", "tv", 3, 2, 2, 2),
            ("2026-03-13", "phone", 0, 0, 1, 1),
        ])

    def test_funnel_by_week_and_cohort(self):
        self.assertRows(launch_funnel(self.conn, 1, "week", "cohort"), [
            ("2026-03-06", "2025-01", 3, 2, 3, 2),
            ("2026-03-06", "2026-02", 3, 1, 1, 1),
            ("2026-03-13", "2026-02", 0, 0, 1, 1),
        ])

    def test_completion(self):
        # User 1 watched 3600 + 1800 = 5400 seconds, which is exactly 90 percent.
        self.assertRows(weekly_completion(self.conn, 1, "2026-03-20"), [
            ("2026-03-06", "phone", 1, 0, 0.0),
            ("2026-03-06", "tv", 2, 2, 1.0),
            ("2026-03-13", "phone", 1, 0, 0.0),
        ])

    def test_retention(self):
        self.assertRows(viewer_retention(self.conn, 1, "2026-03-14"), [
            ("2026-03-06", "CA", 1, 0.0, 0.0),
            ("2026-03-06", "US", 2, 0.5, 0.5),
            ("2026-03-14", "US", 1, None, None),
        ])

    def test_percentiles(self):
        self.assertRows(watch_time_percentiles(self.conn, 1), [
            ("2026-03-06", "phone", 2, 1200, 1800),
            ("2026-03-06", "tv", 2, 3600, 6000),
            ("2026-03-13", "phone", 1, 600, 600),
        ])

    def test_conversion(self):
        self.assertRows(subscription_conversion(self.conn, 1, "2026-03-20"), [
            ("2026-03-06", "US", 1, 1, 1.0),
            ("2026-03-07", "CA", 1, 0, 0.0),
            ("2026-03-07", "US", 1, 0, 0.0),
        ])

    def test_churn(self):
        self.assertRows(weekly_churn(self.conn, 1, "2026-03-19"), [
            ("2026-02-27", "CA", 1, 0, 0, 0.0),
            ("2026-02-27", "US", 2, 0, 1, 0.5),
            ("2026-03-06", "CA", 1, 1, 0, 0.0),
            ("2026-03-06", "US", 1, 0, 0, 0.0),
            ("2026-03-13", "CA", 1, 0, 1, 1.0),
            ("2026-03-13", "US", 2, 0, 0, 0.0),
        ])

    def test_ranking(self):
        self.assertRows(launch_ranking(self.conn, "2026-03-12"), [
            ("CA", 1, 1, 1, 6000),
            ("US", 1, 1, 2, 6600),
            ("US", 2, 2, 1, 3000),
        ])

    def test_rebuild(self):
        self.assertEqual(rebuild_user_day(self.conn, "2026-03-06"), 3)
        rows = self.conn.execute(
            "SELECT * FROM user_day_watch ORDER BY watch_date, movie_id, user_id").fetchall()
        self.assertRows(rows, [
            ("2026-03-06", 1, 1, "US", "tv", 1, 3600),
            ("2026-03-06", 1, 2, "US", "phone", 1, 1200),
            ("2026-03-06", 1, 3, "CA", "tv", 1, 6000),
        ])


class EdgeTests(DbCase):
    MOVIE = [(1, "M", "2026-03-06", 100), (2, "N", "2026-03-06", 100)]

    def watch_db(self, *rows, **extra):
        """Build a database from (event_time, user_id, event_type, seconds[, movie[, device]])."""
        watch = []
        for number, row in enumerate(rows, 1):
            when, user, kind, seconds = row[:4]
            movie = row[4] if len(row) > 4 else 1
            device = row[5] if len(row) > 5 else "tv"
            watch.append((number, when, user, movie, "s", "US", device, kind, seconds))
        users = [(n, "US", "2025-01-01") for n in range(1, 15)]
        return self.db(self.MOVIE, users, watch=watch, **extra)

    def test_empty_tables(self):
        conn = self.watch_db()
        for rows in (launch_funnel(conn, 1), weekly_completion(conn, 1, "2026-04-01"),
                     viewer_retention(conn, 1, "2026-04-01"), watch_time_percentiles(conn, 1),
                     subscription_conversion(conn, 1, "2026-04-01"),
                     weekly_churn(conn, 1, "2026-04-01"), launch_ranking(conn, "2026-04-01")):
            self.assertRows(rows, [])
        self.assertEqual(rebuild_user_day(conn, "2026-03-06"), 0)

    def test_launch_day_starts_at_midnight(self):
        conn = self.watch_db(("2026-03-05 23:59:59", 1, "start", 0),
                             ("2026-03-06 00:00:00", 2, "start", 0))
        self.assertRows(launch_funnel(conn, 1), [("2026-03-06", "US", 0, 0, 1, 1)])
        self.assertRows(viewer_retention(conn, 1, "2026-03-06"),
                        [("2026-03-06", "US", 1, None, None)])
        self.assertRows(watch_time_percentiles(conn, 1), [("2026-03-06", "tv", 1, 0, 0)])
        self.assertRows(launch_ranking(conn, "2026-03-12"), [("US", 1, 1, 1, 0)])

    def test_week_changes_on_the_eighth_day(self):
        conn = self.watch_db(("2026-03-12 23:59:59", 1, "start", 0),
                             ("2026-03-13 00:00:00", 2, "start", 0))
        self.assertRows(launch_funnel(conn, 1, "week"), [
            ("2026-03-06", "US", 0, 0, 1, 1), ("2026-03-13", "US", 0, 0, 1, 1)])

    def test_impressions_and_starts_do_not_multiply(self):
        views = [(n, "2026-03-06 10:00:00", 1, 1, "US", "tv", 1) for n in range(1, 4)]
        conn = self.watch_db(("2026-03-06 11:00:00", 1, "start", 0),
                             ("2026-03-06 12:00:00", 1, "start", 0), impressions=views)
        self.assertRows(launch_funnel(conn, 1), [("2026-03-06", "US", 3, 3, 2, 1)])

    def test_completion_threshold(self):
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0),
                             ("2026-03-06 11:00:00", 1, "progress", 89),
                             ("2026-03-06 10:00:00", 2, "start", 0),
                             ("2026-03-06 11:00:00", 2, "progress", 90))
        self.assertRows(weekly_completion(conn, 1, "2026-04-01"),
                        [("2026-03-06", "tv", 2, 1, 0.5)])
        self.assertRows(weekly_completion(conn, 1, "2026-04-01", percent=89),
                        [("2026-03-06", "tv", 2, 2, 1.0)])

    def test_completion_period_ends_at_midnight(self):
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0),
                             ("2026-03-12 23:59:59", 1, "progress", 90),
                             ("2026-03-06 10:00:00", 2, "start", 0),
                             ("2026-03-13 00:00:00", 2, "progress", 90))
        self.assertRows(weekly_completion(conn, 1, "2026-03-12"),
                        [("2026-03-06", "tv", 2, 1, 0.5)])
        self.assertRows(weekly_completion(conn, 1, "2026-03-11"), [])

    def test_viewer_without_progress_stays_in_the_denominator(self):
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0))
        self.assertRows(weekly_completion(conn, 1, "2026-04-01"),
                        [("2026-03-06", "tv", 1, 0, 0.0)])

    def test_first_play_tie_goes_to_the_lower_event_id(self):
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0, 1, "tv"),
                             ("2026-03-06 10:00:00", 1, "start", 0, 1, "phone"))
        self.assertRows(weekly_completion(conn, 1, "2026-04-01"),
                        [("2026-03-06", "tv", 1, 0, 0.0)])

    def test_retention_counts_any_movie_once_and_only_starts(self):
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0),
                             ("2026-03-07 10:00:00", 1, "start", 0, 2),
                             ("2026-03-07 12:00:00", 1, "start", 0, 2),
                             ("2026-03-06 10:00:00", 2, "start", 0),
                             ("2026-03-07 00:10:00", 2, "progress", 50),
                             ("2026-03-12 10:00:00", 2, "start", 0),
                             ("2026-03-14 10:00:00", 2, "start", 0))
        self.assertRows(viewer_retention(conn, 1, "2026-03-13"),
                        [("2026-03-06", "US", 2, 0.5, 0.0)])
        self.assertRows(viewer_retention(conn, 1, "2026-03-12"),
                        [("2026-03-06", "US", 2, 0.5, None)])
        self.assertRows(viewer_retention(conn, 1, "2026-03-05"), [])

    def test_nearest_rank_percentiles(self):
        rows = [("2026-03-06 10:00:00", n, "progress", n * 10) for n in range(1, 12)]
        conn = self.watch_db(*rows)
        self.assertRows(watch_time_percentiles(conn, 1), [("2026-03-06", "tv", 11, 60, 100)])
        conn = self.watch_db(*rows[:10])
        self.assertRows(watch_time_percentiles(conn, 1), [("2026-03-06", "tv", 10, 50, 90)])

    def test_conversion_edges(self):
        views = [(n, "2026-03-06 10:00:00", n, 1, "US", "tv", 0) for n in range(1, 7)]
        plans = [
            (1, "2026-03-06 10:00:00", 1, "start"),    # in the same second: converted
            (2, "2026-03-12 23:59:59", 2, "start"),    # last second: converted
            (3, "2026-03-13 00:00:00", 3, "start"),    # one second too late
            (4, "2026-03-06 09:59:59", 4, "start"),    # already a member: not exposed
            (5, "2026-01-01 00:00:00", 5, "start"),    # same second, the higher id decides
            (6, "2026-01-01 00:00:00", 5, "cancel"),
        ]
        conn = self.watch_db(impressions=views, subscriptions=plans)
        self.assertRows(subscription_conversion(conn, 1, "2026-03-12"),
                        [("2026-03-06", "US", 5, 2, 0.4)])
        self.assertRows(subscription_conversion(conn, 1, "2026-03-11"), [])

    def test_churn_edges(self):
        plans = [
            (1, "2026-02-26 23:59:59", 1, "start"),    # a member when the baseline week opens
            (2, "2026-02-27 00:00:00", 2, "start"),    # one second too late for that week
            (3, "2026-03-05 23:59:59", 1, "cancel"),   # last second of the baseline week
            (4, "2026-03-06 00:00:00", 2, "cancel"),   # first second of launch week
            (5, "2026-03-07 00:00:00", 2, "start"),    # a return does not undo the cancel
            (6, "2026-03-08 00:00:00", 2, "cancel"),   # a second cancel counts once
        ]
        conn = self.watch_db(subscriptions=plans)
        self.assertRows(weekly_churn(conn, 1, "2026-03-04"), [])
        baseline = ("2026-02-27", "US", 1, 0, 1, 1.0)
        self.assertRows(weekly_churn(conn, 1, "2026-03-05"), [baseline])
        self.assertRows(weekly_churn(conn, 1, "2026-03-11"), [baseline])
        self.assertRows(weekly_churn(conn, 1, "2026-03-12"),
                        [baseline, ("2026-03-06", "US", 1, 0, 1, 1.0)])

    def test_ranking_ties_and_edges(self):
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0, 1),
                             ("2026-03-12 23:59:59", 1, "start", 0, 2),
                             ("2026-03-13 00:00:00", 2, "start", 0, 2))
        self.assertRows(launch_ranking(conn, "2026-03-12"),
                        [("US", 1, 1, 1, 0), ("US", 1, 2, 1, 0)])
        self.assertRows(launch_ranking(conn, "2026-03-11"), [])
        conn = self.watch_db(("2026-03-06 10:00:00", 1, "progress", 9))
        self.assertRows(launch_ranking(conn, "2026-03-12"), [])

    def test_rebuild_is_repeatable_and_takes_late_events(self):
        conn = self.watch_db(("2026-03-06 00:00:00", 1, "start", 0),
                             ("2026-03-06 23:59:59", 1, "progress", 30),
                             ("2026-03-07 00:00:00", 1, "progress", 40))
        stored = "SELECT watch_date, play_starts, watch_seconds FROM user_day_watch ORDER BY 1"
        self.assertEqual(rebuild_user_day(conn, "2026-03-07"), 1)
        for _ in range(2):
            self.assertEqual(rebuild_user_day(conn, "2026-03-06"), 1)
            self.assertRows(conn.execute(stored).fetchall(),
                            [("2026-03-06", 1, 30), ("2026-03-07", 0, 40)])
        conn.execute("INSERT INTO watch_events VALUES "
                     "(99, '2026-03-06 12:00:00', 1, 1, 's', 'US', 'tv', 'progress', 5)")
        self.assertEqual(rebuild_user_day(conn, "2026-03-06"), 1)
        self.assertRows(conn.execute(stored).fetchall(),
                        [("2026-03-06", 1, 35), ("2026-03-07", 0, 40)])

    def test_failed_rebuild_keeps_the_old_rows(self):
        for mode in ("", None):  # The default mode, and autocommit.
            with self.subTest(mode=mode):
                conn = self.watch_db(("2026-03-06 10:00:00", 1, "start", 0))
                self.assertEqual(rebuild_user_day(conn, "2026-03-06"), 1)
                conn.execute("CREATE TRIGGER broken BEFORE INSERT ON user_day_watch "
                             "BEGIN SELECT RAISE(ABORT, 'broken'); END")
                conn.commit()
                conn.isolation_level = mode
                with self.assertRaises(sqlite3.IntegrityError):
                    rebuild_user_day(conn, "2026-03-06")
                count = conn.execute("SELECT COUNT(*) FROM user_day_watch").fetchone()[0]
                self.assertEqual(count, 1)

    def test_seconds_before_the_first_start_do_not_count(self):
        conn = self.watch_db(("2026-03-06 09:59:59", 1, "progress", 90),
                             ("2026-03-06 10:00:00", 1, "start", 0),
                             ("2026-03-06 11:00:00", 1, "progress", 89))
        self.assertRows(weekly_completion(conn, 1, "2026-04-01"),
                        [("2026-03-06", "tv", 1, 0, 0.0)])

    def test_day_seven_across_a_leap_day_and_a_year_end(self):
        for launch, back in (("2028-02-25", "2028-03-03"), ("2026-12-28", "2027-01-04")):
            with self.subTest(launch=launch):
                watch = [(1, f"{launch} 23:59:59", 1, 1, "s", "US", "tv", "start", 0),
                         (2, f"{back} 00:00:00", 1, 1, "s", "US", "tv", "start", 0)]
                conn = self.db([(1, "M", launch, 100)], [(1, "US", "2025-01-01")], watch=watch)
                self.assertRows(viewer_retention(conn, 1, back), [(launch, "US", 1, 0.0, 1.0)])
                self.assertRows(launch_funnel(conn, 1, "week"),
                                [(launch, "US", 0, 0, 1, 1), (back, "US", 0, 0, 1, 1)])

    def test_bad_arguments(self):
        conn = self.watch_db()
        calls = [lambda m: launch_funnel(conn, m), lambda m: watch_time_percentiles(conn, m),
                 lambda m: weekly_completion(conn, m, "2026-03-20"),
                 lambda m: viewer_retention(conn, m, "2026-03-20"),
                 lambda m: subscription_conversion(conn, m, "2026-03-20"),
                 lambda m: weekly_churn(conn, m, "2026-03-20")]
        for call in calls:
            for movie in (0, -1, 77, True, "1", None, 2 ** 63):
                with self.subTest(movie=movie), self.assertRaises(ValueError):
                    call(movie)
        dated = [lambda d: weekly_completion(conn, 1, d), lambda d: viewer_retention(conn, 1, d),
                 lambda d: subscription_conversion(conn, 1, d), lambda d: weekly_churn(conn, 1, d),
                 lambda d: launch_ranking(conn, d), lambda d: rebuild_user_day(conn, d)]
        for call in dated:
            for day in ("2026-3-6", "2026-02-30", "", None, "2026-03-06 00:00:00",
                        "2026-03-0\u0666"):
                with self.subTest(day=day), self.assertRaises(ValueError):
                    call(day)
        for days in (0, -1, True, 1.5, 3651):
            with self.subTest(days=days):
                with self.assertRaises(ValueError):
                    weekly_completion(conn, 1, "2026-03-20", days=days)
                with self.assertRaises(ValueError):
                    subscription_conversion(conn, 1, "2026-03-20", days=days)
                with self.assertRaises(ValueError):
                    launch_ranking(conn, "2026-03-20", days=days)
        for percent in (0, 101, True, 90.0):
            with self.subTest(percent=percent), self.assertRaises(ValueError):
                weekly_completion(conn, 1, "2026-03-20", percent=percent)
        with self.assertRaises(ValueError):
            launch_funnel(conn, 1, "month")
        with self.assertRaises(ValueError):
            launch_funnel(conn, 1, "day", "country; DROP TABLE users")


class RandomTests(DbCase):
    """Compare each query with plain loops over the raw rows."""

    def random_rows(self, rng):
        times = ["00:00:00", "12:00:00", "23:59:59"]
        launch = "2026-03-06"

        def when(low, high):
            return f"{add_days(launch, rng.randint(low, high))} {rng.choice(times)}"

        movies = [(1, "A", launch, 100), (2, "B", add_days(launch, rng.randint(-5, 5)), 60)]
        users = [(n, rng.choice(["US", "CA"]), rng.choice(["2025-01-31", "2025-02-01"]))
                 for n in range(1, rng.randint(2, 9))]
        views = [(n, when(-3, 18), rng.choice(users)[0], rng.randint(1, 2),
                  rng.choice(["US", "CA"]), rng.choice(["tv", "phone"]), rng.randint(0, 1))
                 for n in range(1, rng.randint(1, 25))]
        watch = []
        for n in range(1, rng.randint(1, 50)):
            kind = rng.choice(["start", "progress"])
            watch.append((n, when(-3, 18), rng.choice(users)[0], rng.randint(1, 2), "s",
                          rng.choice(["US", "CA"]), rng.choice(["tv", "phone"]), kind,
                          0 if kind == "start" else rng.randint(0, 60)))
        plans = [(n, when(-12, 18), rng.choice(users)[0],
                  rng.choice(["start", "upgrade", "cancel"]))
                 for n in range(1, rng.randint(1, 25))]
        return movies, users, views, watch, plans

    @staticmethod
    def first_plays(watch, launch):
        first = {}
        for row in sorted(watch, key=lambda r: (r[1], r[0])):
            if row[3] == 1 and row[7] == "start" and row[1][:10] >= launch:
                first.setdefault(row[2], row)
        return first

    @staticmethod
    def is_member(plans, user, before):
        past = sorted((p[1], p[0], p[3]) for p in plans if p[2] == user and p[1] < before)
        return bool(past) and past[-1][2] != "cancel"

    def brute_funnel(self, movies, users, views, watch, period, dimension):
        launch = movies[0][2]
        cohort = {u[0]: u[2][:7] for u in users}
        out = defaultdict(lambda: [0, 0, 0, set()])

        def cell(when, user, country, device):
            start = when[:10] if period == "day" else week_of(launch, when[:10])
            return out[start, {"country": country, "device": device,
                               "cohort": cohort[user]}[dimension]]

        for _, when, user, movie, country, device, clicked in views:
            if movie == 1 and when[:10] >= launch:
                target = cell(when, user, country, device)
                target[0] += 1
                target[1] += clicked
        for _, when, user, movie, _, country, device, kind, _ in watch:
            if movie == 1 and when[:10] >= launch and kind == "start":
                target = cell(when, user, country, device)
                target[2] += 1
                target[3].add(user)
        return [(*key, a, b, c, len(d)) for key, (a, b, c, d) in sorted(out.items())]

    def brute_completion(self, movies, watch, as_of, days, percent):
        launch, runtime = movies[0][2:]
        out = defaultdict(list)
        for user, row in self.first_plays(watch, launch).items():
            day = row[1][:10]
            if add_days(day, days - 1) > as_of:
                continue
            total = sum(w[8] for w in watch if w[2] == user and w[3] == 1
                        and w[1] >= row[1] and w[1][:10] <= add_days(day, days - 1))
            out[week_of(launch, day), row[6]].append(total / runtime * 100 >= percent - 1e-9)
        return [(*k, len(v), sum(v), sum(v) / len(v)) for k, v in sorted(out.items())]

    def brute_retention(self, movies, users, watch, as_of):
        home = {u[0]: u[1] for u in users}
        active = {(w[2], w[1][:10]) for w in watch if w[7] == "start"}
        out = defaultdict(list)
        for user, row in self.first_plays(watch, movies[0][2]).items():
            if row[1][:10] <= as_of:
                out[row[1][:10], home[user]].append(user)
        result = []
        for (day, country), group in sorted(out.items()):
            rates = [None if add_days(day, gap) > as_of else
                     sum((u, add_days(day, gap)) in active for u in group) / len(group)
                     for gap in (1, 7)]
            result.append((day, country, len(group), *rates))
        return result

    def brute_percentiles(self, movies, watch):
        launch = movies[0][2]
        totals = defaultdict(lambda: defaultdict(int))
        for w in watch:
            if w[3] == 1 and w[1][:10] >= launch:
                totals[week_of(launch, w[1][:10]), w[6]][w[2]] += w[8]
        result = []
        for key, by_user in sorted(totals.items()):
            values = sorted(by_user.values())
            n = len(values)
            result.append((*key, n, values[math.ceil(n / 2) - 1], values[-(-9 * n // 10) - 1]))
        return result

    def brute_conversion(self, movies, views, plans, as_of, days):
        first = {}
        for v in sorted(views, key=lambda r: (r[1], r[0])):
            if v[3] == 1 and v[1][:10] >= movies[0][2]:
                first.setdefault(v[2], v)
        out = defaultdict(list)
        for user, v in first.items():
            last = add_days(v[1][:10], days - 1)
            if last <= as_of and not self.is_member(plans, user, v[1]):
                out[v[1][:10], v[4]].append(any(
                    p[2] == user and p[3] == "start" and p[1] >= v[1] and p[1][:10] <= last
                    for p in plans))
        return [(*k, len(v), sum(v), sum(v) / len(v)) for k, v in sorted(out.items())]

    def brute_churn(self, movies, users, plans, as_of):
        result = []
        start = add_days(movies[0][2], -7)
        while add_days(start, 6) <= as_of:
            for country in ("CA", "US"):
                group = [u[0] for u in users if u[1] == country
                         and self.is_member(plans, u[0], start + " 00:00:00")]
                if group:
                    counts = [len({p[2] for p in plans if p[2] in group and p[3] == kind
                                   and start <= p[1][:10] <= add_days(start, 6)})
                              for kind in ("upgrade", "cancel")]
                    result.append((start, country, len(group), *counts, counts[1] / len(group)))
            start = add_days(start, 7)
        return result

    def brute_ranking(self, movies, watch, as_of, days):
        result = []
        for country in ("CA", "US"):
            found = []
            for movie, _, launch, _ in movies:
                last = add_days(launch, days - 1)
                rows = [w for w in watch if w[3] == movie and w[5] == country
                        and launch <= w[1][:10] <= last]
                viewers = {w[2] for w in rows if w[7] == "start"}
                if viewers and last <= as_of:
                    found.append((movie, len(viewers), sum(w[8] for w in rows)))
            placed = [(country, 1 + sum(o[1] > f[1] for o in found), *f) for f in found]
            result += sorted(placed)
        return result

    def test_against_plain_loops(self):
        rng = random.Random(19)
        for trial in range(250):
            movies, users, views, watch, plans = self.random_rows(rng)
            as_of = add_days("2026-03-06", rng.randint(-3, 25))
            days, percent = rng.randint(1, 9), rng.choice([1, 30, 50, 90, 100])
            conn = make_db(movies, users, views, watch, plans)
            try:
                with self.subTest(trial=trial):
                    for period in ("day", "week"):
                        for dimension in ("country", "device", "cohort"):
                            self.assertRows(
                                launch_funnel(conn, 1, period, dimension),
                                self.brute_funnel(movies, users, views, watch, period, dimension))
                    self.assertRows(weekly_completion(conn, 1, as_of, days, percent),
                                    self.brute_completion(movies, watch, as_of, days, percent))
                    self.assertRows(viewer_retention(conn, 1, as_of),
                                    self.brute_retention(movies, users, watch, as_of))
                    self.assertRows(watch_time_percentiles(conn, 1),
                                    self.brute_percentiles(movies, watch))
                    self.assertRows(subscription_conversion(conn, 1, as_of, days),
                                    self.brute_conversion(movies, views, plans, as_of, days))
                    self.assertRows(weekly_churn(conn, 1, as_of),
                                    self.brute_churn(movies, users, plans, as_of))
                    self.assertRows(launch_ranking(conn, as_of, days),
                                    self.brute_ranking(movies, watch, as_of, days))
                    for day in {w[1][:10] for w in watch}:
                        rebuild_user_day(conn, day)
                    totals = defaultdict(lambda: [0, 0])
                    for w in watch:
                        cell = totals[w[1][:10], w[3], w[2], w[5], w[6]]
                        cell[0] += w[7] == "start"
                        cell[1] += w[8]
                    self.assertRows(
                        conn.execute("SELECT * FROM user_day_watch "
                                     "ORDER BY 1, 2, 3, 4, 5").fetchall(),
                        [(*k, *v) for k, v in sorted(totals.items())])
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
