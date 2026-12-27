"""Tests for f019. Run: practicebank test f019 --target solution"""

import random
import unittest
from itertools import combinations

from solution import (
    max_credits,
    max_credits_unlimited,
    max_event_value,
    max_events_attended,
    pick_classes,
)

EXAMPLE = [(9, 11, 4), (10, 12, 7), (11, 13, 5), (13, 15, 3)]


def compatible(chosen, touching_ok):
    for a, b in combinations(chosen, 2):
        if touching_ok:
            fine = a[1] <= b[0] or b[1] <= a[0]
        else:
            fine = a[1] < b[0] or b[1] < a[0]
        if not fine:
            return False
    return True


def brute_best(items, k, touching_ok):
    best = 0
    for size in range(min(k, len(items)) + 1):
        for chosen in combinations(items, size):
            if compatible(chosen, touching_ok):
                best = max(best, sum(item[2] for item in chosen))
    return best


def brute_attended(events):
    """Try every way to give each event one free day or to skip it."""

    def search(i, used):
        if i == len(events):
            return 0
        best = search(i + 1, used)
        for day in range(events[i][0], events[i][1] + 1):
            if day not in used:
                best = max(best, 1 + search(i + 1, used | {day}))
        return best

    return search(0, frozenset())


class MaxCreditsTest(unittest.TestCase):
    def test_example_1_each_limit(self):
        for k, expected in [(0, 0), (1, 7), (2, 10), (3, 12), (4, 12), (9, 12)]:
            with self.subTest(k=k):
                self.assertEqual(max_credits(EXAMPLE, k), expected)

    def test_example_2_all_overlap(self):
        self.assertEqual(max_credits([(0, 10, 5), (1, 9, 8), (2, 8, 6)], 3), 8)

    def test_example_3_largest_credit_first_fails(self):
        self.assertEqual(max_credits([(0, 10, 10), (0, 5, 9), (5, 10, 9)], 2), 18)

    def test_example_4_empty(self):
        self.assertEqual(max_credits([], 2), 0)
        self.assertEqual(max_credits([], 0), 0)

    def test_credit_per_hour_first_fails(self):
        self.assertEqual(max_credits([(0, 1, 3), (0, 10, 20)], 2), 20)

    def test_touching_is_allowed_and_one_unit_of_overlap_is_not(self):
        self.assertEqual(max_credits([(1, 3, 5), (3, 5, 5)], 2), 10)
        self.assertEqual(max_credits([(1, 4, 5), (3, 5, 5)], 2), 5)

    def test_duplicates_overlap_each_other(self):
        self.assertEqual(max_credits([(1, 2, 5), (1, 2, 5)], 2), 5)

    def test_gain_from_one_more_class_can_grow(self):
        classes = [(0, 30, 10), (0, 10, 6), (10, 20, 6), (20, 30, 6)]
        self.assertEqual([max_credits(classes, k) for k in range(5)], [0, 10, 12, 18, 18])

    def test_negative_times_and_zero_credit(self):
        self.assertEqual(max_credits([(-5, -3, 2), (-3, 0, 4), (0, 1, 0)], 2), 6)

    def test_input_is_not_changed(self):
        classes = [(5, 6, 1), (1, 2, 1)]
        max_credits(classes, 1)
        pick_classes(classes, 1)
        self.assertEqual(classes, [(5, 6, 1), (1, 2, 1)])

    def test_invalid_input(self):
        for classes, k in [
            ([(1, 2, 3)], -1),
            ([(2, 2, 3)], 1),
            ([(3, 2, 3)], 1),
            ([(1, 2, -1)], 1),
        ]:
            for function in (max_credits, pick_classes):
                with self.subTest(function=function.__name__, classes=classes, k=k):
                    with self.assertRaises(ValueError):
                        function(classes, k)

    def test_many_classes(self):
        n = 20000
        classes = [(i, i + 1, 1 + i % 7) for i in range(n)]
        self.assertEqual(max_credits(classes, 5), 35)
        self.assertEqual(max_credits_unlimited(classes), sum(c[2] for c in classes))

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(1200):
            classes = []
            for _ in range(rng.randint(0, 7)):
                start = rng.randint(-2, 9)
                classes.append((start, start + rng.randint(1, 5), rng.randint(0, 9)))
            k = rng.randint(0, 8)
            expected = brute_best(classes, k, touching_ok=True)
            self.assertEqual(max_credits(classes, k), expected, (classes, k))
            picked = pick_classes(classes, k)
            self.assertLessEqual(len(picked), k)
            self.assertEqual(len(set(picked)), len(picked))
            self.assertTrue(all(0 <= p < len(classes) for p in picked))
            chosen = [classes[p] for p in picked]
            self.assertTrue(compatible(chosen, touching_ok=True), (classes, k, picked))
            self.assertEqual(sum(c[2] for c in chosen), expected, (classes, k, picked))
            starts = [c[0] for c in chosen]
            self.assertEqual(starts, sorted(starts))
            self.assertEqual(
                max_credits_unlimited(classes),
                brute_best(classes, len(classes), touching_ok=True),
                classes,
            )


