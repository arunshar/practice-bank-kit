"""Tests for s078. The oracles below try every choice of positions."""

import random
import unittest
from itertools import combinations, product

from solution import count_zero_triples, k_sum, three_sum, three_sum_closest


def brute_sets(nums, k, target):
    return sorted({tuple(sorted(c)) for c in combinations(nums, k) if sum(c) == target})


def brute_closest(nums, target):
    return min((sum(c) for c in combinations(nums, 3)), key=lambda s: (abs(s - target), s))


def brute_count(nums):
    return sum(1 for c in combinations(nums, 3) if sum(c) == 0)


class ThreeSumTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([-5, 2, 3, 0, -2, 2, 5, -3],
             [(-5, 0, 5), (-5, 2, 3), (-3, -2, 5), (-3, 0, 3), (-2, 0, 2)]),
            ([2, -4, 2, 2], [(-4, 2, 2)]),
            ([0, 0, 0, 0], [(0, 0, 0)]),
            ([0, 0, 4], []),
            ([1, 2, 3], []),
            ([], []),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(three_sum(nums), expected)

    def test_short_and_one_signed_lists(self):
        for nums in ([0], [0, 0], [1, -1], [-3, -2, -1], [5, 6, 7, 8]):
            with self.subTest(nums=nums):
                self.assertEqual(three_sum(nums), [])

    def test_exactly_three_values(self):
        self.assertEqual(three_sum([0, 0, 0]), [(0, 0, 0)])
        self.assertEqual(three_sum([1, -1, 0]), [(-1, 0, 1)])

    def test_repeated_smallest_value(self):
        self.assertEqual(three_sum([-1, -1, -1, 2, 2]), [(-1, -1, 2)])

    def test_input_is_unchanged(self):
        nums = [3, -1, -2, 0]
        three_sum(nums)
        three_sum_closest(nums, 1)
        count_zero_triples(nums)
        k_sum(nums, 3, 0)
        self.assertEqual(nums, [3, -1, -2, 0])

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(1500):
            span = rng.choice([1, 3, 8, 20])
            nums = [rng.randint(-span, span) for _ in range(rng.randint(0, 12))]
            with self.subTest(nums=nums):
                self.assertEqual(three_sum(nums), brute_sets(nums, 3, 0))

    def test_quadratic_output_size(self):
        # For -m..m, each pair 1 <= a < b with a + b <= m gives (-(a+b), a, b).
        # Its mirror image is a second triple, and (-a, 0, a) gives m more.
        m = 100
        pairs = sum(1 for a in range(1, m + 1) for b in range(a + 1, m + 1) if a + b <= m)
        self.assertEqual(len(three_sum(list(range(-m, m + 1)))), 2 * pairs + m)

    def test_larger_input(self):
        rng = random.Random(3)
        nums = [rng.randint(-100000, 100000) for _ in range(1500)]
        result = three_sum(nums)
        self.assertEqual(len(result), len(set(result)))
        self.assertTrue(all(sum(t) == 0 for t in result))
        self.assertEqual(result, k_sum(nums, 3, 0))


class ClosestTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(three_sum_closest([4, -1, 1, 9], 7), 9)

    def test_exact_match(self):
        self.assertEqual(three_sum_closest([5, 1, 2, 3], 6), 6)

    def test_tie_returns_smaller_sum(self):
        # The possible sums are 0 and 2, then 0 and -2.
        self.assertEqual(three_sum_closest([0, 0, 0, 2], 1), 0)
        self.assertEqual(three_sum_closest([0, 0, 0, -2], -1), -2)

    def test_too_few_values(self):
        for nums in ([], [1], [1, 2]):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                three_sum_closest(nums, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(79)
        for _ in range(1500):
            nums = [rng.randint(-15, 15) for _ in range(rng.randint(3, 9))]
            target = rng.randint(-50, 50)
            with self.subTest(nums=nums, target=target):
                self.assertEqual(three_sum_closest(nums, target), brute_closest(nums, target))


class CountTests(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [([2, -4, 2, 2], 3), ([0, 0, 0, 0], 4), ([], 0), ([0, 0], 0),
                 ([-1, -1, 2, 2], 2), ([1, 2, 3], 0)]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(count_zero_triples(nums), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(80)
        for _ in range(1500):
            span = rng.choice([1, 3, 8])
            nums = [rng.randint(-span, span) for _ in range(rng.randint(0, 12))]
            with self.subTest(nums=nums):
                self.assertEqual(count_zero_triples(nums), brute_count(nums))


class KSumTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(k_sum([1, 0, -1, 0, -2, 2], 4, 0),
                         [(-2, -1, 1, 2), (-2, 0, 0, 2), (-1, 0, 0, 1)])

    def test_group_size_edges(self):
        self.assertEqual(k_sum([3, 3, 1], 1, 3), [(3,)])
        self.assertEqual(k_sum([3, 1], 1, 2), [])
        self.assertEqual(k_sum([1, 2], 3, 3), [])
        self.assertEqual(k_sum([], 1, 0), [])
        self.assertEqual(k_sum([1, 2, 3], 3, 6), [(1, 2, 3)])
        for k in (0, -1):
            with self.subTest(k=k), self.assertRaises(ValueError):
                k_sum([1], k, 0)

    def test_large_group_size(self):
        self.assertEqual(k_sum([1] * 1500, 1500, 1500), [(1,) * 1500])

    def test_random_against_brute_force(self):
        rng = random.Random(81)
        for _ in range(1500):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 9))]
            k, target = rng.randint(1, 5), rng.randint(-10, 10)
            with self.subTest(nums=nums, k=k, target=target):
                self.assertEqual(k_sum(nums, k, target), brute_sets(nums, k, target))


class AdversarialTests(unittest.TestCase):
    def test_every_short_list_with_small_values(self):
        for size in range(6):
            for nums in product(range(-2, 3), repeat=size):
                self.assertEqual(three_sum(nums), brute_sets(nums, 3, 0), nums)
                self.assertEqual(count_zero_triples(nums), brute_count(nums), nums)

    def test_all_zeros_have_a_cubic_count(self):
        n = 2000
        self.assertEqual(three_sum([0] * n), [(0, 0, 0)])
        self.assertEqual(count_zero_triples([0] * n), n * (n - 1) * (n - 2) // 6)

    def test_k_sum_order_with_many_repeats(self):
        nums = [2, -2, 1, -1, 0] * 3
        for k in (2, 3, 4, 5):
            with self.subTest(k=k):
                self.assertEqual(k_sum(nums, k, 0), brute_sets(nums, k, 0))

    def test_k_sum_with_negative_target(self):
        self.assertEqual(k_sum([-4, -1, -1, -4], 3, -9), [(-4, -4, -1)])

    def test_closest_with_values_far_from_target(self):
        self.assertEqual(three_sum_closest([-9, -8, -7, -6], 10**6), -21)
        self.assertEqual(three_sum_closest([-9, -8, -7, -6], -(10**6)), -24)


if __name__ == "__main__":
    unittest.main()
