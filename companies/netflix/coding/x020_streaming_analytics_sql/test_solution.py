"""Tests for x020. The databases are built with plain INSERT statements."""
import datetime
import random
import sqlite3
import unittest

from solution import (
    BoundedDeduper,
    WindowDeduper,
    cancel_subscription,
    change_plan,
    daily_new_subscribers,
    daily_new_subscribers_between,
    first_play_times,
    first_played_titles,
    merge_raw_events,
    open_database,
    plan_at,
    start_subscription,
    top_titles,
)

AS_OF = "2026-03-10 00:00:00"

# (event_id, user_id, title_id, event_ts, ingested_ts, watched_seconds)
EXAMPLE_EVENTS = [
    ("e1", 1, 1, "2026-03-03 00:00:00", "2026-03-03 00:00:05", 600),
    ("e2", 1, 2, "2026-03-02 23:59:59", "2026-03-03 00:00:04", 5000),
    ("e3", 2, 2, "2026-03-05 20:00:00", "2026-03-05 20:00:02", 900),
    ("e3", 2, 2, "2026-03-05 20:00:00", "2026-03-05 20:07:00", 900),
    ("e4", 2, 1, "2026-03-09 21:00:00", "2026-03-09 21:00:01", 500),
    ("e5", 3, 3, "2026-03-10 00:00:00", "2026-03-10 00:00:03", 7000),
]


def add_people_and_titles(conn, users=4, titles=3):
    conn.executemany("INSERT INTO app_user (user_id, country) VALUES (?, 'US')",
                     [(i,) for i in range(1, users + 1)])
    conn.executemany("INSERT INTO title (title_id, title_name) VALUES (?, ?)",
                     [(i, f"Title {i}") for i in range(1, titles + 1)])
    conn.commit()


def add_raw(conn, events):
    conn.executemany(
        "INSERT INTO raw_playback_event (event_id, user_id, title_id, session_id, "
        "event_type, event_ts, ingested_ts, watched_seconds) "
        "VALUES (?, ?, ?, 's', 'heartbeat', ?, ?, ?)", events)
    conn.commit()


def add_subscriptions(conn, rows):
    conn.executemany("INSERT INTO subscription (subscription_id, user_id, started_at) "
                     "VALUES (?, ?, ?)", rows)
    conn.commit()


class DatabaseCase(unittest.TestCase):
    def setUp(self):
        self.conn = open_database()
        self.addCleanup(self.conn.close)

    def count(self, table):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


class SchemaTests(DatabaseCase):
    def test_bad_rows_are_refused(self):
        add_people_and_titles(self.conn)
        bad = [("x", 1, 1, "2026-02-30 00:00:00", AS_OF, 5),
               ("x", 1, 1, "2026-3-1 00:00:00", AS_OF, 5),
               ("x", 1, 1, AS_OF, AS_OF, -1),
               ("x", 1, 1, AS_OF, AS_OF, 1.5)]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(sqlite3.IntegrityError):
                add_raw(self.conn, [row])

    def test_foreign_keys_are_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            add_subscriptions(self.conn, [(1, 99, AS_OF)])


