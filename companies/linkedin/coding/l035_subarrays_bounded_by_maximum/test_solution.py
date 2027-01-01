"""Tests for l035. The brute force below checks every block directly."""

import random
import unittest

from solution import (
    MaxBoundedCounter,
    count_first_last_max_subarrays,
    count_max_bounded_min_length,
    longest_max_bounded,
)

EXAMPLES = [
    ([3, 1, 1, 3], 6),  # from the source
    ([2, 1, 2], 4),
    ([2, 3, 2], 3),
    ([5, 5, 5], 6),
    ([3, 1, 3, 2, 3], 8),
    ([4, 2, 2, 4, 2], 7),
    ([-1, -3, -1], 4),
    ([], 0),
]

BAD_ENTRIES = [True, 1.0, "1", None]


def good_blocks(nums):
    """Every (start, end) that meets the definition, in order of start."""
    return [
        (i, j)
        for i in range(len(nums))
        for j in range(i, len(nums))
        if nums[i] == nums[j] == max(nums[i : j + 1])
    ]


def random_lists(seed, rounds):
    rng = random.Random(seed)
    for _ in range(rounds):
        size = rng.randint(0, 14)
        spread = rng.randint(0, 5)
        yield [rng.randint(-spread, spread) for _ in range(size)]


class CountTests(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(count_first_last_max_subarrays(nums), expected)
                self.assertEqual(len(good_blocks(nums)), expected)

    def test_single_entry(self):
        for value in (0, -7, 10**20):
            self.assertEqual(count_first_last_max_subarrays([value]), 1)

    def test_strictly_monotone_lists_have_only_single_blocks(self):
        self.assertEqual(count_first_last_max_subarrays([1, 2, 3, 4]), 4)
        self.assertEqual(count_first_last_max_subarrays([4, 3, 2, 1]), 4)

    def test_larger_entry_separates_equal_values(self):
        self.assertEqual(count_first_last_max_subarrays([1, 1, 2, 1, 1]), 7)

    def test_smaller_dip_does_not_close_an_outer_value(self):
        self.assertEqual(count_first_last_max_subarrays([5, 3, 4, 3, 5]), 6)

    def test_zero_is_an_ordinary_value(self):
        self.assertEqual(count_first_last_max_subarrays([0, -1, 0, 0]), 7)
        self.assertEqual(count_first_last_max_subarrays([0, 1, 0, -1, 0]), 6)

    def test_one_entry_closes_many_values_at_once(self):
        # The 9 closes 3, 2 and 1, so the later copies start again.
        self.assertEqual(count_first_last_max_subarrays([9, 3, 2, 1, 9, 1, 2, 3]), 9)

    def test_integers_beyond_float_precision(self):
        big = 2**53
        self.assertEqual(count_first_last_max_subarrays([big, big + 1, big]), 3)
        self.assertEqual(count_first_last_max_subarrays([-big, -big - 1, -big]), 4)

    def test_random_against_brute_force(self):
        for nums in random_lists(35, 1500):
            self.assertEqual(count_first_last_max_subarrays(nums), len(good_blocks(nums)), nums)

    def test_large_inputs(self):
        n = 100_000
        self.assertEqual(count_first_last_max_subarrays([7] * n), n * (n + 1) // 2)
        self.assertEqual(count_first_last_max_subarrays(range(n)), n)
        self.assertEqual(count_first_last_max_subarrays(range(n, 0, -1)), n)

    def test_long_zigzag(self):
        # Every pair of 2s works, and each 1 stands alone.
        k = 50_000
        self.assertEqual(count_first_last_max_subarrays([2, 1] * k), k * (k + 1) // 2 + k)

    def test_equal_values_that_a_larger_one_always_separates(self):
        # Entry i counts the factors of 2 in i, plus 1. Two equal entries always have a larger one between them.
        ruler = [(i & -i).bit_length() for i in range(1, 2**16)]
        self.assertEqual(count_first_last_max_subarrays(ruler), len(ruler))

    def test_one_pass_input_and_no_mutation(self):
        self.assertEqual(count_first_last_max_subarrays(x for x in [2, 1, 2]), 4)
        nums = [3, 1, 3]
        count_first_last_max_subarrays(nums)
        self.assertEqual(nums, [3, 1, 3])

    def test_bad_entries(self):
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_first_last_max_subarrays([1, bad])


class MinLengthTests(unittest.TestCase):
    def test_examples(self):
        nums = [3, 1, 3, 2, 3]
        for min_length, expected in [(1, 8), (2, 3), (3, 3), (4, 1), (5, 1), (6, 0)]:
            with self.subTest(min_length=min_length):
                self.assertEqual(
                    count_max_bounded_min_length(nums, min_length), expected
                )

    def test_empty(self):
        self.assertEqual(count_max_bounded_min_length([], 1), 0)

    def test_random_against_brute_force(self):
        for nums in random_lists(36, 500):
            blocks = good_blocks(nums)
            for k in range(1, len(nums) + 2):
                expected = sum(1 for i, j in blocks if j - i + 1 >= k)
                self.assertEqual(
                    count_max_bounded_min_length(nums, k), expected, (nums, k)
                )

    def test_length_rule_after_a_group_is_closed(self):
        # The outer 2s span five entries. The 1s restart after each 2.
        nums = [2, 1, 1, 1, 2, 1, 1, 1]
        for min_length, expected in [(1, 15), (2, 7), (3, 3), (4, 1), (5, 1), (6, 0)]:
            with self.subTest(min_length=min_length):
                self.assertEqual(
                    count_max_bounded_min_length(nums, min_length), expected
                )

    def test_large_inputs(self):
        n, k = 100_000, 50_000
        m = n - k + 1
        self.assertEqual(count_max_bounded_min_length([7] * n, k), m * (m + 1) // 2)
        self.assertEqual(count_max_bounded_min_length(range(n, 0, -1), 1), n)

    def test_bad_arguments(self):
        for bad in [0, -1] + BAD_ENTRIES:
            with self.subTest(min_length=bad), self.assertRaises(ValueError):
                count_max_bounded_min_length([1, 2], bad)
        for bad in BAD_ENTRIES:
            with self.subTest(entry=bad), self.assertRaises(ValueError):
                count_max_bounded_min_length([1, bad], 1)


class LongestTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_max_bounded([4, 2, 2, 4, 2]), (0, 3))
        self.assertEqual(longest_max_bounded([9]), (0, 0))

    def test_tie_goes_to_the_smallest_start(self):
        self.assertEqual(longest_max_bounded([1, 2, 3]), (0, 0))
        self.assertEqual(longest_max_bounded([1, 1, 5, 2, 2]), (0, 1))

    def test_random_against_brute_force(self):
        for nums in random_lists(37, 1000):
            if nums:
                expected = min(good_blocks(nums), key=lambda b: (b[0] - b[1], b[0]))
                self.assertEqual(longest_max_bounded(nums), expected, nums)

    def test_large_input(self):
        n = 100_000
        self.assertEqual(longest_max_bounded([7] * n), (0, n - 1))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            longest_max_bounded([])
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_max_bounded([1, bad])


class CounterTests(unittest.TestCase):
    def test_example(self):
        counter = MaxBoundedCounter()
        self.assertEqual(counter.total(), 0)
        self.assertEqual([counter.add(x) for x in [2, 1, 2]], [1, 2, 4])
        self.assertEqual(counter.total(), 4)

    def test_every_prefix_against_brute_force(self):
        for nums in random_lists(38, 400):
            counter = MaxBoundedCounter()
            for i, value in enumerate(nums):
                expected = len(good_blocks(nums[: i + 1]))
                self.assertEqual(counter.add(value), expected, nums)
                self.assertEqual(counter.total(), expected)

    def test_bad_value_changes_nothing(self):
        counter = MaxBoundedCounter()
        counter.add(2)
        for bad in BAD_ENTRIES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                counter.add(bad)
        self.assertEqual(counter.total(), 1)
        self.assertEqual(counter.add(2), 3)

    def test_counters_are_independent(self):
        first, second = MaxBoundedCounter(), MaxBoundedCounter()
        first.add(1)
        self.assertEqual(second.add(1), 1)


if __name__ == "__main__":
    unittest.main()
