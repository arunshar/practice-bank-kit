"""Tests for f045. The brute force lives here, so a blank exercise still imports."""

import random
import unittest
from itertools import combinations

from solution import (
    max_events,
    max_events_with_daily_limit,
    max_whole_events,
    plan_days,
)

EXAMPLE_1 = [[1, 2], [1, 2], [1, 6], [3, 3]]
EXAMPLE_2 = [[2, 3], [2, 3], [2, 3], [5, 5]]
EXAMPLE_3 = [[1, 4], [2, 2], [2, 3], [3, 3]]
BAD_EVENTS = [
    [[2, 1]],
    [[1, 2], [5, 4]],
    [[1]],
    [[1, 2, 3]],
    [7],
    [["1", "2"]],
    [[1.0, 2]],
    [[True, 2]],
    [[None, 2]],
]


def brute_attended(events, per_day=1):
    """Try every choice for every event: miss it, or use any day with room."""
    used = {}

    def best_from(index):
        if index == len(events):
            return 0
        best = best_from(index + 1)
        start, end = events[index]
        for day in range(start, end + 1):
            if used.get(day, 0) < per_day:
                used[day] = used.get(day, 0) + 1
                best = max(best, 1 + best_from(index + 1))
                used[day] -= 1
        return best

    return best_from(0)


def brute_whole(events):
    """Try every subset, from the largest size down."""
    for size in range(len(events), 0, -1):
        for chosen in combinations(events, size):
            days = [day for start, end in chosen for day in range(start, end + 1)]
            if len(days) == len(set(days)):
                return size
    return 0


def random_events(rng, most_events, last_day, longest):
    events = []
    for _ in range(rng.randint(0, most_events)):
        start = rng.randint(-2, last_day)
        events.append([start, start + rng.randint(0, longest)])
    return events


class MaxEventsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_events(EXAMPLE_1), 4)
        self.assertEqual(max_events(EXAMPLE_2), 3)
        self.assertEqual(max_events(EXAMPLE_3), 3)
        self.assertEqual(max_events([]), 0)

    def test_one_day_events(self):
        self.assertEqual(max_events([[4, 4]]), 1)
        self.assertEqual(max_events([[4, 4], [4, 4]]), 1)
        self.assertEqual(max_events([[4, 4], [5, 5]]), 2)

    def test_end_day_can_be_used(self):
        self.assertEqual(max_events([[1, 2], [1, 2]]), 2)
        self.assertEqual(max_events([[1, 2], [2, 3], [2, 2]]), 3)

    def test_an_event_can_use_a_day_before_shorter_ones(self):
        self.assertEqual(max_events([[2, 2], [1, 3], [3, 3]]), 3)

    def test_a_short_late_event_goes_before_long_early_ones(self):
        self.assertEqual(max_events([[1, 1], [1, 9], [1, 9], [2, 2]]), 4)

    def test_zero_and_negative_days(self):
        self.assertEqual(max_events([[-3, -3], [-3, -2], [-1, 0], [0, 0]]), 4)

    def test_far_apart_days(self):
        far = 10**12
        self.assertEqual(max_events([[far, far], [0, 0], [-far, -far]]), 3)
        self.assertEqual(max_events([[0, far], [0, far], [far, far]]), 3)

    def test_input_is_not_changed(self):
        events = [[3, 3], [1, 2]]
        max_events(events)
        self.assertEqual(events, [[3, 3], [1, 2]])

    def test_unused_events_expire_together_before_a_gap(self):
        # Four events share day 1. The three losers must not take a day after the gap.
        self.assertEqual(max_events([[1, 1]] * 4 + [[7, 8]] * 3), 3)

    def test_long_event_waits_until_its_last_day(self):
        blockers = [[day, day] for day in range(1, 9)]
        self.assertEqual(max_events([[1, 9]] + blockers), 9)
        self.assertEqual(max_events([[1, 8]] + blockers), 8)

    def test_bad_events(self):
        for events in BAD_EVENTS:
            with self.subTest(events=events):
                for function in (max_events, plan_days, max_whole_events):
                    with self.assertRaises(ValueError):
                        function(events)
                with self.assertRaises(ValueError):
                    max_events_with_daily_limit(events, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(1500):
            events = random_events(rng, 6, 5, 3)
            self.assertEqual(max_events(events), brute_attended(events), events)

    def test_large_input(self):
        n = 100_000
        self.assertEqual(max_events([[1, n]] * n), n)
        self.assertEqual(max_events([[day, day] for day in range(n, 0, -1)]), n)
        self.assertEqual(max_events([[1, n // 2]] * n), n // 2)


class PlanDaysTest(unittest.TestCase):
    def check_plan(self, events, expected_count):
        plan = plan_days(events)
        self.assertEqual(len(plan), len(events))
        used = [day for day in plan if day is not None]
        self.assertEqual(len(used), len(set(used)), "one day was used twice")
        self.assertEqual(len(used), expected_count)
        for day, (start, end) in zip(plan, events):
            if day is not None:
                self.assertTrue(start <= day <= end, (events, plan))

    def test_examples(self):
        self.check_plan(EXAMPLE_1, 4)
        self.check_plan(EXAMPLE_2, 3)
        self.check_plan(EXAMPLE_3, 3)
        self.assertEqual(plan_days([]), [])

    def test_day_zero_is_a_real_day(self):
        self.assertEqual(plan_days([[0, 0]]), [0])

    def test_random_against_brute_force(self):
        rng = random.Random(451)
        for _ in range(700):
            events = random_events(rng, 6, 5, 3)
            self.check_plan(events, brute_attended(events))


class DailyLimitTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_events_with_daily_limit(EXAMPLE_2, 0), 0)
        self.assertEqual(max_events_with_daily_limit(EXAMPLE_2, 1), 3)
        self.assertEqual(max_events_with_daily_limit(EXAMPLE_2, 2), 4)
        self.assertEqual(max_events_with_daily_limit(EXAMPLE_2, 10**9), 4)
        self.assertEqual(max_events_with_daily_limit([], 3), 0)

    def test_bad_limit(self):
        for per_day in (-1, 1.5, "2", None, True):
            with self.subTest(per_day=per_day), self.assertRaises(ValueError):
                max_events_with_daily_limit([[1, 1]], per_day)

    def test_random_against_brute_force(self):
        rng = random.Random(452)
        for _ in range(700):
            events = random_events(rng, 6, 2, 2)
            per_day = rng.randint(0, 3)
            self.assertEqual(
                max_events_with_daily_limit(events, per_day),
                brute_attended(events, per_day),
                (events, per_day),
            )


class WholeEventsTest(unittest.TestCase):
    def test_examples(self):
        for events in (EXAMPLE_1, EXAMPLE_2, EXAMPLE_3):
            self.assertEqual(max_whole_events(events), 2)
        self.assertEqual(max_whole_events([]), 0)

    def test_shared_boundary_day_conflicts(self):
        self.assertEqual(max_whole_events([[1, 2], [2, 3]]), 1)
        self.assertEqual(max_whole_events([[1, 2], [3, 4]]), 2)

    def test_first_event_can_have_any_day(self):
        self.assertEqual(max_whole_events([[-5, -5]]), 1)
        self.assertEqual(max_whole_events([[0, 0], [-1, -1]]), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(453)
        for _ in range(1000):
            events = random_events(rng, 7, 9, 3)
            self.assertEqual(max_whole_events(events), brute_whole(events), events)


if __name__ == "__main__":
    unittest.main()
