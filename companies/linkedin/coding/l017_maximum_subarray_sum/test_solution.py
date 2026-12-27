"""Tests for l017: Maximum subarray sum."""

import itertools
import random
import unittest

from solution import (
    RangeBestSum,
    max_circular_subarray_sum,
    max_subarray_range,
    max_subarray_sum,
)

SOURCE_EXAMPLE = [-2, 1, -3, 4, -1, 2, 1, -5, 4]


def brute_range(nums):
    """Try every block. Sort by sum, then smallest start, then smallest end."""
    blocks = [
        (-sum(nums[i : j + 1]), i, j)
        for i in range(len(nums))
        for j in range(i, len(nums))
    ]
    negative_sum, start, end = min(blocks)
    return -negative_sum, start, end


def brute_circular(nums):
    n = len(nums)
    return max(
        sum(nums[(i + step) % n] for step in range(length))
        for i in range(n)
        for length in range(1, n + 1)
    )


def random_lists(seed, count, max_length=9, bound=4):
    """Small values give many zeros and ties."""
    rng = random.Random(seed)
    for _ in range(count):
        size = rng.randint(1, max_length)
        low, high = rng.choice([(-bound, bound), (-bound, -1), (-1, 1), (-bound, 0)])
        yield [rng.randint(low, high) for _ in range(size)]


class MaxSubarraySumTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(max_subarray_sum(SOURCE_EXAMPLE), 6)

    def test_own_examples(self):
        self.assertEqual(max_subarray_sum([-3, -1, -2]), -1)
        self.assertEqual(max_subarray_sum([5]), 5)
        self.assertEqual(max_subarray_sum([1, 2, 3]), 6)

    def test_edges(self):
        self.assertEqual(max_subarray_sum([-7]), -7)
        self.assertEqual(max_subarray_sum([0]), 0)
        self.assertEqual(max_subarray_sum([-1, 0, -2]), 0)
        self.assertEqual(max_subarray_sum([-5, 9]), 9)
        self.assertEqual(max_subarray_sum([9, -5]), 9)
        self.assertEqual(max_subarray_sum([3, -2, 4]), 5)

    def test_limits(self):
        n = 100_000
        self.assertEqual(max_subarray_sum([10_000] * n), 10**9)
        self.assertEqual(max_subarray_sum([-10_000] * n), -10_000)
        # Each pair adds 1, and the last entry -1 is dropped.
        self.assertEqual(max_subarray_sum([2, -1] * (n // 2)), n // 2 + 1)

    def test_input_that_can_be_read_once(self):
        self.assertEqual(max_subarray_sum(iter(SOURCE_EXAMPLE)), 6)

    def test_input_is_not_changed(self):
        nums = list(SOURCE_EXAMPLE)
        max_subarray_sum(nums)
        self.assertEqual(nums, SOURCE_EXAMPLE)

    def test_random_against_brute_force(self):
        for nums in random_lists(17, 2000):
            with self.subTest(nums=nums):
                self.assertEqual(max_subarray_sum(nums), brute_range(nums)[0])


class MaxSubarrayRangeTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_subarray_range(SOURCE_EXAMPLE), (6, 3, 6))
        self.assertEqual(max_subarray_range([0, 3, -3, 3]), (3, 0, 1))

    def test_ties_and_zeros(self):
        self.assertEqual(max_subarray_range([0, 0, 0]), (0, 0, 0))
        self.assertEqual(max_subarray_range([-1, -1]), (-1, 0, 0))
        self.assertEqual(max_subarray_range([2, 0]), (2, 0, 0))
        self.assertEqual(max_subarray_range([1, -1, 5]), (5, 0, 2))
        self.assertEqual(max_subarray_range([-1, 5]), (5, 1, 1))

    def test_random_against_brute_force(self):
        for nums in random_lists(53, 2000):
            with self.subTest(nums=nums):
                self.assertEqual(max_subarray_range(nums), brute_range(nums))


class MaxCircularSubarraySumTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_circular_subarray_sum([5, -3, 5]), 10)
        self.assertEqual(max_circular_subarray_sum(SOURCE_EXAMPLE), 6)

    def test_edges(self):
        self.assertEqual(max_circular_subarray_sum([-2, -3]), -2)
        self.assertEqual(max_circular_subarray_sum([-4]), -4)
        # The whole circle counts each entry once.
        self.assertEqual(max_circular_subarray_sum([3]), 3)
        self.assertEqual(max_circular_subarray_sum([1, 2, 3]), 6)
        self.assertEqual(max_circular_subarray_sum([-1, 0, -2]), 0)

    def test_input_that_can_be_read_once(self):
        self.assertEqual(max_circular_subarray_sum(iter([5, -3, 5])), 10)

    def test_random_against_brute_force(self):
        for nums in random_lists(918, 2000, max_length=8):
            with self.subTest(nums=nums):
                self.assertEqual(max_circular_subarray_sum(nums), brute_circular(nums))


class RangeBestSumTest(unittest.TestCase):
    def test_source_example_and_update(self):
        index = RangeBestSum(SOURCE_EXAMPLE)
        self.assertEqual(index.best(0, 8), 6)
        self.assertEqual(index.best(0, 2), 1)
        self.assertEqual(index.best(7, 7), -5)
        index.set(7, 0)
        self.assertEqual(index.best(0, 8), 10)

    def test_single_entry(self):
        index = RangeBestSum([-3])
        self.assertEqual(index.best(0, 0), -3)
        index.set(0, 4)
        self.assertEqual(index.best(0, 0), 4)

    def test_every_range_for_many_sizes(self):
        rng = random.Random(3)
        for size in range(1, 18):
            nums = [rng.randint(-5, 5) for _ in range(size)]
            index = RangeBestSum(nums)
            for start in range(size):
                for end in range(start, size):
                    with self.subTest(nums=nums, start=start, end=end):
                        self.assertEqual(
                            index.best(start, end),
                            brute_range(nums[start : end + 1])[0],
                        )

    def test_random_updates_against_brute_force(self):
        rng = random.Random(4)
        for size in (1, 2, 3, 7, 12):
            nums = [rng.randint(-5, 5) for _ in range(size)]
            index = RangeBestSum(nums)
            for _ in range(200):
                position = rng.randrange(size)
                nums[position] = rng.randint(-5, 5)
                index.set(position, nums[position])
                start = rng.randrange(size)
                end = rng.randrange(start, size)
                self.assertEqual(
                    index.best(start, end), brute_range(nums[start : end + 1])[0]
                )

    def test_many_calls_on_a_large_list(self):
        n = 100_000
        index = RangeBestSum([1] * n)
        for step in range(2000):
            index.set(step, 2)
            self.assertEqual(index.best(0, n - 1), n + step + 1)

    def test_the_numbers_are_copied(self):
        nums = [1, 2]
        index = RangeBestSum(nums)
        nums[0] = 100
        self.assertEqual(index.best(0, 1), 3)

    def test_bad_indices(self):
        index = RangeBestSum([1, 2, 3])
        for start, end in [(-1, 1), (0, 3), (2, 1), (0, -1), (3, 3), (True, 2), (0, 1.0)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                index.best(start, end)
        for position in (-1, 3, True, "0"):
            with self.subTest(position=position), self.assertRaises(ValueError):
                index.set(position, 1)

    def test_rejected_update_changes_nothing(self):
        index = RangeBestSum([1, 2, 3])
        for value in (1.5, None, "4", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                index.set(1, value)
        self.assertEqual(index.best(0, 2), 6)


class BadInputTest(unittest.TestCase):
    def test_empty_and_wrong_types(self):
        calls = (
            max_subarray_sum,
            max_subarray_range,
            max_circular_subarray_sum,
            RangeBestSum,
        )
        for call in calls:
            for nums in ([], iter([]), [1, 2.0], [True], ["1"], [None], "12"):
                with self.subTest(call=call.__name__, nums=nums):
                    with self.assertRaises(ValueError):
                        call(nums)


class AdversarialTest(unittest.TestCase):
    def test_every_short_list_of_small_numbers(self):
        for size in range(1, 6):
            for values in itertools.product((-2, -1, 0, 1), repeat=size):
                nums = list(values)
                expected = brute_range(nums)
                self.assertEqual(max_subarray_sum(nums), expected[0], nums)
                self.assertEqual(max_subarray_range(nums), expected, nums)
                self.assertEqual(
                    max_circular_subarray_sum(nums), brute_circular(nums), nums)
                self.assertEqual(
                    RangeBestSum(nums).best(0, size - 1), expected[0], nums)

    def test_integers_beyond_64_bits(self):
        big = 10**30
        self.assertEqual(max_subarray_sum([big, -1, big]), 2 * big - 1)
        self.assertEqual(max_subarray_sum([-big, -big - 1]), -big)
        self.assertEqual(max_circular_subarray_sum([big, -big, 1]), big + 1)

    def test_error_in_the_last_entry_is_found(self):
        for call in (max_subarray_sum, max_subarray_range, max_circular_subarray_sum):
            with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                call([5, -1, False])


if __name__ == "__main__":
    unittest.main()
