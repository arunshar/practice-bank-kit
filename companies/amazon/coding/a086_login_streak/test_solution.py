import random
import unittest
from datetime import date, timedelta

from solution import (
    Streak,
    StreakTracker,
    current_streak,
    longest_login_streak,
    longest_streak_by_user,
    longest_streak_details,
    longest_streak_with_missed_days,
)

EXAMPLE_1 = [
    ("ana", "2026-05-03"),
    ("ana", "2026-05-01"),
    ("ana", "2026-05-02"),
    ("ana", "2026-05-05"),
    ("ben", "2026-05-04"),
    ("ben", "2026-05-05"),
]

BAD_DATES = [
    "", "2026-5-03", "20260503", "2026-W18-7", "2026/05/03", "2026-02-30",
    "2027-02-29", "2026-13-01", "2026-00-10", "0000-01-01", " 2026-05-03",
    "2026-05-03T00:00", "2026-05-0\u0663", "-026-05-03", None, 20260503,
]


def logins(user, *dates):
    return [(user, d) for d in dates]


def brute_runs(records, missed=0):
    """Every (user, first, last, login count) run, by walking the calendar."""
    if not records:
        return []
    present = set(records)
    low = date.fromisoformat(min(d for _, d in records))
    high = date.fromisoformat(max(d for _, d in records))
    runs = []
    for user in {u for u, _ in records}:
        first = last = None
        count = absent = 0
        day = low
        while day <= high:
            if (user, day.isoformat()) in present:
                if first is None:
                    first, count = day, 0
                last, count, absent = day, count + 1, 0
            elif first is not None:
                absent += 1
                if absent > missed:
                    runs.append((user, first.isoformat(), last.isoformat(), count))
                    first = None
            day += timedelta(days=1)
        if first is not None:
            runs.append((user, first.isoformat(), last.isoformat(), count))
    return runs


def random_records(rng):
    start = date(2027, 12, 20) + timedelta(days=rng.randrange(80))
    span = rng.randint(1, 25)
    return [
        (rng.choice("abc"), (start + timedelta(days=rng.randrange(span))).isoformat())
        for _ in range(rng.randrange(40))
    ]


class BaseTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(longest_login_streak(EXAMPLE_1), 3)

    def test_example_2_same_day_twice(self):
        self.assertEqual(longest_login_streak(logins("ana", "2026-05-03", "2026-05-03")), 1)

    def test_example_3_leap_year(self):
        self.assertEqual(
            longest_login_streak(logins("ana", "2028-02-28", "2028-02-29", "2028-03-01")), 3)
        self.assertEqual(longest_login_streak(logins("ana", "2028-02-28", "2028-03-01")), 1)

    def test_example_4_common_year(self):
        self.assertEqual(longest_login_streak(logins("ana", "2027-02-28", "2027-03-01")), 2)

    def test_example_5_year_boundary(self):
        self.assertEqual(longest_login_streak(logins("ana", "2026-12-31", "2027-01-01")), 2)

    def test_example_6_empty(self):
        self.assertEqual(longest_login_streak([]), 0)

    def test_one_missed_day_resets(self):
        self.assertEqual(longest_login_streak(logins("ana", "2026-05-01", "2026-05-03")), 1)

    def test_users_do_not_share_runs(self):
        self.assertEqual(longest_login_streak([("a", "2026-05-01"), ("b", "2026-05-02")]), 1)

    def test_user_ids_are_exact(self):
        self.assertEqual(longest_login_streak([("Ana", "2026-05-01"), ("ana", "2026-05-02")]), 1)

    def test_accepts_a_generator(self):
        self.assertEqual(longest_login_streak(r for r in EXAMPLE_1), 3)

    def test_calendar_limits(self):
        self.assertEqual(longest_login_streak(logins("a", "0001-01-01", "0001-01-02")), 2)
        self.assertEqual(longest_login_streak(logins("a", "9999-12-30", "9999-12-31")), 2)

    def test_bad_dates(self):
        for bad in BAD_DATES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_login_streak([("ana", bad)])

    def test_bad_users(self):
        for bad in ("", None, 7):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_login_streak([(bad, "2026-05-03")])

    def test_long_run(self):
        start = date(1900, 1, 1)
        records = [("a", (start + timedelta(days=i)).isoformat()) for i in range(40000)]
        random.Random(1).shuffle(records)
        self.assertEqual(longest_login_streak(records), 40000)


