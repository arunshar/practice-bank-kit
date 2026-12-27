"""Tests for b073. Run with: practicebank test b073 --target solution"""
import itertools
import random
import unittest
from collections import Counter

from solution import (
    above_one_third,
    above_one_third_baseline,
    above_one_third_unsorted,
    above_one_third_with_counts,
    at_least_fraction,
    more_than_fraction,
    occurrences,
)

# The first four rows are the source examples. The other rows are mine.
SORTED_CASES = [
    ([1, 2, 3], []),
    ([1, 1, 2, 3, 4], [1]),
    ([1, 1, 2, 4, 4], [1, 4]),
    ([1, 2, 3, 4, 5, 6, 7], []),
    ([1, 1, 2, 2, 3, 3], []),
    ([1, 2, 2], [2]),
    ([1, 1, 2], [1]),
    ([7, 7, 7, 7], [7]),
    ([1, 2, 3, 4, 4], [4]),
    ([0, 1, 1, 1, 2, 3, 4], [1]),
    ([-5, -5, -1, 0, 0], [-5, 0]),
    ([], []),
    ([5], [5]),
    ([5, 6], [5, 6]),
    ([5, 5], [5]),
]


def brute(nums, k, strict=True):
    """Count every value, then compare count * k with n in whole numbers."""
    n = len(nums)
    return sorted(
        v for v, c in Counter(nums).items() if c * k > n or (not strict and c * k == n)
    )


class CountingList:
    """A read-only sequence that counts how many elements are read."""

    def __init__(self, values):
        self._values = values
        self.reads = 0

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        if not isinstance(index, int) or not 0 <= index < len(self._values):
            raise IndexError(index)
        self.reads += 1
        return self._values[index]


class ThreeBlocks:
    """A sorted sequence of zeros, ones and twos that computes each cell on demand."""

    def __init__(self, zeros, ones, twos):
        self._ends = (zeros, zeros + ones, zeros + ones + twos)

    def __len__(self):
        return self._ends[2]

    def __getitem__(self, index):
        return (index >= self._ends[0]) + (index >= self._ends[1])


