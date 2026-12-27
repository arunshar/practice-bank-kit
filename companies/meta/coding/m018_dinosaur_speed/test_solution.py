"""Tests for m018: Dinosaur speed from two sensor lines."""

import random
import unittest

from solution import (
    dinosaur_speeds,
    dinosaur_speeds_closest_first,
    dinosaur_speeds_few_starts,
    pairs_faster_than,
    pairs_faster_than_mph,
)

ALL_MATCHERS = (
    dinosaur_speeds,
    dinosaur_speeds_few_starts,
    dinosaur_speeds_closest_first,
)


def brute_in_order(line1, line2, distance, min_dt, max_dt):
    """Each start scans every unused end and keeps the smallest allowed gap."""
    used = set()
    result = []
    for a in line1:
        best = None
        for j, b in enumerate(line2):
            if j in used or not min_dt <= b - a <= max_dt:
                continue
            if best is None or b < line2[best]:
                best = j
        if best is not None:
            used.add(best)
            result.append((a, line2[best], distance / (line2[best] - a)))
    return result


def brute_closest_first(line1, line2, distance, min_dt, max_dt):
    """List every allowed pair, then take the smallest gaps first."""
    candidates = sorted(
        (b - a, i, j)
        for i, a in enumerate(line1)
        for j, b in enumerate(line2)
        if min_dt <= b - a <= max_dt
    )
    used1, used2, result = set(), set(), []
    for gap, i, j in candidates:
        if i not in used1 and j not in used2:
            used1.add(i)
            used2.add(j)
            result.append((line1[i], line2[j], distance / gap))
    return sorted(result)


def most_pairs(line1, line2, min_dt, max_dt):
    """Largest possible number of pairs, found by trying every choice."""
    def go(i, free):
        if i == len(line1):
            return 0
        best = go(i + 1, free)
        for j in free:
            if min_dt <= line2[j] - line1[i] <= max_dt:
                best = max(best, 1 + go(i + 1, free - {j}))
        return best

    return go(0, frozenset(range(len(line2))))


def random_case(rng, longest, span):
    line1 = sorted(rng.randint(-3, span) for _ in range(rng.randint(0, longest)))
    line2 = sorted(rng.randint(-3, span) for _ in range(rng.randint(0, longest)))
    min_dt = rng.randint(1, 4)
    return line1, line2, 60, min_dt, min_dt + rng.randint(0, 8)


class CountingList:
    """A read-only list that counts how many times a value is read."""

    def __init__(self, values):
        self.values = values
        self.reads = 0

    def __len__(self):
        return len(self.values)

    def __getitem__(self, index):
        self.reads += 1
        return self.values[index]


