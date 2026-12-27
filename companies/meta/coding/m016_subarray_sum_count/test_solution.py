"""Tests for m016: count subarrays whose sum equals k."""
import random
import unittest

from solution import (
    count_subarrays_divisible_by,
    count_subarrays_with_sum,
    count_subarrays_with_sum_nonnegative,
    longest_subarray_with_sum,
)


def all_subarrays(nums):
    """Yield (length, sum) for every non-empty subarray, by direct summation."""
    for start in range(len(nums)):
        for stop in range(start + 1, len(nums) + 1):
            yield stop - start, sum(nums[start:stop])


def brute_count(nums, k):
    return sum(1 for _, s in all_subarrays(nums) if s == k)


def brute_longest(nums, k):
    return max((n for n, s in all_subarrays(nums) if s == k), default=0)


def brute_divisible(nums, k):
    return sum(1 for _, s in all_subarrays(nums) if s % k == 0)


NOT_INTEGERS = (None, 1.0, "1", True, False)


class CountTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(count_subarrays_with_sum([1, 1, 1], 2), 2)
        self.assertEqual(count_subarrays_with_sum([1, 2, 3], 3), 2)

    def test_source_example_with_corrected_answer(self):
        # The source prints 4. Direct enumeration gives 2.
        nums = [3, 4, -7, 1, 2, -1]
        self.assertEqual(brute_count(nums, 0), 2)
        self.assertEqual(count_subarrays_with_sum(nums, 0), 2)

    def test_empty_input(self):
        self.assertEqual(count_subarrays_with_sum([], 0), 0)
        self.assertEqual(count_subarrays_with_sum([], 5), 0)

    def test_one_element(self):
        self.assertEqual(count_subarrays_with_sum([5], 5), 1)
        self.assertEqual(count_subarrays_with_sum([5], 0), 0)
        self.assertEqual(count_subarrays_with_sum([0], 0), 1)
        self.assertEqual(count_subarrays_with_sum([-5], -5), 1)

    def test_all_zeros(self):
        self.assertEqual(count_subarrays_with_sum([0, 0, 0], 0), 6)
        self.assertEqual(count_subarrays_with_sum([0, 0, 0], 1), 0)

    def test_negative_values(self):
        self.assertEqual(count_subarrays_with_sum([4, -1], 3), 1)
        self.assertEqual(count_subarrays_with_sum([-1, -1, 1], 0), 1)
        self.assertEqual(count_subarrays_with_sum([-1, -1, -1], -2), 2)

    def test_empty_subarray_never_counts(self):
        self.assertEqual(count_subarrays_with_sum([1, 2, 3], 0), 0)

    def test_large_input(self):
        n = 100_000
        self.assertEqual(count_subarrays_with_sum([0] * n, 0), n * (n + 1) // 2)
        self.assertEqual(count_subarrays_with_sum([1] * n, 10), n - 9)

    def test_input_unchanged(self):
        nums = [3, 0, -3, 3]
        for function in (count_subarrays_with_sum, longest_subarray_with_sum,
                         count_subarrays_divisible_by):
            function(nums, 3)
            self.assertEqual(nums, [3, 0, -3, 3])

    def test_k_must_be_an_integer(self):
        for bad in NOT_INTEGERS:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                count_subarrays_with_sum([1, 2], bad)


class LongestTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_subarray_with_sum([1, -1, 5, -2, 3], 3), 4)
        self.assertEqual(longest_subarray_with_sum([3, 4, -7, 1, 2, -1], 0), 4)

    def test_whole_list(self):
        self.assertEqual(longest_subarray_with_sum([1, 2, 3], 6), 3)

    def test_none_found(self):
        self.assertEqual(longest_subarray_with_sum([1, 2, 3], 7), 0)
        self.assertEqual(longest_subarray_with_sum([1, 2, 3], 0), 0)
        self.assertEqual(longest_subarray_with_sum([], 0), 0)

    def test_zeros_extend_the_answer(self):
        self.assertEqual(longest_subarray_with_sum([0, 0, 0], 0), 3)
        self.assertEqual(longest_subarray_with_sum([1, 0, 0, 2, 0], 2), 4)

    def test_k_must_be_an_integer(self):
        for bad in NOT_INTEGERS:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                longest_subarray_with_sum([1, 2], bad)


