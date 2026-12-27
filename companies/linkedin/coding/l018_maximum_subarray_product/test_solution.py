"""Tests for l018. Run with: practicebank test l018 --target solution"""

import itertools
import random
import unittest

from solution import max_product, max_product_range


def brute_range(nums):
    """Check every subarray and apply the tie rule directly."""
    best = None
    for start in range(len(nums)):
        product = 1
        for end in range(start, len(nums)):
            product *= nums[end]
            # Starts and ends are visited in increasing order, so only a
            # strictly larger product may replace the current choice.
            if best is None or product > best[0]:
                best = (product, start, end)
    return best


class MaxProductTests(unittest.TestCase):
    def check(self, nums, expected):
        self.assertEqual(max_product(nums), expected)

    def test_source_example_mixed_signs(self):
        self.check([2, 3, -2, 4], 6)

    def test_source_example_zero_between_negatives(self):
        self.check([-2, 0, -1], 0)

    def test_source_suggested_input_two_negatives(self):
        self.check([-2, 3, -4], 24)

    def test_single_elements(self):
        for value in (-5, 0, 7):
            with self.subTest(value=value):
                self.check([value], value)

    def test_odd_number_of_negatives(self):
        self.check([-1, -2, -3], 6)
        self.check([2, -5, -2, -4, 3], 24)

    def test_best_is_first_or_last_element(self):
        self.check([5, 0, 2], 5)
        self.check([0, 2], 2)
        self.check([-3, 0, 1, 4], 4)

    def test_negatives_split_by_zero_do_not_combine(self):
        self.check([-9, 0, -9, 0, 3], 3)

    def test_ones_and_minus_ones(self):
        self.check([-1, -1], 1)
        self.check([1, -1, 1], 1)
        self.check([-1, 0], 0)

    def test_int32_limits(self):
        self.check([-2] + [2] * 30, 2 ** 30)
        self.check([2] * 30 + [-1], 2 ** 30)

    def test_exact_beyond_int32(self):
        self.check([10] * 25, 10 ** 25)
        self.check([-10] * 25, 10 ** 24)

    def test_longest_input(self):
        nums = [1, -1] * 10000
        nums[0] = 7
        nums[-1] = -9
        # There are 10000 negatives, so the whole list has a positive product.
        self.check(nums, 63)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            max_product([])

    def test_input_not_changed(self):
        nums = [2, -3, 0, -4]
        max_product(nums)
        max_product_range(nums)
        self.assertEqual(nums, [2, -3, 0, -4])

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(4000):
            low, high = rng.choice([(-10, 10), (-2, 2), (-1, 1), (-10, -1)])
            nums = [rng.randint(low, high) for _ in range(rng.randint(1, 12))]
            with self.subTest(nums=nums):
                self.check(nums, brute_range(nums)[0])


class MaxProductRangeTests(unittest.TestCase):
    def check(self, nums, expected):
        self.assertEqual(max_product_range(nums), expected)

    def test_examples(self):
        self.check([2, 3, -2, 4], (6, 0, 1))
        self.check([-2, 3, -4], (24, 0, 2))
        self.check([2, -5, -2, -4, 3], (24, 2, 4))
        self.check([-5], (-5, 0, 0))

    def test_tie_prefers_smallest_start(self):
        self.check([6, 0, 6], (6, 0, 0))
        self.check([1, 4], (4, 0, 1))

    def test_tie_prefers_smallest_end(self):
        self.check([4, 1, 1], (4, 0, 0))

    def test_zero_reaches_back_to_the_first_position(self):
        self.check([-2, 0, -1], (0, 0, 1))
        self.check([-1, -1, 0], (1, 0, 1))
        self.check([0, -1, 0], (0, 0, 0))

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            max_product_range([])

    def test_random_against_brute_force(self):
        rng = random.Random(152)
        for _ in range(4000):
            low, high = rng.choice([(-10, 10), (-2, 2), (-1, 1), (-3, 0)])
            nums = [rng.randint(low, high) for _ in range(rng.randint(1, 10))]
            with self.subTest(nums=nums):
                self.check(nums, brute_range(nums))


class AdversarialTests(unittest.TestCase):
    def test_every_short_list_of_small_numbers(self):
        for size in range(1, 7):
            for values in itertools.product((-2, -1, 0, 1, 2), repeat=size):
                nums = list(values)
                expected = brute_range(nums)
                self.assertEqual(max_product_range(nums), expected, nums)
                self.assertEqual(max_product(nums), expected[0], nums)

    def test_run_restarts_after_many_zeros(self):
        nums = [0] * 1000 + [-3, -5] + [0] * 1000 + [14]
        self.assertEqual(max_product(nums), 15)
        self.assertEqual(max_product_range(nums), (15, 1000, 1001))

    def test_ones_before_a_tie_belong_to_the_answer(self):
        self.assertEqual(max_product_range([-1, 1, 1, -1, 1]), (1, 0, 3))
        self.assertEqual(max_product_range([0, 1, -1, -6, 6, 1]), (36, 1, 4))


if __name__ == "__main__":
    unittest.main()
