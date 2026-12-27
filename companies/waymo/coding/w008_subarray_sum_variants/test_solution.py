"""Tests for the subarray sum variants. Run: practicebank test w008 --target solution"""

import random
import unittest

from solution import (
    count_subarrays_divisible_by,
    count_subarrays_with_sum,
    find_subarray_with_sum,
    has_subarray_with_sum,
    longest_balanced_subarray,
    longest_subarray_bounds,
    longest_subarray_with_sum,
)

MAIN = [3, 4, -7, 1, 3, 3, 1, -4]


def brute_runs(nums):
    """List (start, end, sum) for every non-empty subarray, directly from the definition."""
    n = len(nums)
    return [(i, j, sum(nums[i : j + 1])) for i in range(n) for j in range(i, n)]


def brute_find(nums, k):
    hits = [(j, i) for i, j, s in brute_runs(nums) if s == k]
    if not hits:
        return None
    end, start = min(hits)
    return start, end


def brute_longest_bounds(nums, k):
    hits = [(-(j - i + 1), i, j) for i, j, s in brute_runs(nums) if s == k]
    if not hits:
        return None
    _, start, end = min(hits)
    return start, end


class QuestionExamples(unittest.TestCase):
    def test_example_1_target_seven(self):
        self.assertIs(has_subarray_with_sum(MAIN, 7), True)
        self.assertEqual(count_subarrays_with_sum(MAIN, 7), 4)
        self.assertEqual(find_subarray_with_sum(MAIN, 7), (0, 1))
        self.assertEqual(longest_subarray_with_sum(MAIN, 7), 6)
        self.assertEqual(longest_subarray_bounds(MAIN, 7), (0, 5))

    def test_example_2_no_match(self):
        self.assertIs(has_subarray_with_sum([2, 4, 6], 5), False)
        self.assertEqual(count_subarrays_with_sum([2, 4, 6], 5), 0)
        self.assertIsNone(find_subarray_with_sum([2, 4, 6], 5))
        self.assertEqual(longest_subarray_with_sum([2, 4, 6], 5), 0)
        self.assertIsNone(longest_subarray_bounds([2, 4, 6], 5))

    def test_example_3_zero_target(self):
        self.assertEqual(count_subarrays_with_sum([0, 0, 0], 0), 6)
        self.assertEqual(longest_subarray_with_sum([0, 0, 0], 0), 3)

    def test_example_4_divisible(self):
        self.assertEqual(count_subarrays_divisible_by([2, -4, 5, 3], 3), 3)

    def test_example_5_balanced(self):
        self.assertEqual(longest_balanced_subarray([0, 0, 1, 0, 1, 1, 1]), 6)


class EdgeCases(unittest.TestCase):
    def test_empty_array(self):
        for k in (0, 1, -1):
            self.assertIs(has_subarray_with_sum([], k), False)
            self.assertEqual(count_subarrays_with_sum([], k), 0)
            self.assertIsNone(find_subarray_with_sum([], k))
            self.assertIsNone(longest_subarray_bounds([], k))
            self.assertEqual(longest_subarray_with_sum([], k), 0)
        self.assertEqual(count_subarrays_divisible_by([], 3), 0)
        self.assertEqual(longest_balanced_subarray([]), 0)

    def test_empty_run_does_not_match_zero(self):
        self.assertIs(has_subarray_with_sum([1, 2], 0), False)
        self.assertEqual(count_subarrays_with_sum([1, 2], 0), 0)
        self.assertIsNone(find_subarray_with_sum([1, 2], 0))
        self.assertIsNone(longest_subarray_bounds([1, 2], 0))

    def test_single_element(self):
        self.assertEqual(count_subarrays_with_sum([5], 5), 1)
        self.assertEqual(find_subarray_with_sum([5], 5), (0, 0))
        self.assertEqual(longest_subarray_with_sum([5], 5), 1)
        self.assertEqual(count_subarrays_with_sum([5], 4), 0)

    def test_match_starts_at_index_zero(self):
        self.assertEqual(count_subarrays_with_sum([1, 2, 3], 6), 1)
        self.assertEqual(longest_subarray_bounds([1, 2, 3], 6), (0, 2))

    def test_match_is_last_element(self):
        self.assertEqual(find_subarray_with_sum([1, 1, 9], 9), (2, 2))

    def test_negative_target(self):
        self.assertEqual(count_subarrays_with_sum([-1, -1, 1], -1), 3)
        self.assertEqual(longest_subarray_bounds([-1, -1, 1], -1), (0, 2))

    def test_growing_window_would_miss_this(self):
        # The running sum passes the target before a negative value brings it back.
        self.assertIs(has_subarray_with_sum([5, 4, -6], 3), True)
        self.assertEqual(find_subarray_with_sum([5, 4, -6], 3), (0, 2))

    def test_find_tie_smallest_end_then_smallest_start(self):
        self.assertEqual(find_subarray_with_sum([1, -1, 4], 4), (0, 2))
        self.assertEqual(find_subarray_with_sum([4, 1, -1], 4), (0, 0))

    def test_longest_tie_is_leftmost(self):
        self.assertEqual(longest_subarray_bounds([2, 2, 5, 2, 2], 4), (0, 1))

    def test_target_equal_to_a_prefix_but_not_a_later_run(self):
        # Swapping prefix - k for k - prefix or prefix + k changes these answers.
        self.assertEqual(count_subarrays_with_sum([1, -3], 3), 0)
        self.assertEqual(count_subarrays_with_sum([1, -3], -3), 1)
        self.assertEqual(find_subarray_with_sum([1, -3], -3), (1, 1))

    def test_zeros_around_a_match(self):
        self.assertEqual(count_subarrays_with_sum([0, 0, 5, 0], 5), 6)
        self.assertEqual(find_subarray_with_sum([0, 0, 5, 0], 5), (0, 2))
        self.assertEqual(longest_subarray_bounds([0, 0, 5, 0], 5), (0, 3))

    def test_large_values(self):
        big = 2**62
        self.assertEqual(count_subarrays_with_sum([big, big, big], 2 * big), 2)

    def test_long_input(self):
        n = 20_000
        zeros = [0] * n
        expected = n * (n + 1) // 2
        self.assertEqual(count_subarrays_with_sum(zeros, 0), expected)
        self.assertEqual(count_subarrays_divisible_by(zeros, 7), expected)
        self.assertEqual(longest_subarray_with_sum(zeros, 0), n)

    def test_input_is_not_changed(self):
        nums = list(MAIN)
        bits = [0, 1, 0]
        has_subarray_with_sum(nums, 7)
        count_subarrays_with_sum(nums, 7)
        find_subarray_with_sum(nums, 7)
        longest_subarray_bounds(nums, 7)
        count_subarrays_divisible_by(nums, 3)
        longest_balanced_subarray(bits)
        self.assertEqual(nums, MAIN)
        self.assertEqual(bits, [0, 1, 0])


