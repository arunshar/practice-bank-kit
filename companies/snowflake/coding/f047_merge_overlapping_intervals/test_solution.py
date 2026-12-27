"""Tests for f047: Merge overlapping intervals."""

import itertools
import random
import sqlite3
import unittest
from contextlib import closing

from solution import (
    IntervalSet,
    insert_interval,
    merge_half_open,
    merge_intervals,
    merge_rows_in_sql,
    merge_with_gap,
    total_covered,
)

BAD_INTERVALS = [
    [3, 1],
    [1],
    [1, 2, 3],
    [],
    [1.0, 2],
    [1, "2"],
    [None, 2],
    [False, 2],
    [0, True],
    "12",
    7,
]


def random_intervals(rng, max_count, low, high, min_length=0):
    """Return a random list of valid intervals."""
    result = []
    for _ in range(rng.randint(0, max_count)):
        start = rng.randint(low, high - min_length)
        result.append([start, rng.randint(start + min_length, high)])
    return result


def brute_groups(intervals, linked):
    """Join any two groups holding a linked pair until nothing changes."""
    groups = [[tuple(item)] for item in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if any(linked(a, b) for a in groups[i] for b in groups[j]):
                    groups[i] += groups.pop(j)
                    changed = True
                    break
            if changed:
                break
    return sorted(
        [min(s for s, _ in group), max(e for _, e in group)]
        for group in groups
    )


def brute_points(intervals):
    """Merge by marking points on a half-unit grid and reading the runs."""
    covered = set()
    for start, end in intervals:
        covered.update(range(2 * start, 2 * end + 1))
    result = []
    for point in sorted(covered):
        if point - 1 not in covered:
            result.append([point, point])
        result[-1][1] = point
    return [[s // 2, e // 2] for s, e in result]


class MergeIntervalsTest(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ([[1, 3], [2, 6], [8, 10], [15, 18]],
             [[1, 6], [8, 10], [15, 18]]),
            ([[1, 4], [4, 5]], [[1, 5]]),
            ([[6, 9], [1, 3], [2, 5]], [[1, 5], [6, 9]]),
            ([[1, 4], [4, 6]], [[1, 6]]),
            ([[1, 10], [2, 3], [4, 5], [9, 12]], [[1, 12]]),
            ([[1, 2], [3, 4]], [[1, 2], [3, 4]]),
            ([[5, 5], [1, 2], [5, 5]], [[1, 2], [5, 5]]),
            ([], []),
        ]
        for intervals, expected in cases:
            with self.subTest(intervals=intervals):
                self.assertEqual(merge_intervals(intervals), expected)

    def test_contained_interval_does_not_shorten_the_result(self):
        self.assertEqual(merge_intervals([[1, 10], [2, 3]]), [[1, 10]])

    def test_same_start_in_either_order(self):
        self.assertEqual(merge_intervals([[1, 2], [1, 7]]), [[1, 7]])
        self.assertEqual(merge_intervals([[1, 7], [1, 2]]), [[1, 7]])

    def test_zero_length_at_an_end_is_absorbed(self):
        self.assertEqual(merge_intervals([[3, 3], [1, 3], [1, 1]]), [[1, 3]])

    def test_negative_endpoints(self):
        self.assertEqual(
            merge_intervals([[-1, 0], [-9, -5], [-5, -3]]), [[-9, -3], [-1, 0]]
        )

    def test_tuples_are_accepted_and_lists_are_returned(self):
        self.assertEqual(merge_intervals(((3, 4), (1, 2))), [[1, 2], [3, 4]])

    def test_input_is_not_changed_or_shared(self):
        intervals = [[5, 6], [1, 2], [2, 3]]
        result = merge_intervals(intervals)
        self.assertEqual(intervals, [[5, 6], [1, 2], [2, 3]])
        result[1][1] = 99
        self.assertEqual(intervals, [[5, 6], [1, 2], [2, 3]])

    def test_invalid_intervals(self):
        for bad in BAD_INTERVALS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_intervals([[1, 2], bad])

    def test_random_against_marked_points(self):
        rng = random.Random(52)
        for _ in range(1500):
            intervals = random_intervals(rng, 8, -12, 12)
            with self.subTest(intervals=intervals):
                self.assertEqual(
                    merge_intervals(intervals), brute_points(intervals)
                )

    def test_merging_parts_first_gives_the_same_answer(self):
        rng = random.Random(53)
        for _ in range(300):
            left = random_intervals(rng, 8, -20, 20)
            right = random_intervals(rng, 8, -20, 20)
            self.assertEqual(
                merge_intervals(merge_intervals(left) + merge_intervals(right)),
                merge_intervals(left + right),
            )

    def test_large_input(self):
        count = 100_000
        apart = [[3 * i, 3 * i + 1] for i in range(count)]
        shuffled = apart[:]
        random.Random(54).shuffle(shuffled)
        self.assertEqual(merge_intervals(shuffled), apart)
        chain = [[i, i + 1] for i in range(count)]
        self.assertEqual(merge_intervals(chain), [[0, count]])


class MergeWithGapTest(unittest.TestCase):
    def test_gap_boundary(self):
        days = [[4, 6], [1, 3]]
        self.assertEqual(merge_with_gap(days, 0), [[1, 3], [4, 6]])
        self.assertEqual(merge_with_gap(days, 1), [[1, 6]])
        self.assertEqual(merge_with_gap([[1, 3], [6, 7]], 2), [[1, 3], [6, 7]])
        self.assertEqual(merge_with_gap([[1, 3], [6, 7]], 3), [[1, 7]])

    def test_invalid_arguments(self):
        for bad_gap in (-1, 1.0, True, None, "1"):
            with self.subTest(gap=bad_gap), self.assertRaises(ValueError):
                merge_with_gap([[1, 2]], bad_gap)
        with self.assertRaises(ValueError):
            merge_with_gap([[2, 1]], 1)

    def test_random_against_repeated_joining(self):
        rng = random.Random(55)
        for _ in range(800):
            intervals = random_intervals(rng, 7, -15, 15)
            gap = rng.randint(0, 4)
            expected = brute_groups(
                intervals,
                lambda a, b: max(a[0], b[0]) - min(a[1], b[1]) <= gap,
            )
            with self.subTest(intervals=intervals, gap=gap):
                self.assertEqual(merge_with_gap(intervals, gap), expected)


class MergeHalfOpenTest(unittest.TestCase):
    def test_touching_slots_stay_separate(self):
        self.assertEqual(merge_half_open([[4, 6], [1, 4]]), [[1, 4], [4, 6]])

    def test_overlapping_slots_join(self):
        self.assertEqual(merge_half_open([[3, 6], [1, 4]]), [[1, 6]])
        self.assertEqual(merge_half_open([[1, 9], [2, 3], [9, 10]]),
                         [[1, 9], [9, 10]])
        self.assertEqual(merge_half_open([[1, 2], [1, 2]]), [[1, 2]])
        self.assertEqual(merge_half_open([]), [])

    def test_empty_and_invalid_slots(self):
        for bad in BAD_INTERVALS + [[2, 2]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_half_open([[1, 4], bad])

    def test_random_against_repeated_joining(self):
        rng = random.Random(56)
        for _ in range(800):
            slots = random_intervals(rng, 7, -10, 10, min_length=1)
            expected = brute_groups(
                slots, lambda a, b: max(a[0], b[0]) < min(a[1], b[1])
            )
            with self.subTest(slots=slots):
                self.assertEqual(merge_half_open(slots), expected)


class TotalCoveredTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(total_covered([[1, 5], [3, 8], [10, 12]]), 9)
        self.assertEqual(total_covered([[1, 5]]), 4)
        self.assertEqual(total_covered([[5, 5]]), 0)
        self.assertEqual(total_covered([]), 0)

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            total_covered([[2, 1]])

    def test_random_against_unit_cells(self):
        rng = random.Random(57)
        for _ in range(500):
            intervals = random_intervals(rng, 8, -15, 15)
            cells = set()
            for start, end in intervals:
                cells.update(range(start, end))
            self.assertEqual(total_covered(intervals), len(cells))


class InsertIntervalTest(unittest.TestCase):
    def test_examples_and_edges(self):
        merged = [[1, 2], [4, 6], [9, 10]]
        cases = [
            ([5, 9], [[1, 2], [4, 10]]),
            ([3, 3], [[1, 2], [3, 3], [4, 6], [9, 10]]),
            ([2, 4], [[1, 6], [9, 10]]),
            ([-3, 0], [[-3, 0], [1, 2], [4, 6], [9, 10]]),
            ([11, 12], [[1, 2], [4, 6], [9, 10], [11, 12]]),
            ([0, 20], [[0, 20]]),
        ]
        for new, expected in cases:
            with self.subTest(new=new):
                self.assertEqual(insert_interval(merged, new), expected)
        self.assertEqual(merged, [[1, 2], [4, 6], [9, 10]])
        self.assertEqual(insert_interval([], [1, 2]), [[1, 2]])

    def test_invalid_arguments(self):
        for bad in BAD_INTERVALS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                insert_interval([[1, 2]], bad)
        for merged in ([[4, 6], [1, 2]], [[1, 4], [4, 6]], [[1, 5], [2, 3]],
                       [[2, 1]]):
            with self.subTest(merged=merged), self.assertRaises(ValueError):
                insert_interval(merged, [8, 9])

    def test_random_against_marked_points(self):
        rng = random.Random(58)
        for _ in range(1000):
            merged = brute_points(random_intervals(rng, 7, -15, 15))
            start = rng.randint(-17, 17)
            new = [start, rng.randint(start, 17)]
            with self.subTest(merged=merged, new=new):
                self.assertEqual(
                    insert_interval(merged, new), brute_points(merged + [new])
                )


class IntervalSetTest(unittest.TestCase):
    def test_grows_and_joins(self):
        covered = IntervalSet()
        self.assertEqual(covered.intervals(), [])
        covered.add(5, 6)
        covered.add(1, 2)
        self.assertEqual(covered.intervals(), [[1, 2], [5, 6]])
        covered.add(2, 5)
        self.assertEqual(covered.intervals(), [[1, 6]])

    def test_returned_list_is_a_copy(self):
        covered = IntervalSet()
        covered.add(1, 2)
        covered.intervals()[0][1] = 50
        self.assertEqual(covered.intervals(), [[1, 2]])

    def test_invalid_add_changes_nothing(self):
        covered = IntervalSet()
        covered.add(1, 2)
        for start, end in ((3, 2), (1.5, 2), (True, 4), (0, None)):
            with self.subTest(start=start), self.assertRaises(ValueError):
                covered.add(start, end)
        self.assertEqual(covered.intervals(), [[1, 2]])

    def test_random_against_marked_points_after_every_add(self):
        rng = random.Random(59)
        for _ in range(250):
            covered = IntervalSet()
            seen = []
            for start, end in random_intervals(rng, 12, -25, 25):
                end = min(end, start + rng.randint(0, 8))
                covered.add(start, end)
                seen.append([start, end])
                self.assertEqual(covered.intervals(), brute_points(seen))


def run_sql(intervals):
    """Load the intervals into a new spans table and return the query result."""
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute(
            "CREATE TABLE spans (start_at INTEGER NOT NULL,"
            " end_at INTEGER NOT NULL, CHECK (start_at <= end_at))"
        )
        connection.executemany("INSERT INTO spans VALUES (?, ?)", intervals)
        return merge_rows_in_sql(connection)


class MergeRowsInSqlTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ([[1, 3], [2, 6], [8, 10], [15, 18]], [(1, 6), (8, 10), (15, 18)]),
            ([[4, 5], [1, 4]], [(1, 5)]),
            ([[1, 2], [3, 4]], [(1, 2), (3, 4)]),
            ([[1, 10], [2, 3], [4, 5], [9, 12]], [(1, 12)]),
            ([[5, 5], [1, 2], [5, 5]], [(1, 2), (5, 5)]),
            ([[-3, -1]], [(-3, -1)]),
            ([], []),
        ]
        for intervals, expected in cases:
            with self.subTest(intervals=intervals):
                self.assertEqual(run_sql(intervals), expected)

    def test_random_against_marked_points(self):
        rng = random.Random(60)
        for _ in range(500):
            intervals = random_intervals(rng, 8, -12, 12)
            expected = [tuple(item) for item in brute_points(intervals)]
            with self.subTest(intervals=intervals):
                self.assertEqual(run_sql(intervals), expected)


class AdversarialTest(unittest.TestCase):
    def test_endpoints_beyond_float_precision(self):
        big = 2**53
        apart = [[0, big], [big + 1, big + 2]]
        self.assertEqual(merge_intervals(apart), apart)
        self.assertEqual(merge_with_gap(apart, 1), [[0, big + 2]])
        self.assertEqual(total_covered([[-big, big + 1]]), 2 * big + 1)

    def test_gap_is_measured_from_the_largest_end(self):
        # The gap to 12 is 2 from the end 10, but 9 from the last input end 3.
        items = [[12, 13], [2, 3], [1, 10]]
        self.assertEqual(merge_with_gap(items, 2), [[1, 13]])
        self.assertEqual(merge_with_gap(items, 1), [[1, 10], [12, 13]])

    def test_set_touches_on_both_sides_and_ignores_contained(self):
        covered = IntervalSet()
        for start, end in ((0, 1), (5, 6), (9, 9), (-4, -3)):
            covered.add(start, end)
        covered.add(1, 5)
        self.assertEqual(covered.intervals(), [[-4, -3], [0, 6], [9, 9]])
        covered.add(2, 3)
        covered.add(9, 9)
        self.assertEqual(covered.intervals(), [[-4, -3], [0, 6], [9, 9]])
        covered.add(-10, 20)
        self.assertEqual(covered.intervals(), [[-10, 20]])


class ExhaustiveTest(unittest.TestCase):
    def test_every_ordered_triple_on_a_short_line(self):
        pairs = [[s, e] for s in range(-2, 3) for e in range(s, 3)]
        for triple in itertools.product(pairs, repeat=3):
            expected = brute_points(triple)
            self.assertEqual(merge_intervals(triple), expected)
            covered = IntervalSet()
            for start, end in triple:
                covered.add(start, end)
            self.assertEqual(covered.intervals(), expected)
            self.assertEqual(
                insert_interval(brute_points(triple[:2]), triple[2]), expected
            )

    def test_gap_rule_chains_and_accepts_huge_gaps(self):
        chain = [[8, 8], [0, 0], [4, 4]]
        self.assertEqual(merge_with_gap(chain, 4), [[0, 8]])
        self.assertEqual(merge_with_gap(chain, 3), [[0, 0], [4, 4], [8, 8]])
        self.assertEqual(merge_with_gap([[-5, -5], [10**30, 10**30]], 10**31),
                         [[-5, 10**30]])
        self.assertEqual(merge_with_gap([], 5), [])

    def test_sql_long_early_interval_hides_later_gaps(self):
        rows = [[-9, 9], [-8, -7], [-5, -5], [0, 1], [9, 9], [10, 11], [10, 10]]
        self.assertEqual(run_sql(rows), [(-9, 9), (10, 11)])


if __name__ == "__main__":
    unittest.main()
