"""Tests for u112: overlaps between two sorted lists of closed intervals."""

import copy
import random
import unittest

from solution import (
    all_pair_overlaps,
    half_open_overlaps,
    interval_overlaps,
    short_list_overlaps,
    stream_overlaps,
    unsorted_overlaps,
)

SMALL_A = [[0, 10], [20, 30]]
SMALL_B = [[5, 8], [15, 22]]
SOURCE_A = [[0, 2], [5, 10], [13, 23], [24, 25]]
SOURCE_B = [[1, 5], [8, 12], [15, 24], [25, 26]]
SOURCE_OUTPUT = [[1, 2], [5, 5], [8, 10], [15, 23], [24, 24], [25, 25]]

# Each case is (first, second, expected) with closed, sorted lists.
CLOSED_CASES = [
    (SMALL_A, SMALL_B, [[5, 8], [20, 22]]),
    (SOURCE_A, SOURCE_B, SOURCE_OUTPUT),
    ([[1, 2]], [[2, 3]], [[2, 2]]),
    ([], [], []),
    ([], [[1, 5]], []),
    ([[1, 2], [5, 6]], [[3, 4], [7, 8]], []),
    ([[0, 10]], [[1, 2], [4, 4], [9, 12]], [[1, 2], [4, 4], [9, 10]]),
    ([[1, 5]], [[1, 5]], [[1, 5]]),
    ([[3, 3]], [[3, 3]], [[3, 3]]),
    ([[3, 3]], [[1, 3], [4, 6]], [[3, 3]]),
    ([[1, 5], [6, 9]], [[2, 5], [7, 9]], [[2, 5], [7, 9]]),
    ([[-5, -1]], [[-3, 4]], [[-3, -1]]),
    ([[0, 1], [2, 3]], [[1, 2]], [[1, 1], [2, 2]]),
]


def brute_force(first, second, closed=True):
    """Compare every pair and return the overlaps in sorted order."""
    found = []
    for a_start, a_end in first:
        for b_start, b_end in second:
            start = a_start if a_start > b_start else b_start
            end = a_end if a_end < b_end else b_end
            if start < end or (closed and start == end):
                found.append([start, end])
    return sorted(found)


def random_disjoint(rng, max_count, min_gap):
    """Build a sorted list whose neighbors are at least min_gap apart."""
    intervals = []
    position = rng.randint(-3, 3)
    for _ in range(rng.randint(0, max_count)):
        start = position + rng.randint(0, 3)
        end = start + rng.randint(0, 4)
        intervals.append([start, end])
        position = end + min_gap
    return intervals


def random_any(rng, max_count):
    """Build an unsorted list that may overlap itself."""
    intervals = []
    for _ in range(rng.randint(0, max_count)):
        start = rng.randint(-6, 10)
        intervals.append([start, start + rng.randint(0, 6)])
    return intervals


class BaseTest(unittest.TestCase):
    def test_cases_in_both_argument_orders(self):
        for first, second, expected in CLOSED_CASES:
            with self.subTest(first=first, second=second):
                self.assertEqual(interval_overlaps(first, second), expected)
                self.assertEqual(interval_overlaps(second, first), expected)

    def test_input_is_unchanged_and_not_shared(self):
        first, second = [[1, 5]], [[1, 5]]
        result = interval_overlaps(first, second)
        result[0][0] = 99
        self.assertEqual((first, second), ([[1, 5]], [[1, 5]]))

    def test_accepts_tuples(self):
        self.assertEqual(interval_overlaps(((1, 4),), ((2, 6),)), [[2, 4]])

    def test_invalid_input(self):
        good = [[0, 9]]
        bad_lists = [
            [[3, 1]],
            [[1]],
            [[1, 2, 3]],
            [[5, 6], [1, 2]],
            [[1, 4], [3, 6]],
            [[1, 2], [2, 3]],  # Closed neighbors in one list share the point 2.
        ]
        for bad in bad_lists:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    interval_overlaps(bad, good)
                with self.assertRaises(ValueError):
                    interval_overlaps(good, bad)
                with self.assertRaises(ValueError):
                    interval_overlaps(bad, [])

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(3000):
            first = random_disjoint(rng, 7, 1)
            second = random_disjoint(rng, 7, 1)
            result = interval_overlaps(first, second)
            self.assertEqual(result, brute_force(first, second), (first, second))
            if first and second:
                self.assertLessEqual(len(result), len(first) + len(second) - 1)

    def test_largest_size(self):
        n = 100000
        first = [[4 * i, 4 * i + 2] for i in range(n)]
        second = [[4 * i + 2, 4 * i + 4] for i in range(n)]
        # Neighbors in the zigzag touch, so every even point from 2 is shared.
        expected = [[2 * i, 2 * i] for i in range(1, 2 * n)]
        # assertTrue avoids a slow list diff when the lists differ.
        self.assertTrue(interval_overlaps(first, second) == expected)

    def test_one_interval_covers_the_largest_list(self):
        n = 100000
        points = [[2 * i, 2 * i] for i in range(n)]
        cover = [[0, 10**9]]
        self.assertTrue(interval_overlaps(cover, points) == points)
        self.assertTrue(interval_overlaps(points, cover) == points)

    def test_overlap_at_zero_between_negative_and_positive(self):
        self.assertEqual(interval_overlaps([[-4, 0]], [[0, 0], [1, 2]]), [[0, 0]])


