"""Tests for s006. Run: practicebank test s006 --target solution"""
import copy
import random
import unittest

from solution import merge_intervals, overlapping_intervals, overlapping_ranges


def share_a_point(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])


def brute_force_groups(intervals):
    """Join any two (range, member count) groups that share a point until none do."""
    groups = [(tuple(pair), 1) for pair in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                (a, count_a), (b, count_b) = groups[i], groups[j]
                if share_a_point(a, b):
                    del groups[j]
                    groups[i] = ((min(a[0], b[0]), max(a[1], b[1])), count_a + count_b)
                    changed = True
                    break
            if changed:
                break
    return sorted(groups)


def brute_force_merge(intervals):
    return [list(pair) for pair, _ in brute_force_groups(intervals)]


def brute_force_ranges(intervals):
    return [list(pair) for pair, count in brute_force_groups(intervals) if count > 1]


def brute_force_originals(intervals):
    """Compare every interval with every other position."""
    return [
        list(a)
        for i, a in enumerate(intervals)
        if any(i != j and share_a_point(a, b) for j, b in enumerate(intervals))
    ]


def brute_force_grid(intervals):
    """Mark every covered half step, then read off the runs.

    Coordinates are doubled, so the gap between 2 and 3 has its own cell (5)."""
    covered = set()
    for start, end in intervals:
        covered.update(range(2 * start, 2 * end + 1))
    runs = []
    for cell in sorted(covered):
        if runs and cell == runs[-1][1] + 1:
            runs[-1][1] = cell
        else:
            runs.append([cell, cell])
    return [[low // 2, high // 2] for low, high in runs]


def random_intervals(rng, max_count, low, high, max_length):
    intervals = []
    for _ in range(rng.randint(0, max_count)):
        start = rng.randint(low, high)
        intervals.append([start, start + rng.randint(0, max_length)])
    return intervals


# (name, input, merged)
MERGE_CASES = [
    ("source example 1", [[1, 3], [2, 6], [8, 10], [15, 18]], [[1, 6], [8, 10], [15, 18]]),
    ("source example 2, touching ends", [[1, 4], [4, 5]], [[1, 5]]),
    ("empty", [], []),
    ("one interval", [[7, 9]], [[7, 9]]),
    ("one point", [[3, 3]], [[3, 3]]),
    ("nested keeps the larger end", [[1, 10], [2, 3], [4, 5]], [[1, 10]]),
    ("nested, then one that needs the larger end", [[1, 10], [2, 3], [9, 12]], [[1, 12]]),
    ("late interval joins two groups", [[6, 8], [1, 3], [2, 7]], [[1, 8]]),
    ("neighboring integers stay apart", [[1, 2], [3, 4]], [[1, 2], [3, 4]]),
    ("duplicates", [[2, 5], [2, 5], [2, 5]], [[2, 5]]),
    ("equal starts", [[1, 9], [1, 2]], [[1, 9]]),
    ("point touching a start", [[4, 4], [4, 6]], [[4, 6]]),
    ("point touching an end", [[1, 4], [4, 4]], [[1, 4]]),
    ("point in a gap", [[1, 2], [4, 4], [6, 7]], [[1, 2], [4, 4], [6, 7]]),
    ("negative values", [[-10, -5], [-5, -1], [0, 2]], [[-10, -1], [0, 2]]),
    ("source value limits", [[-10**4, 0], [0, 10**4]], [[-10**4, 10**4]]),
]

# (name, input, originals that overlap, combined ranges)
REPORT_CASES = [
    ("input order is kept", [[8, 10], [2, 6], [15, 18], [1, 3]], [[2, 6], [1, 3]], [[1, 6]]),
    ("overlap only with an earlier long one", [[1, 10], [2, 3], [9, 12]],
     [[1, 10], [2, 3], [9, 12]], [[1, 12]]),
    ("touching ends count", [[1, 4], [4, 5], [7, 7]], [[1, 4], [4, 5]], [[1, 5]]),
    ("two equal intervals", [[2, 5], [2, 5]], [[2, 5], [2, 5]], [[2, 5]]),
    ("two equal points", [[3, 3], [3, 3]], [[3, 3], [3, 3]], [[3, 3]]),
    ("nothing overlaps", [[1, 2], [3, 4]], [], []),
    ("empty", [], [], []),
    ("one interval", [[1, 5]], [], []),
    ("two groups and a loner", [[20, 22], [1, 3], [10, 11], [21, 25], [3, 4]],
     [[20, 22], [1, 3], [21, 25], [3, 4]], [[1, 4], [20, 25]]),
    ("ends below zero", [[-9, -8], [-5, -3], [-4, -2]], [[-5, -3], [-4, -2]], [[-5, -2]]),
]

BAD_INPUTS = [
    [[5, 1]],
    [[1, 2], [4, 3]],
    [[1]],
    [[1, 2, 3]],
    [[]],
    [[float("nan"), 1]],
    [[1, float("nan")]],
]

ALL_FUNCTIONS = (merge_intervals, overlapping_intervals, overlapping_ranges)


class MergeIntervalsTest(unittest.TestCase):
    def test_listed_cases_in_both_orders(self):
        for name, intervals, expected in MERGE_CASES:
            with self.subTest(name):
                self.assertEqual(merge_intervals(intervals), expected)
                self.assertEqual(merge_intervals(intervals[::-1]), expected)

    def test_last_interval_joins_many_groups(self):
        points = [[2 * k, 2 * k] for k in range(100)]
        self.assertEqual(merge_intervals([*points, [1, 197]]), [[0, 0], [1, 197], [198, 198]])

    def test_random_against_both_brute_forces(self):
        rng = random.Random(6006)
        for _ in range(3000):
            intervals = random_intervals(rng, 9, -12, 25, rng.choice([0, 2, 8]))
            expected = brute_force_grid(intervals)
            self.assertEqual(brute_force_merge(intervals), expected)
            self.assertEqual(merge_intervals(intervals), expected, intervals)

    def test_large_input(self):
        count = 50_000
        intervals = [[10 * k, 10 * k + 4] for k in range(count)]
        intervals += [[10 * k + 4, 10 * k + 6] for k in range(count)]
        random.Random(1).shuffle(intervals)
        self.assertEqual(merge_intervals(intervals), [[10 * k, 10 * k + 6] for k in range(count)])


class OverlapReportTest(unittest.TestCase):
    def test_listed_originals(self):
        for name, intervals, originals, _ in REPORT_CASES:
            with self.subTest(name):
                self.assertEqual(overlapping_intervals(intervals), originals)
                self.assertEqual(overlapping_intervals(intervals[::-1]), originals[::-1])

    def test_listed_ranges(self):
        for name, intervals, _, ranges in REPORT_CASES:
            with self.subTest(name):
                self.assertEqual(overlapping_ranges(intervals), ranges)
                self.assertEqual(overlapping_ranges(intervals[::-1]), ranges)

    def test_random_against_brute_force(self):
        rng = random.Random(7007)
        for _ in range(3000):
            intervals = random_intervals(rng, 9, -12, 25, rng.choice([0, 2, 8]))
            self.assertEqual(
                overlapping_intervals(intervals), brute_force_originals(intervals), intervals)
            self.assertEqual(
                overlapping_ranges(intervals), brute_force_ranges(intervals), intervals)

    def test_large_input(self):
        count = 50_000
        pairs = [[10 * k, 10 * k + 4 + k % 2] for k in range(count)]
        # Only the odd blocks reach the point 10k + 5.
        intervals = pairs + [[10 * k + 5, 10 * k + 6] for k in range(count)]
        self.assertEqual(len(overlapping_intervals(intervals)), count)
        self.assertEqual(
            overlapping_ranges(intervals), [[10 * k, 10 * k + 6] for k in range(1, count, 2)])


class SharedRulesTest(unittest.TestCase):
    def test_bad_intervals_raise(self):
        for function in ALL_FUNCTIONS:
            for intervals in BAD_INPUTS:
                with self.subTest(function=function.__name__, intervals=intervals):
                    with self.assertRaises(ValueError):
                        function(intervals)

    def test_input_is_not_changed_or_shared(self):
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                intervals = [[6, 8], [1, 3], [2, 5], [7, 9]]
                before = copy.deepcopy(intervals)
                result = function(intervals)
                self.assertEqual(intervals, before)
                for pair in result:
                    pair[0] = 99
                self.assertEqual(intervals, before)

    def test_tuples_are_accepted_and_lists_returned(self):
        intervals = ((4, 5), (1, 4))
        self.assertEqual(merge_intervals(intervals), [[1, 5]])
        self.assertEqual(overlapping_intervals(intervals), [[4, 5], [1, 4]])
        self.assertEqual(overlapping_ranges(intervals), [[1, 5]])


class AdversarialTest(unittest.TestCase):
    def test_result_is_stable_and_ignores_input_order(self):
        rng = random.Random(8008)
        for _ in range(500):
            intervals = random_intervals(rng, 12, -20, 20, 6)
            merged = merge_intervals(intervals)
            self.assertEqual(merge_intervals(merged), merged)
            self.assertEqual(overlapping_intervals(merged), [])
            rng.shuffle(intervals)
            self.assertEqual(merge_intervals(intervals), merged)

    def test_long_nest_then_a_touch_on_the_outer_end(self):
        nest = [[k, 1000 - k] for k in range(400)]
        intervals = [*nest, [1000, 1000], [1001, 1002]]
        self.assertEqual(merge_intervals(intervals), [[0, 1000], [1001, 1002]])
        self.assertEqual(overlapping_intervals(intervals), intervals[:-1])
        self.assertEqual(overlapping_ranges(intervals), [[0, 1000]])

    def test_group_that_ends_at_zero_or_below(self):
        intervals = [[-3, 0], [0, 0], [1, 1]]
        self.assertEqual(merge_intervals(intervals), [[-3, 0], [1, 1]])
        self.assertEqual(overlapping_intervals(intervals), [[-3, 0], [0, 0]])


if __name__ == "__main__":
    unittest.main()