class MergeTests(DatabaseCase):
    def test_repeats_are_loaded_once_and_rerun_adds_nothing(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, EXAMPLE_EVENTS)
        self.assertEqual(merge_raw_events(self.conn), 5)
        self.assertEqual(merge_raw_events(self.conn), 0)
        self.assertEqual(self.count("playback_event"), 5)
        self.assertEqual(self.count("raw_playback_event"), 6)

    def test_repeat_in_a_later_batch(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, EXAMPLE_EVENTS[:3])
        self.assertEqual(merge_raw_events(self.conn), 3)
        add_raw(self.conn, EXAMPLE_EVENTS[3:])
        self.assertEqual(merge_raw_events(self.conn), 2)

    def test_first_ingested_copy_wins(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, [
            ("e", 1, 1, "2026-03-05 00:00:00", "2026-03-05 00:00:09", 20),
            ("e", 1, 1, "2026-03-05 00:00:00", "2026-03-05 00:00:01", 10),
            ("e", 1, 1, "2026-03-05 00:00:00", "2026-03-05 00:00:01", 30),
        ])
        merge_raw_events(self.conn)
        self.assertEqual(top_titles(self.conn, AS_OF), [(1, "Title 1", 10)])

    def test_unknown_title_or_user_waits_in_raw(self):
        add_people_and_titles(self.conn, users=1, titles=1)
        add_raw(self.conn, [("a", 1, 2, "2026-03-05 00:00:00", AS_OF, 7),
                            ("b", 2, 1, "2026-03-05 00:00:00", AS_OF, 8),
                            ("c", 1, 1, "2026-03-05 00:00:00", AS_OF, 9)])
        self.assertEqual(merge_raw_events(self.conn), 1)
        self.conn.execute("INSERT INTO title (title_id, title_name) VALUES (2, 'Late')")
        self.assertEqual(merge_raw_events(self.conn), 1)
        self.assertEqual(top_titles(self.conn, AS_OF), [(1, "Title 1", 9), (2, "Late", 7)])

    def test_empty(self):
        self.assertEqual(merge_raw_events(self.conn), 0)


class PlanHistoryTests(DatabaseCase):
    def setUp(self):
        super().setUp()
        add_people_and_titles(self.conn)
        start_subscription(self.conn, 1, 1, "basic", "2026-03-01 00:00:00")

    def test_history_and_boundaries(self):
        self.assertTrue(change_plan(self.conn, 1, "premium", "2026-03-05 12:00:00"))
        cancel_subscription(self.conn, 1, "2026-03-20 00:00:00")
        expected = {
            "2026-02-28 23:59:59": None,
            "2026-03-01 00:00:00": "basic",
            "2026-03-05 11:59:59": "basic",
            "2026-03-05 12:00:00": "premium",
            "2026-03-19 23:59:59": "premium",
            "2026-03-20 00:00:00": None,
        }
        for moment, plan in expected.items():
            with self.subTest(moment=moment):
                self.assertEqual(plan_at(self.conn, 1, moment), plan)
        self.assertEqual(
            self.conn.execute("SELECT ended_at FROM subscription").fetchall(),
            [("2026-03-20 00:00:00",)])

    def test_same_plan_is_a_no_op(self):
        self.assertFalse(change_plan(self.conn, 1, "basic", "2026-03-05 00:00:00"))
        self.assertEqual(self.count("subscription_plan"), 1)

    def test_return_to_an_old_plan(self):
        change_plan(self.conn, 1, "premium", "2026-03-02 00:00:00")
        change_plan(self.conn, 1, "basic", "2026-03-03 00:00:00")
        self.assertEqual(self.count("subscription_plan"), 3)
        self.assertEqual(plan_at(self.conn, 1, "2026-03-02 05:00:00"), "premium")
        self.assertEqual(plan_at(self.conn, 1, "2026-04-01 00:00:00"), "basic")

    def test_only_the_named_subscription_changes(self):
        start_subscription(self.conn, 2, 2, "basic", "2026-03-01 00:00:00")
        change_plan(self.conn, 1, "premium", "2026-03-02 00:00:00")
        cancel_subscription(self.conn, 1, "2026-03-03 00:00:00")
        self.assertEqual(plan_at(self.conn, 2, "2026-03-04 00:00:00"), "basic")

    def test_bad_changes(self):
        with self.assertRaises(ValueError):
            change_plan(self.conn, 1, "premium", "2026-03-01 00:00:00")  # Zero length.
        with self.assertRaises(ValueError):
            cancel_subscription(self.conn, 1, "2026-02-01 00:00:00")
        with self.assertRaises(ValueError):
            change_plan(self.conn, 77, "premium", "2026-03-02 00:00:00")
        with self.assertRaises(ValueError):
            change_plan(self.conn, 1, "premium", "2026-03-02")
        cancel_subscription(self.conn, 1, "2026-03-02 00:00:00")
        with self.assertRaises(ValueError):
            change_plan(self.conn, 1, "premium", "2026-03-03 00:00:00")

    def test_bad_names_and_ids_change_nothing(self):
        when = "2026-03-02 00:00:00"
        for plan in (None, "", 7):
            with self.subTest(plan=plan):
                with self.assertRaises(ValueError):
                    change_plan(self.conn, 1, plan, when)
                with self.assertRaises(ValueError):
                    start_subscription(self.conn, 5, 2, plan, when)
        for bad in (None, True, "1", 1.0, 2 ** 63, -2 ** 63 - 1):
            with self.subTest(bad=bad):
                for call in (lambda: start_subscription(self.conn, bad, 2, "basic", when),
                             lambda: start_subscription(self.conn, 5, bad, "basic", when),
                             lambda: change_plan(self.conn, bad, "premium", when),
                             lambda: cancel_subscription(self.conn, bad, when),
                             lambda: plan_at(self.conn, bad, when)):
                    with self.assertRaises(ValueError):
                        call()
        self.assertEqual(self.count("subscription"), 1)
        self.assertEqual(plan_at(self.conn, 1, "2026-03-09 00:00:00"), "basic")

    def test_bad_starts(self):
        with self.assertRaises(ValueError):
            start_subscription(self.conn, 1, 2, "basic", "2026-03-01 00:00:00")
        with self.assertRaises(ValueError):
            start_subscription(self.conn, 5, 99, "basic", "2026-03-01 00:00:00")
        with self.assertRaises(ValueError):
            start_subscription(self.conn, 5, 2, "basic", "2026-3-1 00:00:00")
        self.assertEqual(self.count("subscription"), 1)


