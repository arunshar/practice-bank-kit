"""Tests for l088. Run with: practicebank test l088 --target solution"""

import random
import unittest
from itertools import combinations, product

from solution import (
    count_distinct_subsets_with_sum,
    count_sign_assignments,
    count_subsets_any_integers,
    count_subsets_with_sum,
    count_subsets_with_sum_modulo,
)

# (arr, target, count by position). These match the table in question.md.
CASES = [
    ([1, 1, 2, 3], 4, 3),
    ([5, 1, 8, 3, 2], 10, 2),
    ([2, 2, 2], 4, 3),
    ([0, 0, 1], 1, 4),
    ([3], 0, 1),
    ([], 0, 1),
    ([1, 2], 7, 0),
]


def brute_subsets(arr, target):
    """Return the value tuples of every set of positions with sum target."""
    return [
        tuple(arr[i] for i in positions)
        for size in range(len(arr) + 1)
        for positions in combinations(range(len(arr)), size)
        if sum(arr[i] for i in positions) == target
    ]


def brute_signs(arr, target):
    """Try both signs on every element."""
    return sum(
        1
        for signs in product((1, -1), repeat=len(arr))
        if sum(s * v for s, v in zip(signs, arr)) == target
    )


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for arr, target, expected in CASES:
            with self.subTest(arr=arr, target=target):
                original = list(arr)
                self.assertEqual(count_subsets_with_sum(arr, target), expected)
                self.assertEqual(count_subsets_any_integers(arr, target), expected)
                self.assertEqual(arr, original)

    def test_boundaries(self):
        self.assertEqual(count_subsets_with_sum([5], 5), 1)
        self.assertEqual(count_subsets_with_sum([5], 10), 0)  # No item is used twice.
        self.assertEqual(count_subsets_with_sum([3, 4], 7), 1)  # The target is the total.
        self.assertEqual(count_subsets_with_sum([3, 4], 8), 0)
        self.assertEqual(count_subsets_with_sum([3, 4], -1), 0)
        self.assertEqual(count_subsets_with_sum([], 1), 0)
        self.assertEqual(count_subsets_with_sum([4, 0], 4), 2)  # A zero after the sum.
        self.assertEqual(count_subsets_with_sum((2, 2), 2), 2)  # A tuple works too.

    def test_random_against_brute_force(self):
        rng = random.Random(88)
        for _ in range(500):
            arr = [rng.randint(0, 7) for _ in range(rng.randint(0, 8))]
            target = rng.randint(-2, sum(arr) + 2)
            modulus = rng.randint(1, 7)
            found = brute_subsets(arr, target)
            with self.subTest(arr=arr, target=target, modulus=modulus):
                self.assertEqual(count_subsets_with_sum(arr, target), len(found))
                self.assertEqual(count_subsets_with_sum_modulo(arr, target, modulus),
                                 len(found) % modulus)
                self.assertEqual(count_distinct_subsets_with_sum(arr, target),
                                 len({tuple(sorted(s)) for s in found}))
                self.assertEqual(count_sign_assignments(arr, target),
                                 brute_signs(arr, target))

    def test_large_answers_are_exact(self):
        self.assertEqual(count_subsets_with_sum([0] * 200, 0), 2**200)
        self.assertEqual(count_subsets_with_sum([1] * 100, 50),
                         100891344545564193334812497256)

    def test_target_far_above_the_total(self):
        self.assertEqual(count_subsets_with_sum([1, 2], 10**15), 0)
        self.assertEqual(count_subsets_with_sum_modulo([1, 2], 10**15, 7), 0)
        self.assertEqual(count_distinct_subsets_with_sum([1, 2], 10**15), 0)
        self.assertEqual(count_sign_assignments([1, 2], 10**15 + 1), 0)


class AdversarialTests(unittest.TestCase):
    def test_values_larger_than_the_target_are_skipped(self):
        self.assertEqual(count_subsets_with_sum([10**9, 2, 10**9], 2), 1)
        self.assertEqual(count_distinct_subsets_with_sum([10**9, 2, 10**9], 2), 1)
        self.assertEqual(count_subsets_with_sum_modulo([10**9, 2], 2, 10), 1)

    def test_zeros_with_target_equal_to_the_total(self):
        arr = [0, 3, 0, 3]
        self.assertEqual(count_subsets_with_sum(arr, 6), 4)
        self.assertEqual(count_distinct_subsets_with_sum(arr, 6), 3)
        self.assertEqual(count_sign_assignments(arr, -6), 4)
        self.assertEqual(arr, [0, 3, 0, 3])


class VariantTests(unittest.TestCase):
    def test_modulo(self):
        self.assertEqual(count_subsets_with_sum_modulo([0] * 10, 0, 1000), 24)
        self.assertEqual(count_subsets_with_sum_modulo([], 0, 1), 0)
        self.assertEqual(count_subsets_with_sum_modulo([1, 1], 1, 2), 0)

    def test_distinct(self):
        self.assertEqual(count_distinct_subsets_with_sum([1, 1, 2, 3], 4), 2)
        self.assertEqual(count_distinct_subsets_with_sum([0, 0], 0), 3)
        self.assertEqual(count_distinct_subsets_with_sum([2, 2, 2], 4), 1)
        self.assertEqual(count_distinct_subsets_with_sum([2, 2], 6), 0)

    def test_signs(self):
        self.assertEqual(count_sign_assignments([1, 1, 1, 1, 1], 3), 5)
        self.assertEqual(count_sign_assignments([1, 1, 1, 1, 1], -3), 5)
        self.assertEqual(count_sign_assignments([0], 0), 2)
        self.assertEqual(count_sign_assignments([1, 2], 2), 0)  # Wrong parity.
        self.assertEqual(count_sign_assignments([1], -3), 0)

    def test_any_integers(self):
        self.assertEqual(count_subsets_any_integers([-1, 1, 2], 1), 2)
        self.assertEqual(count_subsets_any_integers([-7], -7), 1)
        self.assertEqual(count_subsets_any_integers([], -1), 0)
        self.assertEqual(count_subsets_any_integers([-10**18, 10**18 + 1], 1), 1)
        self.assertEqual(count_subsets_any_integers([0] * 30, 0), 2**30)

    def test_any_integers_random(self):
        rng = random.Random(89)
        for _ in range(400):
            arr = [rng.randint(-6, 6) for _ in range(rng.randint(0, 9))]
            target = rng.randint(-15, 15)
            with self.subTest(arr=arr, target=target):
                self.assertEqual(count_subsets_any_integers(arr, target),
                                 len(brute_subsets(arr, target)))


class ValidationTests(unittest.TestCase):
    ALL = [
        count_subsets_with_sum,
        lambda arr, target: count_subsets_with_sum_modulo(arr, target, 7),
        count_distinct_subsets_with_sum,
        count_sign_assignments,
        count_subsets_any_integers,
    ]

    def test_negative_element(self):
        for function in self.ALL[:-1]:
            with self.assertRaises(ValueError):
                function([3, -1], 2)

    def test_non_integers(self):
        bad = [([1.0, 2], 2), (["1"], 1), ([True], 1), ([1], 1.0), ([1], True), ([1], None)]
        for function in self.ALL:
            for arr, target in bad:
                with self.subTest(arr=arr, target=target):
                    with self.assertRaises(ValueError):
                        function(arr, target)

    def test_bad_modulus(self):
        for modulus in (0, -5, 1.5, True, None):
            with self.subTest(modulus=modulus):
                with self.assertRaises(ValueError):
                    count_subsets_with_sum_modulo([1], 1, modulus)


if __name__ == "__main__":
    unittest.main()