class PickClassesTest(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(pick_classes(EXAMPLE, 0), [])
        self.assertEqual(pick_classes(EXAMPLE, 1), [1])
        self.assertEqual(pick_classes(EXAMPLE, 2), [1, 3])
        self.assertEqual(pick_classes(EXAMPLE, 3), [0, 2, 3])

    def test_positions_refer_to_the_unsorted_input(self):
        self.assertEqual(pick_classes([(8, 9, 1), (1, 2, 1)], 2), [1, 0])


class UnlimitedTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_credits_unlimited(EXAMPLE), 12)
        self.assertEqual(max_credits_unlimited([]), 0)
        self.assertEqual(max_credits_unlimited([(1, 3, 5), (3, 5, 5)]), 10)

    def test_invalid_input(self):
        for bad in [(2, 2, 3), (3, 2, 3), (1, 2, -1)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                max_credits_unlimited([bad])


class EventValueTest(unittest.TestCase):
    def test_example_shared_day_is_a_conflict(self):
        events = [list(row) for row in EXAMPLE]
        for k, expected in [(0, 0), (1, 7), (2, 10), (3, 10)]:
            with self.subTest(k=k):
                self.assertEqual(max_event_value(events, k), expected)

    def test_boundary_day(self):
        self.assertEqual(max_event_value([[1, 3, 5], [3, 5, 5]], 2), 5)
        self.assertEqual(max_event_value([[1, 3, 5], [4, 5, 5]], 2), 10)

    def test_one_day_events(self):
        self.assertEqual(max_event_value([[2, 2, 3], [2, 2, 4], [3, 3, 1]], 3), 5)

    def test_invalid_input(self):
        for events, k in [([[1, 2, 3]], -1), ([[3, 2, 3]], 1), ([[1, 2, -1]], 1)]:
            with self.subTest(events=events, k=k), self.assertRaises(ValueError):
                max_event_value(events, k)

    def test_random_against_brute_force(self):
        rng = random.Random(1751)
        for _ in range(1000):
            events = []
            for _ in range(rng.randint(0, 7)):
                start = rng.randint(-2, 9)
                events.append([start, start + rng.randint(0, 4), rng.randint(0, 9)])
            k = rng.randint(0, 8)
            self.assertEqual(
                max_event_value(events, k), brute_best(events, k, touching_ok=False), (events, k)
            )


class EventsAttendedTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_events_attended([[1, 1], [1, 1], [1, 4], [2, 2]]), 3)
        self.assertEqual(max_events_attended([]), 0)

    def test_far_apart_and_negative_days(self):
        self.assertEqual(max_events_attended([[-10**12, -10**12], [10**12, 10**12]]), 2)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            max_events_attended([[2, 1]])

    def test_random_against_brute_force(self):
        rng = random.Random(1353)
        for _ in range(800):
            events = []
            for _ in range(rng.randint(0, 6)):
                start = rng.randint(-2, 5)
                events.append([start, start + rng.randint(0, 3)])
            self.assertEqual(max_events_attended(events), brute_attended(events), events)


class AdversarialTest(unittest.TestCase):
    def test_one_pass_iterators(self):
        self.assertEqual(max_credits(iter(EXAMPLE), 2), 10)
        self.assertEqual(max_event_value(iter(EXAMPLE), 2), 10)
        self.assertEqual(max_events_attended(iter([[1, 1], [1, 2]])), 2)

    def test_huge_limit_costs_no_more_than_the_input_size(self):
        self.assertEqual(max_credits(EXAMPLE, 10**12), 12)
        self.assertEqual(max_event_value(EXAMPLE, 10**12), 10)
        self.assertEqual(pick_classes(EXAMPLE, 10**12), [0, 2, 3])

    def test_zero_credits_and_ties(self):
        zeros = [(i, i + 1, 0) for i in range(5)]
        self.assertEqual(max_credits(zeros, 3), 0)
        self.assertLessEqual(len(pick_classes(zeros, 3)), 3)
        ties = [(0, 2, 4), (2, 4, 4), (0, 4, 8), (0, 4, 8)]
        self.assertEqual([max_credits(ties, k) for k in range(4)], [0, 8, 8, 8])

    def test_urgent_event_beats_an_earlier_start(self):
        # The long event starts first, but the two short ones cannot wait.
        self.assertEqual(max_events_attended([[1, 5], [2, 2], [2, 3], [1, 1]]), 4)
        self.assertEqual(max_events_attended([[1, 2]] * 5), 2)


if __name__ == "__main__":
    unittest.main()