class DivisibleTests(unittest.TestCase):
    def test_example(self):
        nums = [4, 5, 0, -2, -3, 1]
        self.assertEqual(brute_divisible(nums, 5), 7)
        self.assertEqual(count_subarrays_divisible_by(nums, 5), 7)

    def test_zero_and_negative_multiples_count(self):
        self.assertEqual(count_subarrays_divisible_by([0], 7), 1)
        self.assertEqual(count_subarrays_divisible_by([-7], 7), 1)
        self.assertEqual(count_subarrays_divisible_by([-1, 2, 9], 2), 2)

    def test_no_match_and_empty(self):
        self.assertEqual(count_subarrays_divisible_by([5], 9), 0)
        self.assertEqual(count_subarrays_divisible_by([], 3), 0)

    def test_one_divides_everything(self):
        self.assertEqual(count_subarrays_divisible_by([3, -8, 2, 5], 1), 10)

    def test_bad_k(self):
        for bad in (0, -1, -5) + NOT_INTEGERS:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                count_subarrays_divisible_by([1, 2], bad)


class NonnegativeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_subarrays_with_sum_nonnegative([0, 3, 0], 3), 4)
        self.assertEqual(count_subarrays_with_sum_nonnegative([1, 1, 1], 2), 2)
        self.assertEqual(count_subarrays_with_sum_nonnegative([1, 2, 3], 3), 2)

    def test_zero_target_and_empty(self):
        self.assertEqual(count_subarrays_with_sum_nonnegative([0, 0, 0], 0), 6)
        self.assertEqual(count_subarrays_with_sum_nonnegative([1, 0, 2], 0), 1)
        self.assertEqual(count_subarrays_with_sum_nonnegative([], 0), 0)

    def test_negative_target_gives_zero(self):
        self.assertEqual(count_subarrays_with_sum_nonnegative([1, 0, 2], -1), 0)

    def test_negative_value_is_rejected(self):
        for nums in ([-1], [1, 2, -3], [-1, 1]):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                count_subarrays_with_sum_nonnegative(nums, 1)

    def test_input_unchanged(self):
        nums = [2, 0, 1]
        count_subarrays_with_sum_nonnegative(nums, 2)
        self.assertEqual(nums, [2, 0, 1])

    def test_k_must_be_an_integer(self):
        for bad in NOT_INTEGERS:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                count_subarrays_with_sum_nonnegative([1, 2], bad)


class RandomizedTests(unittest.TestCase):
    def test_signed_values_against_brute_force(self):
        rng = random.Random(16)
        for _ in range(1500):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(0, 14))]
            k = rng.randint(-6, 6)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(count_subarrays_with_sum(nums, k), brute_count(nums, k))
                self.assertEqual(longest_subarray_with_sum(nums, k), brute_longest(nums, k))
                divisor = abs(k) + 1
                self.assertEqual(count_subarrays_divisible_by(nums, divisor),
                                 brute_divisible(nums, divisor))

    def test_nonnegative_values_against_brute_force(self):
        rng = random.Random(560)
        for _ in range(1000):
            nums = [rng.randint(0, 3) for _ in range(rng.randint(0, 14))]
            k = rng.randint(-1, 8)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(count_subarrays_with_sum_nonnegative(nums, k),
                                 brute_count(nums, k))

class AdversarialTests(unittest.TestCase):
    def test_many_repeated_prefix_sums(self):
        # The prefix sums alternate between 1 and 0, so both values repeat often.
        pairs = 50_000
        nums = [1, -1] * pairs
        zero_sum = pairs * (pairs + 1) // 2 + pairs * (pairs - 1) // 2
        self.assertEqual(count_subarrays_with_sum(nums, 0), zero_sum)
        self.assertEqual(longest_subarray_with_sum(nums, 0), 2 * pairs)
        self.assertEqual(longest_subarray_with_sum(nums, 1), 2 * pairs - 1)
        self.assertEqual(longest_subarray_with_sum(nums, -1), 2 * pairs - 1)

    def test_values_beyond_64_bits(self):
        big = 10**30
        self.assertEqual(count_subarrays_with_sum([big, 1, -big, -1], 0), 1)
        self.assertEqual(count_subarrays_with_sum([big, 1, -big], 1), 2)
        self.assertEqual(count_subarrays_divisible_by([big + 1, -1], 10), 1)

    def test_divisor_larger_than_every_sum(self):
        self.assertEqual(count_subarrays_divisible_by([1, -1, 2, -2], 1000), 3)

    def test_zeros_on_both_sides_of_the_match(self):
        self.assertEqual(count_subarrays_with_sum_nonnegative([0, 0, 5, 0, 0, 0], 5), 12)


if __name__ == "__main__":
    unittest.main()