class BaseTests(unittest.TestCase):
    def check(self, line1, line2, distance, min_dt, max_dt, expected):
        for match in (dinosaur_speeds, dinosaur_speeds_few_starts):
            with self.subTest(function=match.__name__):
                self.assertEqual(
                    list(match(line1, line2, distance, min_dt, max_dt)), expected
                )

    def test_source_example(self):
        expected = [(1, 2, 100.0), (5, 6, 100.0), (10, 12, 50.0)]
        self.check([1, 5, 10], [2, 6, 12], 100, 1, 3, expected)
        # The pairs do not depend on a tight upper limit.
        self.check([1, 5, 10], [2, 6, 12], 100, 1, 1000, expected)

    def test_two_dinosaurs_between_the_lines(self):
        self.check([0, 10], [11, 12], 132, 1, 12, [(0, 11, 12.0), (10, 12, 66.0)])

    def test_upper_limit_is_included(self):
        self.check([0, 10], [3, 14], 12, 1, 3, [(0, 3, 4.0)])
        self.check([0], [4], 12, 1, 3, [])

    def test_lower_limit_is_included(self):
        self.check([0], [2], 12, 2, 5, [(0, 2, 6.0)])
        self.check([0], [1], 12, 2, 5, [])

    def test_earlier_and_equal_ends_are_skipped(self):
        self.check([5], [1, 5, 7], 10, 1, 4, [(5, 7, 5.0)])

    def test_earlier_start_chooses_first(self):
        self.check([1, 2], [3], 10, 1, 5, [(1, 3, 5.0)])

    def test_lost_start_does_not_use_up_an_end(self):
        self.check([0, 8], [10], 10, 1, 5, [(8, 10, 5.0)])

    def test_empty_lines(self):
        self.check([], [], 10, 1, 5, [])
        self.check([], [3], 10, 1, 5, [])
        self.check([3], [], 10, 1, 5, [])

    def test_repeated_times(self):
        self.check([1, 1], [3, 3], 10, 1, 5, [(1, 3, 5.0), (1, 3, 5.0)])
        self.check([1, 1], [3], 10, 1, 5, [(1, 3, 5.0)])
        self.check([1], [3, 3], 10, 1, 5, [(1, 3, 5.0)])

    def test_negative_and_fractional_times(self):
        self.check([-2.5, 0.5], [-1.5, 1.0], 3, 0.5, 2, [(-2.5, -1.5, 3.0), (0.5, 1.0, 6.0)])

    def test_single_value_window(self):
        self.check([0, 1, 2], [3, 4, 7], 6, 3, 3, [(0, 3, 2.0), (1, 4, 2.0)])

    def test_inputs_are_unchanged(self):
        for match in ALL_MATCHERS:
            line1, line2 = [1, 5, 10], [2, 6, 12]
            match(line1, line2, 100, 1, 3)
            self.assertEqual((line1, line2), ([1, 5, 10], [2, 6, 12]))

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(3000):
            case = random_case(rng, 9, 25)
            self.check(*case, brute_in_order(*case))

    def test_random_fractions_against_brute_force(self):
        rng = random.Random(181)
        for _ in range(1000):
            line1 = sorted(rng.randint(0, 30) / 10 for _ in range(6))
            line2 = sorted(rng.randint(0, 30) / 10 for _ in range(6))
            case = (line1, line2, 7, 0.3, 1.1)
            self.check(*case, brute_in_order(*case))

    def test_pair_count_is_the_largest_possible(self):
        rng = random.Random(182)
        for _ in range(400):
            line1, line2, distance, low, high = random_case(rng, 5, 12)
            self.assertEqual(
                len(dinosaur_speeds(line1, line2, distance, low, high)),
                most_pairs(line1, line2, low, high),
            )

    def test_large_input(self):
        n = 100_000
        line1 = list(range(n))
        line2 = [t + 50_000 for t in line1]
        for match in (dinosaur_speeds, dinosaur_speeds_few_starts):
            result = match(line1, line2, 50_000, 50_000, 90_000)
            self.assertEqual(len(result), n)
            self.assertEqual(result[-1], (n - 1, n + 49_999, 1.0))

    def test_crossing_at_the_same_instant_is_never_a_pair(self):
        for match in ALL_MATCHERS:
            with self.subTest(function=match.__name__):
                self.assertEqual(match([4, 4], [4, 4], 10, 1, 5), [])

    def test_busy_trail_with_many_repeated_times(self):
        self.check([0] * 3 + [1] * 3, [2] * 4 + [9], 6, 1, 2,
                   [(0, 2, 3.0)] * 3 + [(1, 2, 6.0)])


class FewStartsTests(unittest.TestCase):
    def test_reads_only_a_small_part(self):
        ends = CountingList(range(1_000_000))
        result = dinosaur_speeds_few_starts([10, 500_000, 999_990], ends, 6, 2, 3)
        self.assertEqual(
            result,
            [(10, 12, 3.0), (500_000, 500_002, 3.0), (999_990, 999_992, 3.0)],
        )
        self.assertLess(ends.reads, 200)


class ClosestFirstTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            dinosaur_speeds_closest_first([1, 5, 10], [2, 6, 12], 100, 1, 3),
            [(1, 2, 100.0), (5, 6, 100.0), (10, 12, 50.0)],
        )

    def test_closest_start_wins(self):
        self.assertEqual(
            dinosaur_speeds_closest_first([1, 2], [3], 10, 1, 5), [(2, 3, 10.0)]
        )

    def test_overtaking_and_result_order(self):
        self.assertEqual(
            dinosaur_speeds_closest_first([0, 10], [11, 12], 132, 1, 12),
            [(0, 12, 11.0), (10, 11, 132.0)],
        )

    def test_can_find_fewer_pairs(self):
        self.assertEqual(
            dinosaur_speeds_closest_first([0, 10], [11, 12], 132, 1, 11),
            [(10, 11, 132.0)],
        )
        self.assertEqual(len(dinosaur_speeds([0, 10], [11, 12], 132, 1, 11)), 2)

    def test_repeated_starts_are_sorted_by_second_time(self):
        self.assertEqual(
            dinosaur_speeds_closest_first([0, 0], [2, 3], 6, 1, 5),
            [(0, 2, 3.0), (0, 3, 2.0)],
        )

    def test_limits_are_included(self):
        self.assertEqual(
            dinosaur_speeds_closest_first([0], [2], 6, 2, 2), [(0, 2, 3.0)]
        )
        self.assertEqual(dinosaur_speeds_closest_first([0], [2], 6, 3, 4), [])
        self.assertEqual(dinosaur_speeds_closest_first([0], [5], 6, 3, 4), [])

    def test_empty_lines(self):
        self.assertEqual(dinosaur_speeds_closest_first([], [1], 6, 1, 2), [])
        self.assertEqual(dinosaur_speeds_closest_first([1], [], 6, 1, 2), [])

    def test_random_against_brute_force(self):
        rng = random.Random(183)
        for _ in range(3000):
            case = random_case(rng, 9, 25)
            self.assertEqual(
                dinosaur_speeds_closest_first(*case), brute_closest_first(*case), case
            )


