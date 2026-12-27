"""Tests for l041. Run with: practicebank test l041 --target solution"""

import random
import unittest

from solution import (
    k_smallest_products,
    k_smallest_products_signed,
    k_smallest_products_simple,
    kth_smallest_product,
)


def reference(first, second, k):
    """Build each product, sort them all and keep the first k."""
    products = []
    for a in first:
        for b in second:
            products.append(a * b)
    products.sort()
    return products[:k]


LIST_FUNCTIONS = (
    k_smallest_products_simple,
    k_smallest_products,
    k_smallest_products_signed,
)
SIGNED_FUNCTIONS = (k_smallest_products_simple, k_smallest_products_signed)


class NonNegativeTests(unittest.TestCase):
    def check(self, first, second, k, expected):
        for function in LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(first, second, k), expected)

    def test_example_1(self):
        self.check([1, 3, 5], [2, 4, 6], 4, [2, 4, 6, 6])

    def test_example_2_repeated_values(self):
        self.check([1, 1, 2], [1, 2, 3], 5, [1, 1, 2, 2, 2])

    def test_example_3_zero(self):
        self.check([0, 2], [3, 5, 7], 4, [0, 0, 0, 6])

    def test_example_4_k_larger_than_pair_count(self):
        self.check([2, 3], [4], 10, [8, 12])

    def test_k_equals_pair_count(self):
        self.check([1, 2], [3, 4], 4, [3, 4, 6, 8])

    def test_k_zero(self):
        self.check([1, 2], [3, 4], 0, [])

    def test_empty_inputs(self):
        self.check([], [1, 2], 3, [])
        self.check([1, 2], [], 3, [])
        self.check([], [], 3, [])

    def test_single_row_and_single_column(self):
        self.check([2], [1, 2, 3], 2, [2, 4])
        self.check([1, 2, 3], [2], 2, [2, 4])

    def test_later_row_enters_early(self):
        self.check([1, 2, 3, 4], [1, 100, 200, 300], 5, [1, 2, 3, 4, 100])

    def test_all_zero(self):
        self.check([0, 0], [0, 0], 3, [0, 0, 0])

    def test_inputs_are_not_changed(self):
        for function in LIST_FUNCTIONS:
            first, second = [1, 2, 3], [4, 5]
            function(first, second, 4)
            self.assertEqual((first, second), ([1, 2, 3], [4, 5]))

    def test_small_k_on_huge_inputs(self):
        huge = range(1, 10**9 + 1)
        self.assertEqual(k_smallest_products(huge, huge, 6), [1, 2, 2, 3, 3, 4])

    def test_negative_value_raises(self):
        with self.assertRaises(ValueError):
            k_smallest_products([-1, 2], [3], 1)
        with self.assertRaises(ValueError):
            k_smallest_products([3], [-1, 2], 1)
        with self.assertRaises(ValueError):
            k_smallest_products([], [-1, 2], 1)

    def test_bad_k_raises(self):
        for function in LIST_FUNCTIONS:
            for bad in (-1, 1.5, True, None, "2"):
                with self.subTest(function=function.__name__, k=bad):
                    with self.assertRaises(ValueError):
                        function([1, 2], [3], bad)