class DailySubscriberTests(DatabaseCase):
    def load_example(self):
        add_people_and_titles(self.conn)
        start_subscription(self.conn, 1, 1, "basic", "2026-03-01 09:00:00")
        start_subscription(self.conn, 2, 2, "basic", "2026-03-01 23:59:59")
        start_subscription(self.conn, 3, 3, "basic", "2026-03-02 00:00:00")
        change_plan(self.conn, 2, "premium", "2026-03-03 08:00:00")
        cancel_subscription(self.conn, 1, "2026-03-03 10:00:00")
        start_subscription(self.conn, 4, 1, "basic", "2026-03-04 10:00:00")

    def test_example(self):
        self.load_example()
        self.assertEqual(daily_new_subscribers(self.conn),
                         [("2026-03-01", 2), ("2026-03-02", 1), ("2026-03-04", 1)])

    def test_example_first_time_only(self):
        self.load_example()
        self.assertEqual(daily_new_subscribers(self.conn, first_time_only=True),
                         [("2026-03-01", 2), ("2026-03-02", 1)])

    def test_example_with_zero_days(self):
        self.load_example()
        self.assertEqual(
            daily_new_subscribers_between(self.conn, "2026-03-02", "2026-03-05"),
            [("2026-03-02", 1), ("2026-03-03", 0), ("2026-03-04", 1), ("2026-03-05", 0)])

    def test_two_starts_on_one_day_count_once(self):
        add_people_and_titles(self.conn)
        add_subscriptions(self.conn, [(1, 1, "2026-03-01 01:00:00"),
                                      (2, 1, "2026-03-01 05:00:00")])
        self.assertEqual(daily_new_subscribers(self.conn), [("2026-03-01", 1)])
        self.assertEqual(daily_new_subscribers(self.conn, True), [("2026-03-01", 1)])
        self.assertEqual(
            daily_new_subscribers_between(self.conn, "2026-03-01", "2026-03-01"),
            [("2026-03-01", 1)])

    def test_leap_day_and_empty(self):
        self.assertEqual(daily_new_subscribers(self.conn), [])
        self.assertEqual(
            daily_new_subscribers_between(self.conn, "2028-02-28", "2028-03-01"),
            [("2028-02-28", 0), ("2028-02-29", 0), ("2028-03-01", 0)])

    def test_bad_days(self):
        for first, last in [("2026-03-02", "2026-03-01"), ("2026-3-1", "2026-03-02"),
                            ("2026-02-30", "2026-03-02"), (None, "2026-03-02")]:
            with self.subTest(first=first), self.assertRaises(ValueError):
                daily_new_subscribers_between(self.conn, first, last)