class ThresholdTests(unittest.TestCase):
    def test_threshold_is_strict(self):
        args = ([1, 5, 10], [2, 6, 12], 100, 1, 3)
        self.assertEqual(
            pairs_faster_than(*args, 50), [(1, 2, 100.0), (5, 6, 100.0)]
        )
        self.assertEqual(len(pairs_faster_than(*args, 49)), 3)
        self.assertEqual(pairs_faster_than(*args, 100), [])
        self.assertEqual(len(pairs_faster_than(*args, 0)), 3)

    def test_matching_happens_before_the_filter(self):
        # The slow pair (0, 4) uses the only end, so (3, 4) is never made.
        self.assertEqual(pairs_faster_than([0, 3], [4], 8, 1, 5, 3), [])

    def test_mph_is_strict_and_converted(self):
        # 88 feet per second is exactly 60 miles per hour.
        args = ([0, 10], [1, 12], 88, 1, 5)
        self.assertEqual(pairs_faster_than_mph(*args, 60), [])
        self.assertEqual(pairs_faster_than_mph(*args, 59), [(0, 1, 60.0)])
        self.assertEqual(
            pairs_faster_than_mph(*args, 29), [(0, 1, 60.0), (10, 12, 30.0)]
        )
        self.assertEqual(pairs_faster_than_mph([0, 3], [4], 88, 1, 5, 20), [])

    def test_random_filters(self):
        rng = random.Random(184)
        for _ in range(500):
            case = random_case(rng, 8, 20)
            limit = rng.randint(0, 40)
            expected = [
                (a, b, s) for a, b, s in brute_in_order(*case) if 60 > limit * (b - a)
            ]
            self.assertEqual(pairs_faster_than(*case, limit), expected)

    def test_invalid_limits(self):
        for filter_pairs in (pairs_faster_than, pairs_faster_than_mph):
            for bad in (-1, float("nan"), float("inf"), 10**400, "5", None, True):
                with self.subTest(function=filter_pairs.__name__, limit=bad):
                    with self.assertRaises(ValueError):
                        filter_pairs([1], [2], 10, 1, 5, bad)


class ValidationTests(unittest.TestCase):
    def test_invalid_settings(self):
        bad_settings = [
            (0, 1, 5),
            (-10, 1, 5),
            (10, 0, 5),
            (10, -1, 5),
            (10, 5, 4),
            (float("nan"), 1, 5),
            (10, float("nan"), 5),
            (10, 1, float("inf")),
            ("10", 1, 5),
            (True, 1, 5),
            (10**400, 1, 5),
            (10, 1, 10**400),
        ]
        for match in ALL_MATCHERS:
            for settings in bad_settings:
                with self.subTest(function=match.__name__, settings=settings):
                    with self.assertRaises(ValueError):
                        match([1], [2], *settings)

    def test_invalid_times(self):
        bad_lines = ([3, 1], [1, float("nan")], [float("inf")], ["1"], [None], [True], [10**400])
        for match in ALL_MATCHERS:
            for bad in bad_lines:
                with self.subTest(function=match.__name__, line1=bad):
                    with self.assertRaises(ValueError):
                        match(bad, [4], 10, 1, 5)
        for match in (dinosaur_speeds, dinosaur_speeds_closest_first):
            for bad in bad_lines:
                with self.subTest(function=match.__name__, line2=bad):
                    with self.assertRaises(ValueError):
                        match([0], bad, 10, 1, 5)


if __name__ == "__main__":
    unittest.main()