class SignedTests(unittest.TestCase):
    def check(self, first, second, k, expected):
        for function in SIGNED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(first, second, k), expected)

    def test_example_signed(self):
        self.check([-3, 1], [-2, 4], 3, [-12, -2, 4])

    def test_all_pairs(self):
        self.check([-3, 1], [-2, 4], 9, [-12, -2, 4, 6])

    def test_both_all_negative(self):
        self.check([-5, -2], [-4, -3, -1], 4, [2, 5, 6, 8])

    def test_one_side_negative(self):
        self.check([-5, -2], [1, 3], 3, [-15, -6, -5])

    def test_zeros_between_signs(self):
        self.check([-1, 0, 1], [-1, 0, 1], 9, [-1, -1, 0, 0, 0, 0, 0, 1, 1])

    def test_huge_k_and_longer_first_input(self):
        first, second = [-2, -2, 0, 0, 3], [-1, 0]
        self.check(first, second, 10**18, [-3] + [0] * 7 + [2, 2])
        self.check([0], [-1, 0, 1], 10**18, [0, 0, 0])

    def test_long_second_input(self):
        huge = range(-(10**9), 10**9 + 1)
        self.assertEqual(
            k_smallest_products_signed([-1, 2], huge, 3),
            [-2 * 10**9, -2 * 10**9 + 2, -2 * 10**9 + 4],
        )
        self.assertEqual(
            k_smallest_products_signed(huge, [-2, 1], 3),
            [-2 * 10**9, -2 * 10**9 + 2, -2 * 10**9 + 4],
        )


class KthTests(unittest.TestCase):
    def test_example_kth(self):
        self.assertEqual(kth_smallest_product([-3, 1], [-2, 4], 3), 4)

    def test_each_position_in_small_input(self):
        first, second = [-4, -1, 0, 0, 3], [-3, 0, 2, 2]
        expected = reference(first, second, 20)
        actual = [kth_smallest_product(first, second, k) for k in range(1, 21)]
        self.assertEqual(actual, expected)

    def test_large_position(self):
        huge = range(1, 10**9 + 1)
        self.assertEqual(kth_smallest_product([1, 1], huge, 2 * 123_456_789), 123_456_789)
        self.assertEqual(kth_smallest_product([-1], huge, 1), -(10**9))
        self.assertEqual(kth_smallest_product(huge, [-1], 10**9), -1)

    def test_values_beyond_64_bits(self):
        self.assertEqual(kth_smallest_product([-(10**12), 10**12], [10**12], 2), 10**24)

    def test_zero_rows_and_ties(self):
        actual = [kth_smallest_product([0, 0], [-5, 0, 5], k) for k in range(1, 7)]
        self.assertEqual(actual, [0] * 6)
        # The first input is the longer one, and it holds both signs and zeros.
        first, second = [-2, -2, -1, 0, 0, 1, 2], [-3, 0, 3]
        actual = [kth_smallest_product(first, second, k) for k in range(1, 22)]
        self.assertEqual(actual, reference(first, second, 21))

    def test_bad_k_raises(self):
        for bad in (0, -1, 5, 2.0, True, None):
            with self.subTest(k=bad):
                with self.assertRaises(ValueError):
                    kth_smallest_product([1, 2], [3, 4], bad)

    def test_empty_input_raises(self):
        with self.assertRaises(ValueError):
            kth_smallest_product([], [1], 1)


class RandomizedTests(unittest.TestCase):
    def test_non_negative_against_reference(self):
        rng = random.Random(41)
        for _ in range(1500):
            top = rng.choice((2, 10, 1000))
            first = sorted(rng.randint(0, top) for _ in range(rng.randint(0, 7)))
            second = sorted(rng.randint(0, top) for _ in range(rng.randint(0, 7)))
            k = rng.randint(0, len(first) * len(second) + 2)
            expected = reference(first, second, k)
            for function in LIST_FUNCTIONS:
                self.assertEqual(function(first, second, k), expected, (first, second, k))

    def test_signed_against_reference(self):
        rng = random.Random(2026)
        for _ in range(1500):
            top = rng.choice((2, 10, 1000))
            first = sorted(rng.randint(-top, top) for _ in range(rng.randint(1, 7)))
            second = sorted(rng.randint(-top, top) for _ in range(rng.randint(1, 7)))
            k = rng.randint(1, len(first) * len(second))
            expected = reference(first, second, k)
            case = (first, second, k)
            for function in SIGNED_FUNCTIONS:
                self.assertEqual(function(first, second, k), expected, case)
            self.assertEqual(kth_smallest_product(first, second, k), expected[-1], case)


if __name__ == "__main__":
    unittest.main()