class VariantTests(unittest.TestCase):
    def test_by_user(self):
        self.assertEqual(longest_streak_by_user(EXAMPLE_1), {"ana": 3, "ben": 2})
        self.assertEqual(longest_streak_by_user([]), {})

    def test_details(self):
        self.assertEqual(
            longest_streak_details(EXAMPLE_1), Streak("ana", "2026-05-01", "2026-05-03", 3))
        self.assertIsNone(longest_streak_details([]))

    def test_details_single_day(self):
        self.assertEqual(
            longest_streak_details([("a", "9999-12-31")]),
            Streak("a", "9999-12-31", "9999-12-31", 1))

    def test_details_ties(self):
        # The earlier first day beats the smaller user id.
        self.assertEqual(
            longest_streak_details([("a", "2026-05-09"), ("z", "2026-05-01")]).user_id, "z")
        self.assertEqual(
            longest_streak_details([("b", "2026-05-01"), ("a", "2026-05-01")]).user_id, "a")
        self.assertEqual(
            longest_streak_details(logins("a", "2026-05-09", "2026-05-01")).first_day, "2026-05-01")

    def test_missed_days_boundary(self):
        records = logins("a", "2026-05-01", "2026-05-03", "2026-05-06")
        self.assertEqual(
            [longest_streak_with_missed_days(records, k) for k in range(4)], [1, 2, 3, 3])
        self.assertEqual(longest_streak_with_missed_days([], 2), 0)

    def test_missed_days_validation(self):
        for bad in (-1, 1.0, True, "1", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_streak_with_missed_days(EXAMPLE_1, bad)

    def test_current_streak(self):
        records = logins("a", "2026-05-01", "2026-05-02", "2026-05-03", "2026-05-06")
        expected = {
            "2026-04-30": 0, "2026-05-01": 1, "2026-05-02": 2, "2026-05-03": 3,
            "2026-05-04": 3, "2026-05-05": 0, "2026-05-06": 1, "2026-05-07": 1,
            "2026-05-08": 0,
        }
        for today, length in expected.items():
            with self.subTest(today=today):
                self.assertEqual(current_streak(records, "a", today), length)
        self.assertEqual(current_streak(records, "nobody", "2026-05-03"), 0)

    def test_current_streak_validation(self):
        with self.assertRaises(ValueError):
            current_streak(EXAMPLE_1, "", "2026-05-03")
        with self.assertRaises(ValueError):
            current_streak(EXAMPLE_1, "ana", "2026-5-3")

    def test_tracker_joins_two_runs(self):
        tracker = StreakTracker()
        self.assertEqual(tracker.longest(), 0)
        days = ["2026-05-01", "2026-05-02", "2026-05-05", "2026-05-04",
                "2026-05-03", "2026-05-03", "2026-05-06", "2026-04-30"]
        self.assertEqual([tracker.record("a", d) for d in days], [1, 2, 2, 2, 5, 5, 6, 7])
        self.assertEqual(tracker.record("b", "2026-05-07"), 7)
        self.assertEqual(tracker.longest(), 7)

    def test_tracker_repeats_an_inner_day(self):
        tracker = StreakTracker()
        for d in ("2026-05-01", "2026-05-02", "2026-05-03", "2026-05-02"):
            tracker.record("a", d)
        self.assertEqual(tracker.record("a", "2026-05-04"), 4)

    def test_tracker_validation(self):
        tracker = StreakTracker()
        with self.assertRaises(ValueError):
            tracker.record("", "2026-05-01")
        with self.assertRaises(ValueError):
            tracker.record("a", "2026-02-30")
        self.assertEqual(tracker.longest(), 0)


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(86)
        for _ in range(1500):
            records = random_records(rng)
            runs = brute_runs(records)
            per_user = {}
            for user, _, _, length in runs:
                per_user[user] = max(per_user.get(user, 0), length)
            self.assertEqual(longest_login_streak(records), max(per_user.values(), default=0))
            self.assertEqual(longest_streak_by_user(records), per_user)
            best = min(runs, key=lambda r: (-r[3], r[1], r[0]), default=None)
            self.assertEqual(longest_streak_details(records), best)
            missed = rng.randrange(4)
            self.assertEqual(
                longest_streak_with_missed_days(records, missed),
                max((r[3] for r in brute_runs(records, missed)), default=0))
            tracker = StreakTracker()
            for i, (user, day) in enumerate(records, 1):
                self.assertEqual(
                    tracker.record(user, day), max(r[3] for r in brute_runs(records[:i])))


class AdversarialTests(unittest.TestCase):
    def test_century_leap_rule(self):
        self.assertEqual(longest_login_streak(logins("a", "1900-02-28", "1900-03-01")), 2)
        self.assertEqual(longest_login_streak(logins("a", "2000-02-28", "2000-03-01")), 1)

    def test_fullwidth_digits_are_rejected(self):
        with self.assertRaises(ValueError):
            longest_login_streak([("a", "\uff12\uff10\uff12\uff16-05-03")])

    def test_missed_days_do_not_carry_over_between_users(self):
        records = [("a", "2026-05-01"), ("b", "2026-05-02"), ("b", "2026-05-03")]
        self.assertEqual(longest_streak_with_missed_days(records, 100), 2)

    def test_current_streak_ignores_other_users_and_the_future(self):
        records = logins("a", "2026-05-02", "2026-05-04") + logins("b", "2026-05-03")
        self.assertEqual(current_streak(records, "a", "2026-05-03"), 1)
        self.assertEqual(current_streak(logins("a", "0001-01-01"), "a", "0001-01-01"), 1)

    def test_tracker_with_long_joins_and_repeats(self):
        # Even days first, then odd days, so that every later record joins runs.
        start = date(2026, 1, 1)
        order = list(range(0, 400, 2)) + list(range(1, 400, 2))
        tracker = StreakTracker()
        seen = []
        for offset in order:
            day = (start + timedelta(days=offset)).isoformat()
            seen.append(("a", day))
            tracker.record("a", day)
            repeat = seen[len(seen) // 2]
            self.assertEqual(tracker.record(*repeat), longest_login_streak(seen))


if __name__ == "__main__":
    unittest.main()