class DivisibleAndBalanced(unittest.TestCase):
    def test_negative_sums(self):
        self.assertEqual(count_subarrays_divisible_by([-1, 2, 9], 2), 2)
        self.assertEqual(count_subarrays_divisible_by([-2, 7], 5), 1)
        self.assertEqual(count_subarrays_divisible_by([-5], 5), 1)

    def test_divisor_larger_than_every_sum(self):
        # Only the runs with sum 0 qualify: [1, -1], [-1, 1] and [0].
        self.assertEqual(count_subarrays_divisible_by([1, -1, 1, 5, 0], 10**18), 3)

    def test_divisor_one_counts_everything(self):
        self.assertEqual(count_subarrays_divisible_by([3, -8, 0, 2], 1), 10)

    def test_divisor_below_one_is_rejected(self):
        for k in (0, -1, -5):
            with self.subTest(k=k), self.assertRaises(ValueError):
                count_subarrays_divisible_by([1, 2], k)
        with self.assertRaises(ValueError):
            count_subarrays_divisible_by([], 0)

    def test_one_symbol_only(self):
        self.assertEqual(longest_balanced_subarray([0, 0, 0]), 0)
        self.assertEqual(longest_balanced_subarray([1]), 0)

    def test_whole_array_balanced(self):
        self.assertEqual(longest_balanced_subarray([1, 1, 0, 0]), 4)

    def test_other_symbols_are_rejected(self):
        for bits in ([0, 2], [-1, 1], [0, 1, 7]):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                longest_balanced_subarray(bits)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_sum_variants(self):
        rng = random.Random(8)
        for _ in range(1500):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(0, 11))]
            k = rng.randint(-7, 7)
            matches = [run for run in brute_runs(nums) if run[2] == k]
            longest = max((j - i + 1 for i, j, _ in matches), default=0)
            with self.subTest(nums=nums, k=k):
                self.assertIs(has_subarray_with_sum(nums, k), bool(matches))
                self.assertEqual(count_subarrays_with_sum(nums, k), len(matches))
                self.assertEqual(find_subarray_with_sum(nums, k), brute_find(nums, k))
                self.assertEqual(longest_subarray_with_sum(nums, k), longest)
                self.assertEqual(longest_subarray_bounds(nums, k), brute_longest_bounds(nums, k))

    def test_divisible(self):
        rng = random.Random(974)
        for _ in range(800):
            nums = [rng.randint(-20, 20) for _ in range(rng.randint(0, 11))]
            k = rng.randint(1, 9)
            expected = sum(1 for _, _, s in brute_runs(nums) if s % k == 0)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(count_subarrays_divisible_by(nums, k), expected)

    def test_balanced(self):
        rng = random.Random(525)
        for _ in range(800):
            bits = [rng.randint(0, 1) for _ in range(rng.randint(0, 12))]
            expected = max(
                (j - i + 1 for i, j, s in brute_runs(bits) if 2 * s == j - i + 1),
                default=0,
            )
            with self.subTest(bits=bits):
                self.assertEqual(longest_balanced_subarray(bits), expected)


if __name__ == "__main__":
    unittest.main()
