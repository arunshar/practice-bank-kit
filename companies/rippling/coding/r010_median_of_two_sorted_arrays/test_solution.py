"""Tests for r010. Run with: practicebank test r010 --target solution"""
import itertools
import random
import unittest

from solution import (
    find_median_sorted_arrays,
    kth_smallest_of_two,
    median_of_many,
)


def brute_median(*lists):
    """Join all lists, sort the values and read the middle."""
    merged = sorted(itertools.chain.from_iterable(lists))
    middle = len(merged) // 2
    if len(merged) % 2 == 1:
        return float(merged[middle])
    return (merged[middle - 1] + merged[middle]) / 2


def sorted_lists(max_length, values):
    """Return every sorted list with at most max_length items from values."""
    return [
        list(combo)
        for length in range(max_length + 1)
        for combo in itertools.combinations_with_replacement(values, length)
    ]


def random_sorted(rng, length, bound):
    return sorted(rng.randint(-bound, bound) for _ in range(length))


class CountingList:
    """A read-only list that counts reads and rejects slices, scans and bad indices."""

    def __init__(self, values):
        self._values = values
        self.reads = 0

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        if not isinstance(index, int):
            raise AssertionError("slicing copies values and breaks the time bound")
        if not 0 <= index < len(self._values):
            raise AssertionError(f"index {index} is outside the list")
        self.reads += 1
        return self._values[index]

    def __iter__(self):
        raise AssertionError("a full scan breaks the time bound")


class MedianOfTwoTest(unittest.TestCase):
    def check(self, nums1, nums2, expected):
        """Check both argument orders and the return type."""
        for first, second in ((nums1, nums2), (nums2, nums1)):
            with self.subTest(first=first, second=second):
                result = find_median_sorted_arrays(first, second)
                self.assertEqual(result, expected)
                self.assertIsInstance(result, float)

    def test_first_examples(self):
        self.check([1, 3], [2], 2.0)
        self.check([1, 2], [3, 4], 2.5)
        self.check([4, 5, 6], [1, 2], 4.0)

    def test_one_empty_list(self):
        self.check([], [7], 7.0)
        self.check([], [2, 3], 2.5)
        self.check([], [1, 2, 9], 2.0)

    def test_both_empty_raises(self):
        with self.assertRaises(ValueError):
            find_median_sorted_arrays([], [])

    def test_shorter_list_is_on_one_side(self):
        self.check([5], [1, 2, 3, 4], 3.0)
        self.check([1], [2, 3, 4, 5], 3.0)
        self.check([1, 2, 3], [4, 5, 6], 3.5)
        self.check([1, 2], [3, 4, 5], 3.0)

    def test_equal_values(self):
        self.check([2, 2], [2, 2, 2], 2.0)
        self.check([1, 2, 2], [2, 3], 2.0)
        self.check([1, 1], [1, 2], 1.0)
        self.check([1, 1], [2, 2], 1.5)

    def test_negative_average_is_not_rounded(self):
        self.check([-5, -3], [-2, -1], -2.5)
        self.check([-1], [0], -0.5)

    def test_ties_across_the_cut_with_zero_and_negatives(self):
        self.check([-1, 0, 0], [0, 0, 1], 0.0)
        self.check([-7, -7], [-7, -6, -6, -6], -6.5)

    def test_value_limits(self):
        self.check([-(10**6)] * 1000, [10**6] * 1000, 0.0)
        self.check([10**6] * 1000, [10**6] * 999, 1000000.0)

    def test_inputs_are_not_changed(self):
        first, second = [1, 4, 6], [2, 3]
        find_median_sorted_arrays(first, second)
        self.assertEqual((first, second), ([1, 4, 6], [2, 3]))

    def test_every_small_input(self):
        lists = sorted_lists(4, range(4))
        for first, second in itertools.product(lists, repeat=2):
            if first or second:
                a, b = CountingList(first), CountingList(second)
                result = find_median_sorted_arrays(a, b)
                self.assertEqual(result, brute_median(first, second), (first, second))

    def test_random_against_brute_force(self):
        rng = random.Random(58)
        for _ in range(3000):
            bound = rng.choice([2, 10, 10**6])
            first = random_sorted(rng, rng.randint(0, 30), bound)
            second = random_sorted(rng, rng.randint(0, 30), bound)
            if first or second:
                result = find_median_sorted_arrays(first, second)
                self.assertEqual(result, brute_median(first, second), (first, second))

    def test_random_at_full_size(self):
        rng = random.Random(1000)
        for _ in range(50):
            first = random_sorted(rng, rng.randint(900, 1000), 10**6)
            second = random_sorted(rng, rng.randint(0, 1000), 10**6)
            self.check(first, second, brute_median(first, second))

    def test_one_value_at_every_place_in_a_long_list(self):
        for size in (99, 100):
            long = list(range(-size, size, 2))
            for value in range(-size - 2, size + 3):
                self.check([value], long, brute_median([value], long))

    def test_whole_shorter_list_goes_left_or_right(self):
        # With an odd total, a cut that is off by one returns a wrong value. With an even
        # total it only swaps the two middle values, so an even case can hide the bug.
        for size in (1, 2, 7, 8, 1000):
            low, high = list(range(size)), list(range(size, 2 * size + 1))
            self.check(low, high, float(size))
            self.check([-v for v in reversed(low)], [-v for v in reversed(high)], float(-size))

    def test_long_runs_of_equal_values(self):
        self.check([0] * 1000, [0] * 1000, 0.0)
        self.check([0] * 1000, [0] * 999 + [1], 0.0)
        for zeros in range(12):
            first = [0] * zeros + [1] * (11 - zeros)
            for more in range(13):
                second = [0] * more + [1] * (12 - more)
                self.check(first, second, brute_median(first, second))
                self.check(first, second[1:], brute_median(first, second[1:]))

    def test_reads_grow_with_log_of_shorter_list(self):
        # The search needs at most bit_length(m) steps with 2 reads, then at most 4 reads.
        # The slack of 2 reads per step also admits the two-comparison version.
        rng = random.Random(4)
        for short, long in ((0, 1000), (1, 1000), (15, 1000), (1000, 1000)):
            for _ in range(20):
                first = random_sorted(rng, short, 10**6)
                second = random_sorted(rng, long, 10**6)
                a, b = CountingList(first), CountingList(second)
                self.assertEqual(
                    find_median_sorted_arrays(a, b), brute_median(first, second)
                )
                self.assertLessEqual(a.reads + b.reads, 4 * short.bit_length() + 8)

    def test_huge_virtual_lists(self):
        # A range supports len and indexing without storing its values.
        size = 10**15
        evens, odds = range(0, 2 * size, 2), range(1, 2 * size, 2)
        self.assertEqual(find_median_sorted_arrays(evens, odds), size - 0.5)


    def test_values_beyond_32_bits(self):
        big = 2**52
        self.check([big - 1], [big], big - 0.5)
        self.check([-big, big], [-big, big], 0.0)

    def test_tuples_are_accepted(self):
        self.check((1, 3), (2, 4), 2.5)


class KthSmallestTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(kth_smallest_of_two([1, 3, 5], [2, 4], 1), 1)
        self.assertEqual(kth_smallest_of_two([1, 3, 5], [2, 4], 4), 4)
        self.assertEqual(kth_smallest_of_two([1, 1], [1, 2], 3), 1)

    def test_bad_k_raises(self):
        for k in (-1, 0, 4):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kth_smallest_of_two([1, 2], [3], k)
        with self.assertRaises(ValueError):
            kth_smallest_of_two([], [], 1)

    def test_one_empty_list_at_both_limits(self):
        for first, second in (([], [-3, 0, 0, 8]), ([-3, 0, 0, 8], [])):
            found = [kth_smallest_of_two(first, second, k) for k in range(1, 5)]
            self.assertEqual(found, [-3, 0, 0, 8])
            for k in (0, 5):
                self.assertRaises(ValueError, kth_smallest_of_two, first, second, k)

    def test_every_k_of_every_small_input(self):
        lists = sorted_lists(4, range(3))
        for first, second in itertools.product(lists, repeat=2):
            merged = sorted(first + second)
            for k, expected in enumerate(merged, start=1):
                a, b = CountingList(first), CountingList(second)
                self.assertEqual(kth_smallest_of_two(a, b, k), expected, (first, second, k))

    def test_random_against_brute_force(self):
        rng = random.Random(59)
        for _ in range(500):
            first = random_sorted(rng, rng.randint(0, 40), 50)
            second = random_sorted(rng, rng.randint(1, 8), 50)
            for k, expected in enumerate(sorted(first + second), start=1):
                self.assertEqual(kth_smallest_of_two(first, second, k), expected)

    def test_reads_stay_logarithmic(self):
        size = 10**6
        for k in (1, 2, size, size + 1, 2 * size):
            a, b = CountingList(range(0, 2 * size, 2)), CountingList(range(1, 2 * size, 2))
            self.assertEqual(kth_smallest_of_two(a, b, k), k - 1)
            self.assertLessEqual(a.reads + b.reads, 4 * size.bit_length() + 8)


class MedianOfManyTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(median_of_many([[1, 4], [2], [3, 9]]), 3.0)
        self.assertEqual(median_of_many([[1], [], [10], [2, 3]]), 2.5)

    def test_result_is_a_float(self):
        self.assertIsInstance(median_of_many([[4]]), float)
        self.assertIsInstance(median_of_many([[4, 4]]), float)

    def test_negative_values_and_ties(self):
        self.assertEqual(median_of_many([[-9, -4], [-4], [], [-3]]), -4.0)
        self.assertEqual(median_of_many([[-2], [-1]]), -1.5)
        self.assertEqual(median_of_many([[-5, -5], [-5, -5], [-5]]), -5.0)

    def test_huge_virtual_lists(self):
        # A merge or a scan of these ranges would never finish.
        size = 10**9
        lists = [range(-size, size + 1), range(-size, size + 1, 2), range(0), range(5, 6)]
        self.assertEqual(median_of_many(lists), 0.0)
        self.assertEqual(median_of_many([range(0, size), range(size, 2 * size)]), size - 0.5)

    def test_no_values_raises(self):
        for lists in ([], [[]], [[], []]):
            with self.subTest(lists=lists), self.assertRaises(ValueError):
                median_of_many(lists)

    def test_random_against_brute_force(self):
        rng = random.Random(60)
        for _ in range(1500):
            bound = rng.choice([1, 10, 10**6])
            count = rng.randint(1, 6)
            lists = [random_sorted(rng, rng.randint(0, 8), bound) for _ in range(count)]
            if any(lists):
                self.assertEqual(median_of_many(lists), brute_median(*lists), lists)


if __name__ == "__main__":
    unittest.main()