class BaseTests(unittest.TestCase):
    def test_examples_and_edges(self):
        for nums, expected in SORTED_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(above_one_third(nums), expected)

    def test_linear_scan_examples(self):
        for nums, expected in SORTED_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(above_one_third_baseline(nums), expected)

    def test_every_small_sorted_list(self):
        for n in range(10):
            for combo in itertools.combinations_with_replacement(range(5), n):
                nums = list(combo)
                expected = brute(nums, 3)
                self.assertEqual(above_one_third(nums), expected, nums)
                self.assertEqual(above_one_third_baseline(nums), expected, nums)

    def test_every_block_position_at_the_threshold(self):
        # One block of equal values slides over a list of distinct values.
        for n in range(3, 25):
            for length in (n // 3, n // 3 + 1, n // 3 + 2):
                for start in range(n - length + 1):
                    nums = list(range(n))
                    nums[start:start + length] = [start] * length
                    self.assertEqual(above_one_third(nums), brute(nums, 3), nums)

    def test_random_against_brute_force(self):
        rng = random.Random(73)
        for _ in range(3000):
            n = rng.randint(3, 60)
            top = rng.randint(0, 8)
            nums = sorted(rng.randint(-top, top) for _ in range(n))
            expected = brute(nums, 3)
            self.assertEqual(above_one_third(nums), expected, nums)
            self.assertEqual(above_one_third_baseline(nums), expected, nums)

    def test_input_is_not_changed(self):
        nums = [1, 1, 2, 4, 4]
        above_one_third(nums)
        self.assertEqual(nums, [1, 1, 2, 4, 4])

    def test_reads_are_logarithmic(self):
        n = 300_000
        need = n // 3 + 1
        inputs = [
            list(range(n)),
            [0] * n,
            [0] * need + [1] * (n - 2 * need) + [2] * need,
            [0] * (n // 3) + [1] * (n // 3) + [2] * (n // 3),
        ]
        for values in inputs:
            nums = CountingList(values)
            self.assertEqual(above_one_third(nums), brute(values, 3))
            # Two probes, each with one binary search and one final check.
            self.assertLessEqual(nums.reads, 2 * (2 + need.bit_length()))

    def test_list_too_long_to_scan(self):
        # The list has 3 * 10**12 + 2 cells and is never stored, so a scan cannot finish.
        third = 10**12
        n = 3 * third + 2
        cases = [
            (third + 1, third + 1, [0, 2]),  # both blocks are just long enough
            (third, third + 1, [1, 2]),
            (third + 1, third, [0, 1]),
            (third, third, [1]),
            (n, 0, [0]),
        ]
        for left, right, expected in cases:
            with self.subTest(left=left, right=right):
                nums = CountingList(ThreeBlocks(left, n - left - right, right))
                self.assertEqual(above_one_third(nums), expected)
                self.assertLessEqual(nums.reads, 100)

    def test_block_that_covers_both_probes(self):
        # n = 8 gives the probes 2 and 5. The block of 1s covers both of them.
        self.assertEqual(above_one_third([0, 0, 1, 1, 1, 1, 2, 2]), [1])
        self.assertEqual(above_one_third((0, 1, 1, 1, 1, 1, 1, 2)), [1])


class FractionTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(more_than_fraction([1, 1, 2, 3, 3, 4, 5], 4), [1, 3])
        self.assertEqual(more_than_fraction([1, 1, 2, 2, 3, 3], 3), [])
        self.assertEqual(at_least_fraction([1, 1, 2, 2, 3, 3], 3), [1, 2, 3])

    def test_k_one_and_large_k(self):
        self.assertEqual(more_than_fraction([2, 2, 2], 1), [])
        self.assertEqual(at_least_fraction([2, 2, 2], 1), [2])
        self.assertEqual(at_least_fraction([2, 2, 3], 1), [])
        self.assertEqual(more_than_fraction([1, 2, 2], 3), [2])
        self.assertEqual(more_than_fraction([1, 2, 2], 100), [1, 2])
        self.assertEqual(at_least_fraction([1, 2, 2], 100), [1, 2])

    def test_empty_list(self):
        self.assertEqual(more_than_fraction([], 4), [])
        self.assertEqual(at_least_fraction([], 4), [])

    def test_bad_k_raises(self):
        for function in (more_than_fraction, at_least_fraction):
            for k in (0, -1, -3, 2.5, True, "3", None):
                with self.subTest(function=function.__name__, k=k):
                    with self.assertRaises(ValueError):
                        function([1, 1, 2], k)

    def test_random_against_brute_force(self):
        rng = random.Random(730)
        for _ in range(4000):
            n = rng.randint(0, 40)
            k = rng.randint(1, 12)
            top = rng.randint(0, 12)
            nums = sorted(rng.randint(0, top) for _ in range(n))
            self.assertEqual(more_than_fraction(nums, k), brute(nums, k), (nums, k))
            self.assertEqual(
                at_least_fraction(nums, k), brute(nums, k, strict=False), (nums, k)
            )


def brute_pairs(nums):
    """Return (value, count) pairs for the values that pass the base rule."""
    counts = Counter(nums)
    return [(v, counts[v]) for v in brute(nums, 3)]


class CountTests(unittest.TestCase):
    def test_occurrences_examples_and_edges(self):
        nums = [1, 1, 2, 4, 4]
        for value, expected in ((4, 2), (1, 2), (2, 1), (3, 0), (0, 0), (5, 0)):
            with self.subTest(value=value):
                self.assertEqual(occurrences(nums, value), expected)
        self.assertEqual(occurrences([], 1), 0)
        self.assertEqual(occurrences([6, 6, 6], 6), 3)
        self.assertEqual(nums, [1, 1, 2, 4, 4])

    def test_pairs_examples_and_edges(self):
        self.assertEqual(above_one_third_with_counts([1, 1, 2, 4, 4]), [(1, 2), (4, 2)])
        for nums, expected in SORTED_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(
                    above_one_third_with_counts(nums),
                    [(v, nums.count(v)) for v in expected],
                )

    def test_every_block_position_for_pairs(self):
        for n in range(1, 25):
            for length in range(max(1, n // 3), min(n, n // 3 + 2) + 1):
                for start in range(n - length + 1):
                    nums = list(range(n))
                    nums[start:start + length] = [start] * length
                    self.assertEqual(above_one_third_with_counts(nums), brute_pairs(nums), nums)

    def test_random_against_brute_force(self):
        rng = random.Random(731)
        for _ in range(3000):
            n = rng.randint(0, 50)
            top = rng.randint(0, 8)
            nums = sorted(rng.randint(-top, top) for _ in range(n))
            self.assertEqual(above_one_third_with_counts(nums), brute_pairs(nums), nums)
            value = rng.randint(-top - 1, top + 1)
            self.assertEqual(occurrences(nums, value), nums.count(value), (nums, value))

    def test_long_list_is_not_scanned(self):
        third = 10**12
        n = 3 * third + 2
        nums = CountingList(ThreeBlocks(third + 1, third, third + 1))
        self.assertEqual(
            above_one_third_with_counts(nums), [(0, third + 1), (2, third + 1)]
        )
        self.assertEqual(occurrences(nums, 1), n - 2 * (third + 1))
        self.assertLessEqual(nums.reads, 300)


class UnsortedTests(unittest.TestCase):
    def test_example_and_edges(self):
        self.assertEqual(above_one_third_unsorted([4, 1, 2, 1, 4]), [1, 4])
        self.assertEqual(above_one_third_unsorted([1, 2, 3]), [])
        self.assertEqual(above_one_third_unsorted([3, 1, 2, 1, 2, 3]), [])
        self.assertEqual(above_one_third_unsorted([]), [])
        self.assertEqual(above_one_third_unsorted([9]), [9])

    def test_every_small_list(self):
        for n in range(8):
            for combo in itertools.product(range(4), repeat=n):
                nums = list(combo)
                self.assertEqual(above_one_third_unsorted(nums), brute(nums, 3), nums)

    def test_random_against_brute_force(self):
        rng = random.Random(7300)
        for _ in range(3000):
            n = rng.randint(3, 50)
            top = rng.randint(1, 6)
            nums = [rng.randint(-top, top) for _ in range(n)]
            self.assertEqual(above_one_third_unsorted(nums), brute(nums, 3), nums)


class AdversarialTests(unittest.TestCase):
    def test_huge_magnitudes_around_zero(self):
        big = 10**30
        nums = [-big, -big, 0, big, big]
        self.assertEqual(above_one_third(nums), [-big, big])
        self.assertEqual(above_one_third_with_counts(nums), [(-big, 2), (big, 2)])
        self.assertEqual(occurrences(nums, 0), 1)

    def test_k_at_and_just_past_the_length(self):
        nums = [1, 2, 2, 3]
        self.assertEqual(more_than_fraction(nums, 4), [2])
        self.assertEqual(more_than_fraction(nums, 5), [1, 2, 3])
        self.assertEqual(at_least_fraction(nums, 4), [1, 2, 3])
        self.assertEqual(at_least_fraction(nums, 3), [2])


if __name__ == "__main__":
    unittest.main()
