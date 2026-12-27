"""Tests for a032. Run with: practicebank test a032 --target solution"""

import random
import unittest

from solution import TimestampedVisitLog, VisitLog


def brute_force(events):
    """events is a list of (timestamp, user) in recording order."""
    users = [user for _, user in events]
    single = [
        (timestamp, position, user)
        for position, (timestamp, user) in enumerate(events)
        if users.count(user) == 1
    ]
    return [user for _, _, user in sorted(single)]


def log_of(users):
    log = VisitLog()
    for user in users:
        log.record_login(user)
    return log


def timed_log_of(events):
    log = TimestampedVisitLog()
    for timestamp, user in events:
        log.record_login(user, timestamp)
    return log


class VisitLogTest(unittest.TestCase):
    def test_example_1(self):
        log = VisitLog()
        self.assertIsNone(log.earliest_single_visit_user())
        for user in ("ana", "bo", "cy"):
            log.record_login(user)
        self.assertEqual(log.earliest_single_visit_user(), "ana")
        log.record_login("ana")
        self.assertEqual(log.earliest_single_visit_user(), "bo")
        log.record_login("cy")
        self.assertEqual(log.earliest_single_visit_users(5), ["bo"])
        log.record_login("bo")
        self.assertIsNone(log.earliest_single_visit_user())

    def test_example_2_third_login_does_not_bring_user_back(self):
        log = log_of(["ana", "ana", "ana", "bo"])
        self.assertEqual(log.earliest_single_visit_user(), "bo")
        self.assertEqual(log.earliest_single_visit_users(9), ["bo"])

    def test_empty_log(self):
        log = VisitLog()
        self.assertIsNone(log.earliest_single_visit_user())
        self.assertEqual(log.earliest_single_visit_users(3), [])

    def test_removal_from_the_middle_keeps_order(self):
        log = log_of(["a", "b", "c", "d", "c"])
        self.assertEqual(log.earliest_single_visit_users(4), ["a", "b", "d"])

    def test_count_boundaries(self):
        log = log_of(["z", "y", "x"])
        self.assertEqual(log.earliest_single_visit_users(0), [])
        self.assertEqual(log.earliest_single_visit_users(1), ["z"])
        self.assertEqual(log.earliest_single_visit_users(2), ["z", "y"])
        self.assertEqual(log.earliest_single_visit_users(3), ["z", "y", "x"])
        self.assertEqual(log.earliest_single_visit_users(4), ["z", "y", "x"])
        self.assertEqual(log.earliest_single_visit_users(10**30), ["z", "y", "x"])

    def test_queries_do_not_change_the_log(self):
        log = log_of(["a", "b"])
        for _ in range(3):
            self.assertEqual(log.earliest_single_visit_user(), "a")
            self.assertEqual(log.earliest_single_visit_users(2), ["a", "b"])

    def test_ids_are_compared_exactly(self):
        log = log_of(["Ana", "ana", " ana"])
        self.assertEqual(
            log.earliest_single_visit_users(3), ["Ana", "ana", " ana"]
        )

    def test_invalid_input_raises_and_changes_nothing(self):
        log = log_of(["a"])
        for bad_user in ("", None, 7, ["a"]):
            with self.assertRaises(ValueError):
                log.record_login(bad_user)
        for bad_count in (-1, 1.0, "1", None, True):
            with self.assertRaises(ValueError):
                log.earliest_single_visit_users(bad_count)
        self.assertEqual(log.earliest_single_visit_users(5), ["a"])

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(300):
            names = [f"u{i}" for i in range(rng.randint(1, 12))]
            log = VisitLog()
            events = []
            for time in range(rng.randint(0, 25)):
                user = rng.choice(names)
                log.record_login(user)
                events.append((time, user))
                expected = brute_force(events)
                self.assertEqual(
                    log.earliest_single_visit_user(),
                    expected[0] if expected else None,
                )
                count = rng.randint(0, 13)
                self.assertEqual(
                    log.earliest_single_visit_users(count), expected[:count]
                )

    def test_removed_user_at_each_place(self):
        for gone, left in (("a", ["b", "c"]), ("b", ["a", "c"]), ("c", ["a", "b"])):
            log = log_of(["a", "b", "c", gone, gone, gone])
            self.assertEqual(log.earliest_single_visit_users(3), left)
            log.record_login("d")
            self.assertEqual(log.earliest_single_visit_users(9), left + ["d"])

    def test_look_alike_digits_are_different_users(self):
        # ASCII 1, Arabic-Indic 1 and fullwidth 1 all equal 1 under int().
        users = ["1", "\u0661", "\uff11"]
        self.assertEqual(log_of(users).earliest_single_visit_users(3), users)

    def test_many_users_leave_from_the_front(self):
        size = 100_000
        log = log_of(str(i) for i in range(size))
        for i in range(size - 1):
            log.record_login(str(i))
            self.assertEqual(log.earliest_single_visit_user(), str(i + 1))
        log.record_login(str(size - 1))
        self.assertIsNone(log.earliest_single_visit_user())