class PlaybackReportTests(DatabaseCase):
    def test_example_top_titles(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, EXAMPLE_EVENTS)
        merge_raw_events(self.conn)
        self.assertEqual(top_titles(self.conn, AS_OF),
                         [(1, "Title 1", 1100), (2, "Title 2", 900)])

    def test_example_first_play(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, EXAMPLE_EVENTS)
        merge_raw_events(self.conn)
        self.assertEqual(first_play_times(self.conn),
                         [(1, "2026-03-02 23:59:59"), (2, "2026-03-05 20:00:00"),
                          (3, "2026-03-10 00:00:00")])
        self.assertEqual(first_played_titles(self.conn),
                         [(1, "2026-03-02 23:59:59", 2), (2, "2026-03-05 20:00:00", 2),
                          (3, "2026-03-10 00:00:00", 3)])

    def test_default_limit_is_ten_and_ties(self):
        add_people_and_titles(self.conn, titles=12)
        moment = "2026-03-05 00:00:00"
        # Title 1 has the smallest total, and titles 2 to 12 all share one total.
        add_raw(self.conn, [(f"e{i}", 1, i, moment, moment, 5 if i == 1 else 50)
                            for i in range(12, 0, -1)])
        merge_raw_events(self.conn)
        self.assertEqual([r[0] for r in top_titles(self.conn, AS_OF)], list(range(2, 12)))
        self.assertEqual([r[0] for r in top_titles(self.conn, AS_OF, keep_ties=True)],
                         list(range(2, 13)))
        self.assertEqual(len(top_titles(self.conn, AS_OF, limit=10 ** 30)), 12)

    def test_zero_seconds_are_left_out(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, [("e", 1, 1, "2026-03-05 00:00:00", AS_OF, 0)])
        merge_raw_events(self.conn)
        self.assertEqual(top_titles(self.conn, AS_OF), [])
        self.assertEqual(first_play_times(self.conn), [(1, "2026-03-05 00:00:00")])

    def test_late_arrival_uses_event_time(self):
        add_people_and_titles(self.conn)
        add_raw(self.conn, [
            ("a", 1, 1, "2026-03-08 00:00:00", "2026-03-08 00:00:01", 10),
            ("b", 1, 2, "2026-03-04 00:00:00", "2026-03-20 00:00:00", 20)])
        merge_raw_events(self.conn)
        self.assertEqual(first_play_times(self.conn), [(1, "2026-03-04 00:00:00")])
        self.assertEqual([r[0] for r in top_titles(self.conn, AS_OF)], [2, 1])

    def test_first_title_tie_uses_event_id(self):
        add_people_and_titles(self.conn)
        moment = "2026-03-05 00:00:00"
        add_raw(self.conn, [("b", 1, 1, moment, moment, 1), ("a", 1, 3, moment, moment, 1)])
        merge_raw_events(self.conn)
        self.assertEqual(first_played_titles(self.conn), [(1, moment, 3)])

    def test_bad_arguments(self):
        for kwargs in [{"as_of": "2026-03-10"}, {"as_of": None}, {"days": 0},
                       {"days": -7}, {"days": True}, {"days": 10 ** 9},
                       {"days": 10 ** 7}, {"limit": 0}, {"limit": -1}, {"limit": 2.0}]:
            arguments = {"as_of": AS_OF, **kwargs}
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                top_titles(self.conn, **arguments)


