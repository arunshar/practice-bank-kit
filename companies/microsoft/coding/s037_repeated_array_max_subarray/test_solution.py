"""Tests for s037: Maximum subarray sum, then over K concatenations."""

import itertools
import random
import unittest

from solution import (
    DEFAULT_MODULUS,
    max_repeated_subarray_sum,
    max_repeated_subarray_sum_mod,
    max_repeated_subarray_sum_stream,
    max_subarray_sum,
)

CLASSIC = [-2, 1, -3, 4, -1, 2, 1, -5, 4]

# (nums, k, answer with nonempty blocks)
REPEATED_EXAMPLES = [
    ([1, 2], 3, 9),
    ([3, -4, 2], 1, 3),
    ([3, -4, 2], 2, 5),
    ([3, -4, 2], 5, 8),
    ([3, -6, 2], 5, 5),
    ([-3, -1, -2], 4, -1),
]


def brute(nums, k=1):
    """Build all k copies and try every nonempty block."""
    long_list = list(nums) * k
    best = None
    for start in range(len(long_list)):
        running = 0
        for value in long_list[start:]:
            running += value
            if best is None or running > best:
                best = running
    return best


def random_lists(seed, count, max_length=6, bound=4):
    """Small values give many zeros, ties and totals near 0."""
    rng = random.Random(seed)
    for _ in range(count):
        size = rng.randint(1, max_length)
        low, high = rng.choice([(-bound, bound), (-bound, -1), (-1, 1), (-bound, 0)])
        yield [rng.randint(low, high) for _ in range(size)], rng.randint(1, 6)


class MaxSubarraySumTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_subarray_sum(CLASSIC), 6)
        self.assertEqual(max_subarray_sum([-3, -1, -2]), -1)

    def test_edges(self):
        self.assertEqual(max_subarray_sum([-7]), -7)
        self.assertEqual(max_subarray_sum([0]), 0)
        self.assertEqual(max_subarray_sum([-1, 0, -2]), 0)
        self.assertEqual(max_subarray_sum([-5, 9]), 9)
        self.assertEqual(max_subarray_sum([9, -5]), 9)
        self.assertEqual(max_subarray_sum([3, -2, 4]), 5)

    def test_input_that_can_be_read_once(self):
        self.assertEqual(max_subarray_sum(iter(CLASSIC)), 6)

    def test_random_against_brute_force(self):
        for nums, _ in random_lists(17, 1500, max_length=9):
            with self.subTest(nums=nums):
                self.assertEqual(max_subarray_sum(nums), brute(nums))


