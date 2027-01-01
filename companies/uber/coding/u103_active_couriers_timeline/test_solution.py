"""Tests for u103. Run: practicebank test u103 --target solution"""

import copy
import random
import unittest
from itertools import count, islice

from solution import (
    CourierTimeline,
    active_couriers_timeline,
    active_groups_timeline,
    capacity_timeline,
    timeline_from_ordered_shifts,
)

CASES = [
    # From the source.
    ([[1, 5], [3, 7]], [[1, 3, 1], [3, 5, 2], [5, 7, 1]]),
    ([[1, 3], [3, 5], [3, 6]], [[1, 3, 1], [3, 5, 2], [5, 6, 1]]),
    ([[1, 3], [3, 5]], [[1, 5, 1]]),
    # Written for this bank.
    ([[1, 2], [5, 6]], [[1, 2, 1], [5, 6, 1]]),
    ([[0, 4], [0, 4]], [[0, 4, 2]]),
    ([[2, 9], [4, 6]], [[2, 4, 1], [4, 6, 2], [6, 9, 1]]),
    ([], []),
    ([[0, 1]], [[0, 1, 1]]),
    ([[0, 10**9]], [[0, 10**9, 1]]),
    # Two leave and two arrive at 5, and the count stays at 2.
    ([[1, 5], [1, 5], [5, 8], [5, 8]], [[1, 8, 2]]),
    # Two leave at 5 and one arrives.
    ([[1, 5], [1, 5], [5, 8]], [[1, 5, 2], [5, 8, 1]]),
    # A chain of replacements followed by a gap.
    ([[0, 2], [2, 4], [4, 6], [7, 8]], [[0, 6, 1], [7, 8, 1]]),
    # Three stop at one moment.
    ([[1, 9], [2, 9], [3, 9]], [[1, 2, 1], [2, 3, 2], [3, 9, 3]]),
]

BAD_ENTRIES = [
    [3, 3], [4, 3], [-1, 2], [1], [1, 2, 3, 4], [], [1.0, 2], [1, 2.5], [True, 2],
    [0, True], ["1", "2"], None, 7, "12",
]


def brute_runs(shifts, top, measure):
    """Measure every unit of time and join equal neighbors."""
    runs = []
    for time in range(top):
        ids = [i for i, s in enumerate(shifts) if s[0] <= time < s[1]]
        value = measure(ids)
        if not ids:
            continue
        if runs and runs[-1][1] == time and runs[-1][2] == value:
            runs[-1][1] = time + 1
        else:
            runs.append([time, time + 1, value])
    return runs


def random_shifts(rng, most, top):
    shifts = []
    for _ in range(rng.randint(0, most)):
        start = rng.randrange(top - 1)
        shifts.append([start, rng.randint(start + 1, top)])
    return shifts