class TimestampedVisitLogTest(unittest.TestCase):
    def test_late_event_becomes_the_earliest(self):
        log = timed_log_of([(50, "a"), (40, "b")])
        self.assertEqual(log.earliest_single_visit_user(), "b")
        log.record_login("c", -3)
        self.assertEqual(log.earliest_single_visit_users(3), ["c", "b", "a"])

    def test_late_event_can_be_the_second_login(self):
        log = timed_log_of([(50, "a"), (60, "b"), (10, "a")])
        self.assertEqual(log.earliest_single_visit_user(), "b")

    def test_equal_timestamps_use_recording_order(self):
        log = timed_log_of([(5, "z"), (5, "a"), (5, "m")])
        self.assertEqual(log.earliest_single_visit_users(3), ["z", "a", "m"])
        self.assertEqual(log.earliest_single_visit_user(), "z")

    def test_same_user_same_timestamp_is_two_logins(self):
        log = timed_log_of([(5, "a"), (5, "a")])
        self.assertIsNone(log.earliest_single_visit_user())
        self.assertEqual(log.earliest_single_visit_users(2), [])
        log.record_login("a", 1)
        self.assertIsNone(log.earliest_single_visit_user())

    def test_queries_do_not_change_the_log(self):
        log = timed_log_of([(3, "c"), (1, "a"), (2, "b"), (1, "a")])
        for _ in range(3):
            self.assertEqual(log.earliest_single_visit_users(1), ["b"])
            self.assertEqual(log.earliest_single_visit_users(9), ["b", "c"])
            self.assertEqual(log.earliest_single_visit_user(), "b")

    def test_repeat_between_queries_of_a_pushed_back_entry(self):
        log = timed_log_of([(0, "a"), (-1, "b"), (0, "c")])
        self.assertEqual(log.earliest_single_visit_users(3), ["b", "a", "c"])
        log.record_login("a", 10**20)
        self.assertEqual(log.earliest_single_visit_users(3), ["b", "c"])
        log.record_login("b", -(10**20))
        self.assertEqual(log.earliest_single_visit_user(), "c")
        self.assertEqual(log.earliest_single_visit_users(10**30), ["c"])

    def test_empty_and_zero_count(self):
        log = TimestampedVisitLog()
        self.assertIsNone(log.earliest_single_visit_user())
        self.assertEqual(log.earliest_single_visit_users(2), [])
        log.record_login("a", 0)
        self.assertEqual(log.earliest_single_visit_users(0), [])

    def test_invalid_input_raises_and_changes_nothing(self):
        log = timed_log_of([(1, "a")])
        for user, timestamp in (
            ("", 1), (None, 1), (7, 1), ("b", 1.5), ("a", "2"), ("a", None),
            ("a", True),
        ):
            with self.assertRaises(ValueError):
                log.record_login(user, timestamp)
        for bad_count in (-1, 2.0, None, False):
            with self.assertRaises(ValueError):
                log.earliest_single_visit_users(bad_count)
        self.assertEqual(log.earliest_single_visit_users(5), ["a"])

    def test_random_against_brute_force(self):
        rng = random.Random(3232)
        for _ in range(300):
            names = [f"u{i}" for i in range(rng.randint(1, 12))]
            log = TimestampedVisitLog()
            events = []
            for _ in range(rng.randint(0, 25)):
                user = rng.choice(names)
                timestamp = rng.randint(-4, 4)  # a small range forces ties
                log.record_login(user, timestamp)
                events.append((timestamp, user))
                expected = brute_force(events)
                count = rng.randint(0, 13)
                self.assertEqual(
                    log.earliest_single_visit_users(count), expected[:count]
                )
                self.assertEqual(
                    log.earliest_single_visit_user(),
                    expected[0] if expected else None,
                )


if __name__ == "__main__":
    unittest.main()