class RandomReportTests(unittest.TestCase):
    def test_against_plain_loops(self):
        rng = random.Random(20)
        origin = datetime.datetime(2026, 3, 1)

        def stamp(hours):
            return (origin + datetime.timedelta(hours=hours)).isoformat(sep=" ")

        for _ in range(120):
            conn = open_database()
            add_people_and_titles(conn, users=5, titles=6)
            events = {f"e{i}": (rng.randint(1, 5), rng.randint(1, 6),
                                stamp(rng.randint(0, 240)), rng.randint(0, 4))
                      for i in range(rng.randint(0, 40))}
            raw = [(key, user, title, when, stamp(300 + rng.randint(0, 9)), seconds)
                   for key, (user, title, when, seconds) in events.items()
                   for _ in range(rng.randint(1, 3))]
            rng.shuffle(raw)
            cut = rng.randint(0, len(raw))
            add_raw(conn, raw[:cut])
            added = merge_raw_events(conn)
            add_raw(conn, raw[cut:])
            self.assertEqual(added + merge_raw_events(conn), len(events))

            end, days = rng.randint(0, 260), rng.randint(1, 8)
            totals, first = {}, {}
            for key, (user, title, when, seconds) in events.items():
                if stamp(end - 24 * days) <= when < stamp(end):
                    totals[title] = totals.get(title, 0) + seconds
                first[user] = min(first.get(user, (when, key, title)), (when, key, title))
            ordered = sorted(((t, f"Title {t}", s) for t, s in totals.items() if s > 0),
                             key=lambda row: (-row[2], row[0]))
            limit = rng.randint(1, 5)
            self.assertEqual(top_titles(conn, stamp(end), days, limit), ordered[:limit])
            with_ties = [row for row in ordered
                         if sum(other[2] > row[2] for other in ordered) < limit]
            self.assertEqual(top_titles(conn, stamp(end), days, limit, True), with_ties)
            self.assertEqual(first_play_times(conn),
                             [(u, first[u][0]) for u in sorted(first)])
            self.assertEqual(first_played_titles(conn),
                             [(u, first[u][0], first[u][2]) for u in sorted(first)])

            starts = [(i, rng.randint(1, 5), stamp(rng.randint(0, 120)))
                      for i in range(rng.randint(0, 12))]
            add_subscriptions(conn, starts)
            by_day, first_day = {}, {}
            for _, user, when in starts:
                by_day.setdefault(when[:10], set()).add(user)
                first_day[user] = min(first_day.get(user, when[:10]), when[:10])
            self.assertEqual(daily_new_subscribers(conn),
                             [(d, len(by_day[d])) for d in sorted(by_day)])
            newcomers = list(first_day.values())
            self.assertEqual(daily_new_subscribers(conn, True),
                             [(d, newcomers.count(d)) for d in sorted(set(newcomers))])
            days_shown = [f"2026-03-{d:02d}" for d in range(1, 8)]
            self.assertEqual(
                daily_new_subscribers_between(conn, days_shown[0], days_shown[-1]),
                [(d, len(by_day.get(d, ()))) for d in days_shown])
            conn.close()