class TimelineTests(unittest.TestCase):
    def test_cases(self):
        for couriers, expected in CASES:
            with self.subTest(couriers=couriers):
                self.assertEqual(active_couriers_timeline(couriers), expected)
                self.assertEqual(active_couriers_timeline(couriers[::-1]), expected)

    def test_segments_are_lists_and_tuples_are_accepted(self):
        result = active_couriers_timeline([(1, 2)])
        self.assertEqual(result, [[1, 2, 1]])
        self.assertIsInstance(result[0], list)

    def test_input_is_not_changed(self):
        couriers = [[3, 7], [1, 5]]
        before = copy.deepcopy(couriers)
        active_couriers_timeline(couriers)
        active_groups_timeline(couriers)
        CourierTimeline(couriers).count_at(4)
        self.assertEqual(couriers, before)

    def test_bad_entries(self):
        for bad in BAD_ENTRIES:
            for function in (
                active_couriers_timeline,
                active_groups_timeline,
                CourierTimeline,
                lambda entries: list(timeline_from_ordered_shifts(entries)),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function([[0, 1], bad])

    def test_random_against_unit_times(self):
        rng = random.Random(103)
        for _ in range(1500):
            shifts = random_shifts(rng, 8, 12)
            expected = brute_runs(shifts, 12, len)
            with self.subTest(shifts=shifts):
                self.assertEqual(active_couriers_timeline(shifts), expected)
                ordered = sorted(shifts, key=lambda s: s[0])
                self.assertEqual(list(timeline_from_ordered_shifts(ordered)), expected)

    def test_largest_size(self):
        size = 10**5
        nested = [[i, 2 * size - i] for i in range(size)]
        result = active_couriers_timeline(nested)
        self.assertEqual(len(result), 2 * size - 1)
        self.assertEqual(result[size - 1], [size - 1, size + 1, size])
        self.assertEqual(result[-1], [2 * size - 1, 2 * size, 1])


class CapacityTests(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(capacity_timeline([[1, 3, 2], [3, 5, 1], [3, 5, 1]]), [[1, 5, 2]])
        self.assertEqual(
            capacity_timeline([[1, 5, 3], [3, 7, 4]]), [[1, 3, 3], [3, 5, 7], [5, 7, 4]])
        self.assertEqual(capacity_timeline([]), [])

    def test_bad_capacity(self):
        for bad in ([1, 2, 0], [1, 2, -1], [1, 2, 1.5], [1, 2, True], [1, 2], [2, 2, 1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                capacity_timeline([bad])

    def test_random_against_unit_times(self):
        rng = random.Random(104)
        for _ in range(600):
            shifts = [s + [rng.randint(1, 3)] for s in random_shifts(rng, 7, 10)]
            expected = brute_runs(shifts, 10, lambda ids: sum(shifts[i][2] for i in ids))
            with self.subTest(shifts=shifts):
                self.assertEqual(capacity_timeline(shifts), expected)


class GroupTests(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(active_groups_timeline([[1, 3], [3, 5]]), [(1, 3, [0]), (3, 5, [1])])
        self.assertEqual(
            active_groups_timeline([[3, 7], [1, 5]]),
            [(1, 3, [1]), (3, 5, [0, 1]), (5, 7, [0])])
        self.assertEqual(active_groups_timeline([[1, 2], [4, 5]]), [(1, 2, [0]), (4, 5, [1])])
        self.assertEqual(active_groups_timeline([]), [])

    def test_random_against_unit_times(self):
        rng = random.Random(105)
        for _ in range(600):
            shifts = random_shifts(rng, 7, 10)
            expected = [tuple(run) for run in brute_runs(shifts, 10, list)]
            with self.subTest(shifts=shifts):
                self.assertEqual(active_groups_timeline(shifts), expected)


class OrderedShiftTests(unittest.TestCase):
    def test_cases(self):
        for couriers, expected in CASES:
            ordered = sorted(couriers, key=lambda s: s[0])
            with self.subTest(couriers=couriers):
                self.assertEqual(list(timeline_from_ordered_shifts(iter(ordered))), expected)

    def test_endless_input(self):
        shifts = ([10 * i, 10 * i + 15] for i in count())
        self.assertEqual(
            list(islice(timeline_from_ordered_shifts(shifts), 4)),
            [[0, 10, 1], [10, 15, 2], [15, 20, 1], [20, 25, 2]])

    def test_wrong_order_is_reported_when_it_is_reached(self):
        segments = timeline_from_ordered_shifts([[0, 2], [5, 6], [8, 9], [7, 9]])
        self.assertEqual(next(segments), [0, 2, 1])
        with self.assertRaises(ValueError):
            list(segments)


class LookupTests(unittest.TestCase):
    def test_boundaries_and_gap(self):
        line = CourierTimeline([[1, 5], [3, 7], [9, 10]])
        times = [-5, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 99]
        self.assertEqual(
            [line.count_at(t) for t in times], [0, 0, 1, 1, 2, 2, 1, 1, 0, 0, 1, 0, 0])
        self.assertEqual(CourierTimeline([]).count_at(3), 0)

    def test_bad_time(self):
        line = CourierTimeline([[1, 5]])
        for bad in (1.0, "1", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                line.count_at(bad)

    def test_random_against_direct_count(self):
        rng = random.Random(106)
        for _ in range(300):
            shifts = random_shifts(rng, 8, 12)
            line = CourierTimeline(shifts)
            for time in range(-1, 14):
                self.assertEqual(line.count_at(time), sum(s <= time < e for s, e in shifts))


class AdversarialTests(unittest.TestCase):
    def test_equal_swap_inside_a_longer_shift(self):
        # Two shifts stop at 5 and two start at 5, while a longer shift goes on.
        shifts = [[0, 10], [2, 5], [5, 7], [1, 5], [5, 9]]
        self.assertEqual(
            active_couriers_timeline(shifts),
            [[0, 1, 1], [1, 2, 2], [2, 7, 3], [7, 9, 2], [9, 10, 1]])
        groups = active_groups_timeline(shifts)
        self.assertIn((2, 5, [0, 1, 3]), groups)
        self.assertIn((5, 7, [0, 2, 4]), groups)

    def test_ordered_shifts_whose_ends_meet_later_starts(self):
        # The ends are not in order, and every change at 2 and at 9 cancels out.
        shifts = [[0, 9], [0, 2], [2, 9], [9, 10], [9, 11]]
        self.assertEqual(
            list(timeline_from_ordered_shifts(iter(shifts))), [[0, 10, 2], [10, 11, 1]])
        line = CourierTimeline(shifts)
        self.assertEqual([line.count_at(t) for t in (2, 9, 10, 11)], [2, 2, 1, 0])


if __name__ == "__main__":
    unittest.main()