class UnsortedTest(unittest.TestCase):
    def test_shuffled_source_example(self):
        first = [[13, 23], [0, 2], [24, 25], [5, 10]]
        second = [[25, 26], [15, 24], [1, 5], [8, 12]]
        before = copy.deepcopy((first, second))
        self.assertEqual(unsorted_overlaps(first, second), SOURCE_OUTPUT)
        self.assertEqual((first, second), before)

    def test_invalid_input(self):
        for bad in ([[3, 1]], [[1]], [[4, 6], [1, 4]], [[1, 9], [2, 3]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                unsorted_overlaps(bad, [[0, 9]])

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(1500):
            first = random_disjoint(rng, 7, 1)
            second = random_disjoint(rng, 7, 1)
            rng.shuffle(first)
            rng.shuffle(second)
            self.assertEqual(
                unsorted_overlaps(first, second), brute_force(first, second)
            )


class HalfOpenTest(unittest.TestCase):
    def test_source_example_loses_its_single_points(self):
        self.assertEqual(
            half_open_overlaps(SOURCE_A, SOURCE_B), [[1, 2], [8, 10], [15, 23]]
        )

    def test_touching_and_zero_length(self):
        self.assertEqual(half_open_overlaps([[1, 2]], [[2, 3]]), [])
        self.assertEqual(half_open_overlaps([[3, 3]], [[1, 5]]), [])
        self.assertEqual(half_open_overlaps([[3, 3]], [[3, 3]]), [])
        self.assertEqual(half_open_overlaps([[1, 2], [2, 3]], [[0, 9]]), [[1, 2], [2, 3]])

    def test_invalid_input(self):
        for bad in ([[3, 1]], [[1]], [[1, 4], [3, 6]], [[5, 6], [1, 2]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    half_open_overlaps(bad, [])
                with self.assertRaises(ValueError):
                    half_open_overlaps([], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(3000):
            first = random_disjoint(rng, 7, 0)
            second = random_disjoint(rng, 7, 0)
            self.assertEqual(
                half_open_overlaps(first, second),
                brute_force(first, second, closed=False),
                (first, second),
            )

    def test_zero_length_interval_at_a_shared_end(self):
        first = [[1, 3], [3, 3], [3, 5]]
        second = [[0, 3], [3, 3], [3, 4]]
        self.assertEqual(half_open_overlaps(first, second), [[1, 3], [3, 4]])
        self.assertEqual(half_open_overlaps(second, first), [[1, 3], [3, 4]])


class AllPairTest(unittest.TestCase):
    def test_nested_intervals_in_one_list(self):
        first = [[1, 10], [2, 3]]
        second = [[2, 2], [3, 8]]
        self.assertEqual(
            sorted(all_pair_overlaps(first, second)),
            [[2, 2], [2, 2], [3, 3], [3, 8]],
        )

    def test_duplicates_are_kept(self):
        self.assertEqual(
            all_pair_overlaps([[1, 4], [1, 4]], [[4, 6], [4, 6]]), [[4, 4]] * 4
        )

    def test_empty_and_invalid_input(self):
        self.assertEqual(all_pair_overlaps([], [[1, 2]]), [])
        self.assertEqual(all_pair_overlaps([[1, 2]], []), [])
        for bad in ([[3, 1]], [[1]], [[1, 2, 3]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    all_pair_overlaps(bad, [])
                with self.assertRaises(ValueError):
                    all_pair_overlaps([], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(3000):
            first, second = random_any(rng, 7), random_any(rng, 7)
            result = all_pair_overlaps(first, second)
            self.assertEqual(sorted(result), brute_force(first, second), (first, second))
            starts = [start for start, _ in result]
            self.assertEqual(starts, sorted(starts))


class ShortListTest(unittest.TestCase):
    def test_closed_cases(self):
        for first, second, expected in CLOSED_CASES:
            with self.subTest(first=first, second=second):
                self.assertEqual(short_list_overlaps(first, second), expected)
                self.assertEqual(short_list_overlaps(second, first), expected)

    def test_invalid_short_list(self):
        with self.assertRaises(ValueError):
            short_list_overlaps([[5, 6], [1, 2]], [[0, 9]])

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(2000):
            short = random_disjoint(rng, 3, 1)
            long = random_disjoint(rng, 15, 1)
            self.assertEqual(
                short_list_overlaps(short, long), brute_force(short, long), (short, long)
            )

    def test_reads_only_a_few_items_of_the_long_list(self):
        class CountingList(list):
            reads = 0

            def __getitem__(self, index):
                CountingList.reads += 1
                return super().__getitem__(index)

        long = CountingList([2 * i, 2 * i] for i in range(100000))
        self.assertEqual(
            short_list_overlaps([[7, 9], [150001, 150002]], long),
            [[8, 8], [150002, 150002]],
        )
        self.assertLess(CountingList.reads, 100)


class AdversarialTest(unittest.TestCase):
    def test_equal_ends_and_points_next_to_each_other(self):
        first = [[0, 5], [6, 6], [7, 9]]
        second = [[5, 5], [6, 9]]
        expected = [[5, 5], [6, 6], [7, 9]]
        for function in (interval_overlaps, unsorted_overlaps, short_list_overlaps):
            with self.subTest(function=function.__name__):
                self.assertEqual(function(first, second), expected)
                self.assertEqual(function(second, first), expected)
        self.assertEqual(list(stream_overlaps(iter(first), iter(second))), expected)

    def test_short_and_long_intervals_open_at_the_same_start(self):
        first = [[0, 9], [0, 2]]
        second = [[8, 12], [1, 1], [3, 3]]
        self.assertEqual(
            all_pair_overlaps(first, second), [[1, 1], [1, 1], [3, 3], [8, 9]])
        self.assertEqual(
            half_open_overlaps([[0, 0], [0, 3], [3, 3], [3, 6]], [[0, 6]]), [[0, 3], [3, 6]])

class StreamTest(unittest.TestCase):
    def test_closed_cases(self):
        for first, second, expected in CLOSED_CASES:
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    list(stream_overlaps(iter(first), iter(second))), expected
                )
                self.assertEqual(
                    list(stream_overlaps(iter(second), iter(first))), expected
                )

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(1500):
            first = random_disjoint(rng, 7, 1)
            second = random_disjoint(rng, 7, 1)
            self.assertEqual(
                list(stream_overlaps(iter(first), iter(second))),
                brute_force(first, second),
                (first, second),
            )

    def test_first_results_come_before_the_streams_end(self):
        read = []

        def lazy(offset, length):
            for i in range(1000):
                read.append(i)
                yield [10 * i + offset, 10 * i + offset + length]

        result = stream_overlaps(lazy(0, 5), lazy(5, 2))
        self.assertEqual(
            [next(result) for _ in range(3)], [[5, 5], [15, 15], [25, 25]]
        )
        self.assertLessEqual(len(read), 6)

    def test_reads_no_further_than_needed(self):
        read = {"first": 0, "second": 0}

        def counted(name, intervals):
            for interval in intervals:
                read[name] += 1
                yield interval

        points = [[i, i] for i in range(50)]
        result = stream_overlaps(
            counted("first", [[0, 9], [60, 61]]), counted("second", points)
        )
        self.assertEqual(next(result), [0, 0])
        self.assertEqual(read, {"first": 1, "second": 1})
        self.assertEqual(next(result), [1, 1])
        self.assertEqual(read, {"first": 1, "second": 2})

    def test_bad_item_raises_when_it_is_read(self):
        for bad in ([1, 2], [2, 4], [7, 6], [8], [8, 9, 10]):
            with self.subTest(bad=bad):
                result = stream_overlaps(iter([[0, 2], bad]), iter([[1, 20]]))
                self.assertEqual(next(result), [1, 2])
                with self.assertRaises(ValueError):
                    next(result)


if __name__ == "__main__":
    unittest.main()