class DeduperTests(unittest.TestCase):
    def test_example_window(self):
        deduper = WindowDeduper(3600)
        calls = [("a", 0), ("b", 10), ("a", 1800), ("a", 3599), ("a", 3600), ("b", 3601)]
        self.assertEqual([deduper.accept(*call) for call in calls],
                         [True, True, False, False, True, False])

    def test_example_bounded(self):
        deduper = BoundedDeduper(2, 3600)
        calls = [("a", 0), ("b", 1), ("a", 2), ("c", 3), ("b", 4)]
        self.assertEqual([deduper.accept(*call) for call in calls],
                         [True, True, False, True, True])
        self.assertEqual(deduper.early_evictions, 2)
        self.assertEqual(len(deduper), 2)

    def test_bounded_repeat_restarts_the_lifetime(self):
        deduper = BoundedDeduper(5, 10)
        calls = [("a", 0), ("a", 9), ("a", 18), ("a", 28)]
        self.assertEqual([deduper.accept(*call) for call in calls],
                         [True, False, False, True])

    def test_expired_ids_are_released_and_are_not_early(self):
        window, bounded = WindowDeduper(10), BoundedDeduper(3, 10)
        for i in range(1000):
            self.assertTrue(window.accept(f"w{i}", i * 5))
            self.assertTrue(bounded.accept(f"b{i}", i * 5))
            self.assertLessEqual(len(window), 2)
            self.assertLessEqual(len(bounded), 2)
        self.assertEqual(bounded.early_evictions, 0)

    def test_full_cache_with_expired_id_is_not_early(self):
        deduper = BoundedDeduper(1, 10)
        self.assertTrue(deduper.accept("a", 0))
        self.assertTrue(deduper.accept("b", 10))
        self.assertEqual(deduper.early_evictions, 0)

    def test_fractions_and_negative_times(self):
        for deduper in (WindowDeduper(0.5), BoundedDeduper(2, 0.5)):
            calls = [("a", -1.0), ("a", -0.75), ("a", -0.25), ("a", 0)]
            self.assertEqual([deduper.accept(*call) for call in calls],
                             [True, False, True, False])

    def test_repeat_in_a_full_cache_drops_nothing(self):
        deduper = BoundedDeduper(1, 10)
        self.assertEqual([deduper.accept("a", 0), deduper.accept("a", 1)], [True, False])
        self.assertEqual(deduper.early_evictions, 0)

    def test_bad_arguments(self):
        nan, inf = float("nan"), float("inf")
        for value in (0, -1, nan, inf, True, "5", None, 10 ** 400):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    WindowDeduper(value)
                with self.assertRaises(ValueError):
                    BoundedDeduper(1, value)
        for value in (0, -1, 1.5, True):
            with self.subTest(capacity=value), self.assertRaises(ValueError):
                BoundedDeduper(value, 10)
        for deduper in (WindowDeduper(10), BoundedDeduper(2, 10)):
            deduper.accept("a", 5)
            for event_id, now in [("", 6), (None, 6), ("b", 4), ("b", nan), ("b", inf),
                                  ("b", "6"), ("b", None), ("b", True), ("b", 10 ** 400)]:
                with self.subTest(event_id=event_id, now=now), \
                        self.assertRaises(ValueError):
                    deduper.accept(event_id, now)
            self.assertFalse(deduper.accept("a", 5))  # A refused call changes nothing.

    def test_random_against_full_history(self):
        rng = random.Random(2020)
        for _ in range(400):
            span, capacity = rng.randint(1, 8), rng.randint(1, 5)
            window, roomy = WindowDeduper(span), BoundedDeduper(100, span)
            tight = BoundedDeduper(capacity, span)
            accepted, sightings, now = {}, {}, 0
            tight_ids = []  # (id, last sighting), least recent first.
            early = 0
            for _ in range(50):
                now += rng.choice((0, 0, 1, 1, 2, 5))
                key = rng.choice("abcdefg")
                is_new = key not in accepted or now - accepted[key] >= span
                if is_new:
                    accepted[key] = now
                self.assertEqual(window.accept(key, now), is_new)
                self.assertEqual(len(window),
                                 sum(now - t < span for t in accepted.values()))

                fresh = key not in sightings or now - sightings[key] >= span
                sightings[key] = now
                self.assertEqual(roomy.accept(key, now), fresh)

                tight_ids = [(k, t) for k, t in tight_ids if now - t < span]
                known = any(k == key for k, _ in tight_ids)
                tight_ids = [(k, t) for k, t in tight_ids if k != key] + [(key, now)]
                if len(tight_ids) > capacity:
                    tight_ids.pop(0)
                    early += 1
                self.assertEqual(tight.accept(key, now), not known)
                self.assertEqual(tight.early_evictions, early)
                self.assertEqual(len(tight), len(tight_ids))
            self.assertEqual(roomy.early_evictions, 0)


if __name__ == "__main__":
    unittest.main()