class RepeatedTest(unittest.TestCase):
    def test_examples(self):
        for nums, k, expected in REPEATED_EXAMPLES:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(max_repeated_subarray_sum(nums, k), expected)
                self.assertEqual(max_repeated_subarray_sum_stream(nums, k), expected)

    def test_single_entry(self):
        for k in (1, 2, 3, 10):
            self.assertEqual(max_repeated_subarray_sum([4], k), 4 * k)
            self.assertEqual(max_repeated_subarray_sum([0], k), 0)
            self.assertEqual(max_repeated_subarray_sum([-4], k), -4)

    def test_one_copy_with_total_zero(self):
        # Extra copies add nothing, but the block across one join still wins.
        for k in (2, 3, 50):
            self.assertEqual(max_repeated_subarray_sum([2, -4, 2], k), 4)
        self.assertEqual(max_repeated_subarray_sum([2, -4, 2], 1), 2)

    def test_two_copies_may_use_an_entry_twice(self):
        # A circular list would give 3 here, because it uses each entry once.
        self.assertEqual(max_repeated_subarray_sum([3, -1], 2), 5)

    def test_empty_block_rule(self):
        self.assertEqual(max_repeated_subarray_sum([-3, -1], 4), -1)
        self.assertEqual(max_repeated_subarray_sum([-3, -1], 4, allow_empty=True), 0)
        self.assertEqual(max_repeated_subarray_sum([-3, -1], 1, allow_empty=True), 0)
        self.assertEqual(max_repeated_subarray_sum([3, -4, 2], 5, allow_empty=True), 8)

    def test_tuple_and_unchanged_input(self):
        self.assertEqual(max_repeated_subarray_sum((3, -4, 2), 5), 8)
        nums = [3, -4, 2]
        max_repeated_subarray_sum(nums, 5)
        self.assertEqual(nums, [3, -4, 2])

    def test_stream_reads_once(self):
        self.assertEqual(max_repeated_subarray_sum_stream(iter([3, -4, 2]), 5), 8)

    def test_random_against_brute_force(self):
        for nums, k in random_lists(1191, 3000):
            expected = brute(nums, k)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(max_repeated_subarray_sum(nums, k), expected)
                self.assertEqual(max_repeated_subarray_sum_stream(nums, k), expected)
                self.assertEqual(
                    max_repeated_subarray_sum(nums, k, allow_empty=True),
                    max(0, expected),
                )
                self.assertEqual(
                    max_repeated_subarray_sum_mod(nums, k, 5), max(0, expected) % 5
                )

    def test_every_short_list(self):
        for size in range(1, 5):
            for values in itertools.product((-2, -1, 0, 1, 2), repeat=size):
                nums = list(values)
                for k in (1, 2, 3, 4):
                    expected = brute(nums, k)
                    self.assertEqual(
                        max_repeated_subarray_sum(nums, k), expected, (nums, k))
                    self.assertEqual(
                        max_repeated_subarray_sum_stream(nums, k), expected, (nums, k))

    def test_where_the_best_block_sits(self):
        cases = [
            ([1, 9, -50, -1], 7, 10),  # inside one copy, total below 0
            ([-1, 3, -1], 4, 6),  # both ends are trimmed, total above 0
            ([5, -5], 9, 5),  # total 0, so extra copies add nothing
            ([-10**30, 10**30 + 1], 3, 10**30 + 3),  # no overflow
        ]
        for nums, k, expected in cases:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(brute(nums, k), expected)
                self.assertEqual(max_repeated_subarray_sum(nums, k), expected)
                self.assertEqual(max_repeated_subarray_sum_stream(nums, k), expected)

    def test_stream_checks_k_before_it_reads(self):
        numbers = iter([1, 2])
        with self.assertRaises(ValueError):
            max_repeated_subarray_sum_stream(numbers, 0)
        self.assertEqual(list(numbers), [1, 2])

    def test_large_inputs(self):
        n, k = 100_000, 10**9
        self.assertEqual(max_repeated_subarray_sum([10_000] * n, k), 10**18)
        self.assertEqual(max_repeated_subarray_sum_stream([10_000] * n, k), 10**18)
        self.assertEqual(max_repeated_subarray_sum([-10_000] * n, k), -10_000)
        # One copy adds 1. Only the leading -1 of the long list is dropped.
        nums = [-1, 2] + [0] * (n - 2)
        self.assertEqual(max_repeated_subarray_sum(nums, k), k + 1)
        self.assertEqual(max_repeated_subarray_sum_stream(nums, k), k + 1)


class ModTest(unittest.TestCase):
    def test_default_modulus(self):
        self.assertEqual(DEFAULT_MODULUS, 10**9 + 7)
        self.assertEqual(max_repeated_subarray_sum_mod([1, 2], 3), 9)
        self.assertEqual(max_repeated_subarray_sum_mod([-1, -2], 7), 0)
        self.assertEqual(
            max_repeated_subarray_sum_mod([10_000] * 100_000, 10**9),
            10**18 % (10**9 + 7),
        )

    def test_modulus_edges(self):
        self.assertEqual(max_repeated_subarray_sum_mod([1, 2], 3, 9), 0)
        self.assertEqual(max_repeated_subarray_sum_mod([1, 2], 3, 10), 9)
        self.assertEqual(max_repeated_subarray_sum_mod([1, 2], 3, 1), 0)

    def test_largest_sum_is_chosen_before_reduction(self):
        # The true answer is 10. Reducing the entries first would lose it.
        self.assertEqual(max_repeated_subarray_sum_mod([10, -1], 1, 7), 3)

    def test_bad_modulus(self):
        for modulus in (0, -7, True, 7.0, None):
            with self.subTest(modulus=modulus), self.assertRaises(ValueError):
                max_repeated_subarray_sum_mod([1], 1, modulus)


class BadInputTest(unittest.TestCase):
    REPEATED = (
        max_repeated_subarray_sum,
        max_repeated_subarray_sum_mod,
        max_repeated_subarray_sum_stream,
    )

    def test_bad_numbers(self):
        for nums in ([], (), [1, 2.0], [True], ["1"], [None], "12", [5, -1, False]):
            with self.subTest(nums=nums):
                with self.assertRaises(ValueError):
                    max_subarray_sum(nums)
                for call in self.REPEATED:
                    with self.assertRaises(ValueError):
                        call(nums, 2)

    def test_empty_list_when_the_empty_block_counts(self):
        with self.assertRaises(ValueError):
            max_repeated_subarray_sum([], 2, allow_empty=True)

    def test_bad_k(self):
        for call in self.REPEATED:
            for k in (0, -1, True, 2.0, "2", None):
                with self.subTest(call=call.__name__, k=k):
                    with self.assertRaises(ValueError):
                        call([1, 2], k)


if __name__ == "__main__":
    unittest.main()
