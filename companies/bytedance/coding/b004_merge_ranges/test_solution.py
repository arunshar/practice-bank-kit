"""Tests for b004. Run: practicebank test b004 --target solution"""
import copy
import random
import unittest

from solution import merge_ranges, merge_sorted_ranges, merge_sorted_ranges_in_place


def brute_force_pairs(intervals):
    """Join any two intervals that share a point until no such pair is left."""
    groups = [tuple(pair) for pair in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                a, b = groups[i], groups[j]
                if max(a[0], b[0]) <= min(a[1], b[1]):
                    del groups[j]
                    groups[i] = (min(a[0], b[0]), max(a[1], b[1]))
                    changed = True
                    break
            if changed:
                break
    return [list(pair) for pair in sorted(groups)]


def brute_force_grid(intervals):
    """Mark every half step that is covered, then read off the runs.

    Coordinates are doubled, so the gap between 2 and 3 has its own cell (5) and
    [1, 2] and [3, 4] correctly stay apart."""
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


def in_place(intervals):
    """Run the in-place function on a copy and return the changed copy."""
    work = copy.deepcopy(list(intervals))
    result = merge_sorted_ranges_in_place(work)
    if result is not None:
        raise AssertionError("the in-place function must return None")
    return work


def random_intervals(rng, max_count, low, high, max_length):
    intervals = []
    for _ in range(rng.randint(0, max_count)):
        start = rng.randint(low, high)
        intervals.append([start, start + rng.randint(0, max_length)])
    return intervals


# (name, input already sorted by start, expected)
SORTED_CASES = [
    ("source example 1", [[1, 3], [2, 6], [8, 10], [15, 18]], [[1, 6], [8, 10], [15, 18]]),
    ("source example 2, touching ends", [[1, 4], [4, 5]], [[1, 5]]),
    ("empty", [], []),
    ("one interval", [[7, 9]], [[7, 9]]),
    ("one point", [[3, 3]], [[3, 3]]),
    ("nested keeps the larger end", [[1, 10], [2, 3], [4, 5]], [[1, 10]]),
    ("nested, then one that needs the larger end", [[1, 10], [2, 3], [9, 12]], [[1, 12]]),
    ("neighboring integers stay apart", [[1, 2], [3, 4]], [[1, 2], [3, 4]]),
    ("duplicates", [[2, 5], [2, 5], [2, 5]], [[2, 5]]),
    ("equal starts, long end first", [[1, 9], [1, 2]], [[1, 9]]),
    ("equal starts, short end first", [[1, 2], [1, 9]], [[1, 9]]),
    ("point touching a start", [[4, 4], [4, 6]], [[4, 6]]),
    ("point touching an end", [[1, 4], [4, 4]], [[1, 4]]),
    ("point in a gap", [[1, 2], [4, 4], [6, 7]], [[1, 2], [4, 4], [6, 7]]),
    ("negative values", [[-10, -5], [-5, -1], [0, 2]], [[-10, -1], [0, 2]]),
    ("chain into one", [[0, 2], [2, 4], [4, 6], [6, 8]], [[0, 8]]),
    ("merge at the tail", [[1, 2], [5, 7], [6, 9]], [[1, 2], [5, 9]]),
]

BAD_INTERVALS = [
    [[5, 1]],
    [[1, 2], [4, 3]],
    [[1]],
    [[1, 2, 3]],
    [[]],
    [[float("nan"), 1]],
    [[1, float("nan")]],
]


class MergeRangesTest(unittest.TestCase):
    def test_listed_cases(self):
        for name, intervals, expected in SORTED_CASES:
            with self.subTest(name):
                self.assertEqual(merge_ranges(intervals), expected)

    def test_reverse_order_input(self):
        for name, intervals, expected in SORTED_CASES:
            with self.subTest(name):
                self.assertEqual(merge_ranges(intervals[::-1]), expected)

    def test_late_interval_joins_two_groups(self):
        self.assertEqual(merge_ranges([[1, 3], [6, 8], [2, 7]]), [[1, 8]])

    def test_only_the_last_interval_joins_many_groups(self):
        points = [[2 * k, 2 * k] for k in range(100)]
        self.assertEqual(merge_ranges([*points, [0, 198]]), [[0, 198]])
        self.assertEqual(merge_ranges([*points, [1, 197]]), [[0, 0], [1, 197], [198, 198]])

    def test_same_inner_list_twice(self):
        pair = [1, 2]
        result = merge_ranges([pair, [5, 6], pair])
        self.assertEqual(result, [[1, 2], [5, 6]])
        self.assertIsNot(result[0], pair)

    def test_input_is_not_changed_or_shared(self):
        intervals = [[6, 8], [1, 3], [2, 5]]
        before = copy.deepcopy(intervals)
        result = merge_ranges(intervals)
        self.assertEqual(intervals, before)
        for pair in result:
            pair[0] = 99
        self.assertEqual(intervals, before)

    def test_tuples_are_accepted_and_lists_returned(self):
        self.assertEqual(merge_ranges(((4, 5), (1, 4))), [[1, 5]])

    def test_bad_intervals_raise(self):
        for intervals in BAD_INTERVALS:
            with self.subTest(intervals=intervals), self.assertRaises(ValueError):
                merge_ranges(intervals)

    def test_random_against_both_brute_forces(self):
        rng = random.Random(4004)
        for _ in range(3000):
            intervals = random_intervals(rng, 9, -12, 25, rng.choice([0, 2, 8]))
            expected = brute_force_grid(intervals)
            self.assertEqual(brute_force_pairs(intervals), expected)
            self.assertEqual(merge_ranges(intervals), expected, intervals)

    def test_random_wide_values(self):
        rng = random.Random(56)
        for _ in range(500):
            intervals = random_intervals(rng, 15, -10**12, 10**12, 3 * 10**11)
            self.assertEqual(merge_ranges(intervals), brute_force_pairs(intervals), intervals)

    def test_large_input(self):
        # Blocks of [10k, 10k+4] and [10k+4, 10k+6] merge in pairs. Blocks stay apart.
        count = 50_000
        intervals = [[10 * k, 10 * k + 4] for k in range(count)]
        intervals += [[10 * k + 4, 10 * k + 6] for k in range(count)]
        random.Random(1).shuffle(intervals)
        self.assertEqual(merge_ranges(intervals), [[10 * k, 10 * k + 6] for k in range(count)])


class MergeSortedRangesTest(unittest.TestCase):
    def test_listed_cases(self):
        for name, intervals, expected in SORTED_CASES:
            with self.subTest(name):
                before = copy.deepcopy(intervals)
                self.assertEqual(merge_sorted_ranges(intervals), expected)
                self.assertEqual(intervals, before)

    def test_result_does_not_share_the_input(self):
        intervals = [[1, 3], [5, 6]]
        merge_sorted_ranges(intervals)[0][1] = 99
        self.assertEqual(intervals, [[1, 3], [5, 6]])

    def test_broken_sorted_promise_raises(self):
        for intervals in ([[2, 3], [1, 4]], [[1, 9], [5, 6], [4, 7]]):
            with self.subTest(intervals=intervals), self.assertRaises(ValueError):
                merge_sorted_ranges(intervals)

    def test_bad_intervals_raise(self):
        for intervals in BAD_INTERVALS:
            with self.subTest(intervals=intervals), self.assertRaises(ValueError):
                merge_sorted_ranges(intervals)

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(1500):
            # Only the starts are sorted, so equal starts keep their ends in random order.
            intervals = sorted(random_intervals(rng, 9, -5, 15, 6), key=lambda pair: pair[0])
            self.assertEqual(merge_sorted_ranges(intervals), brute_force_grid(intervals), intervals)


class MergeSortedRangesInPlaceTest(unittest.TestCase):
    def test_listed_cases(self):
        for name, intervals, expected in SORTED_CASES:
            with self.subTest(name):
                self.assertEqual(in_place(intervals), expected)

    def test_same_list_object_is_compacted(self):
        intervals = [[1, 3], [2, 6], [8, 10]]
        alias = intervals
        merge_sorted_ranges_in_place(intervals)
        self.assertIs(alias, intervals)
        self.assertEqual(alias, [[1, 6], [8, 10]])

    def test_tuples_become_lists(self):
        self.assertEqual(in_place([(1, 2)]), [[1, 2]])
        self.assertEqual(in_place([(1, 2), (5, 6), (6, 7)]), [[1, 2], [5, 7]])

    def test_rejected_list_is_left_unchanged(self):
        for intervals in ([[1, 3], [2, 6], [9, 8]], [[1, 3], [2, 6], [0, 8]], [[1, 3], [2, 6], [7]]):
            with self.subTest(intervals=intervals):
                before = copy.deepcopy(intervals)
                with self.assertRaises(ValueError):
                    merge_sorted_ranges_in_place(intervals)
                self.assertEqual(intervals, before)

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(1500):
            intervals = sorted(random_intervals(rng, 9, -5, 15, 6), key=lambda pair: pair[0])
            self.assertEqual(in_place(intervals), brute_force_grid(intervals), intervals)


if __name__ == "__main__":
    unittest.main()
