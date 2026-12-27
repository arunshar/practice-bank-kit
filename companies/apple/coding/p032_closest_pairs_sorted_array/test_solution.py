import random
import unittest
from itertools import combinations

from solution import (
    disjoint_pairs_closest_first,
    disjoint_pairs_min_total,
    k_closest_adjacent_pairs,
    k_closest_pairs,
    kth_smallest_distance,
    solve_text,
)

SAMPLE = [1, 2, 4, 7, 11, 16]
LIST_FUNCTIONS = (
    k_closest_pairs,
    k_closest_adjacent_pairs,
    disjoint_pairs_min_total,
    disjoint_pairs_closest_first,
)


def ordered_index_pairs(nums):
    pairs = combinations(range(len(nums)), 2)
    return sorted(pairs, key=lambda p: (nums[p[1]] - nums[p[0]], p[0], p[1]))


def brute_all(nums, k):
    return [(nums[i], nums[j]) for i, j in ordered_index_pairs(nums)[:k]]


def brute_adjacent(nums, k):
    pairs = [(i, j) for i, j in ordered_index_pairs(nums) if j == i + 1]
    return [(nums[i], nums[j]) for i, j in pairs[:k]]


def brute_closest_first(nums, k):
    used, result = set(), []
    for i, j in ordered_index_pairs(nums):
        if len(result) < k and i not in used and j not in used:
            used.update((i, j))
            result.append((nums[i], nums[j]))
    return result


def brute_min_total(nums, k):
    """Try every set of k pairs with no shared position, adjacent or not."""
    if k == 0:
        return 0
    if len(nums) < 2 * k:
        return None
    options = []
    skipped = brute_min_total(nums[1:], k)
    if skipped is not None:
        options.append(skipped)
    for j in range(1, len(nums)):
        rest = brute_min_total(nums[1:j] + nums[j + 1:], k - 1)
        if rest is not None:
            options.append(nums[j] - nums[0] + rest)
    return min(options)


def random_sorted(rng, max_n, spread):
    size = rng.randint(0, max_n)
    return sorted(rng.randint(-spread, spread) for _ in range(size))


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(k_closest_pairs(SAMPLE, 2), [(1, 2), (2, 4)])

    def test_non_adjacent_pair_and_tie(self):
        self.assertEqual(
            k_closest_pairs(SAMPLE, 5),
            [(1, 2), (2, 4), (1, 4), (4, 7), (7, 11)],
        )

    def test_duplicates(self):
        self.assertEqual(k_closest_pairs([5, 5, 5], 2), [(5, 5), (5, 5)])
        self.assertEqual(
            k_closest_pairs([1, 1, 2], 3), [(1, 1), (1, 2), (1, 2)]
        )

    def test_equal_gaps_go_left_to_right(self):
        self.assertEqual(
            k_closest_pairs([1, 3, 5, 7], 4), [(1, 3), (3, 5), (5, 7), (1, 5)]
        )

    def test_k_equal_to_and_above_pair_count(self):
        everything = [(1, 2), (2, 4), (1, 4)]
        self.assertEqual(k_closest_pairs([1, 2, 4], 3), everything)
        self.assertEqual(k_closest_pairs([1, 2, 4], 4), everything)
        self.assertEqual(k_closest_pairs([1, 2, 4], 10**9), everything)

    def test_negative_float_and_huge_numbers(self):
        self.assertEqual(
            k_closest_pairs([-10, -4, -3, 0], 2), [(-4, -3), (-3, 0)]
        )
        self.assertEqual(
            k_closest_pairs([0.5, 0.75, 2.0], 2), [(0.5, 0.75), (0.75, 2.0)]
        )
        big = 10**400
        self.assertEqual(k_closest_pairs([0, big, big + 1], 1), [(big, big + 1)])

    def test_tuple_input_and_no_mutation(self):
        self.assertEqual(k_closest_pairs(tuple(SAMPLE), 1), [(1, 2)])
        for function in LIST_FUNCTIONS:
            nums = list(SAMPLE)
            function(nums, 3)
            self.assertEqual(nums, SAMPLE)

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(1500):
            nums = random_sorted(rng, 9, rng.choice([2, 10, 100]))
            k = rng.randint(0, len(nums) * (len(nums) - 1) // 2 + 2)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(k_closest_pairs(nums, k), brute_all(nums, k))

    def test_large_input(self):
        n = 100_000
        nums = [i * i for i in range(n)]  # neighbor gaps are 1, 3, 5, ...
        self.assertEqual(
            k_closest_pairs(nums, 4), [(0, 1), (1, 4), (0, 4), (4, 9)]
        )


class SharedRules(unittest.TestCase):
    def test_small_inputs(self):
        for function in LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(SAMPLE, 0), [])
                self.assertEqual(function([], 3), [])
                self.assertEqual(function([7], 3), [])
                self.assertEqual(function([7, 9], 3), [(7, 9)])

    def test_bad_input(self):
        nan, inf = float("nan"), float("inf")
        for function in LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                for bad_k in (-1, 1.0, "1", None, True):
                    with self.assertRaises(ValueError):
                        function([1, 2, 3], bad_k)
                for bad in ([2, 1], [1, 2, 1], [1, nan], [1, inf], [-inf, 1]):
                    with self.assertRaises(ValueError):
                        function(bad, 1)
                with self.assertRaises(ValueError):
                    function([2, 1], 0)


class AdjacentOnly(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            k_closest_adjacent_pairs(SAMPLE, 3), [(1, 2), (2, 4), (4, 7)]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(800):
            nums = random_sorted(rng, 9, rng.choice([3, 30]))
            k = rng.randint(0, len(nums) + 1)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(
                    k_closest_adjacent_pairs(nums, k), brute_adjacent(nums, k)
                )


class NoSharedPosition(unittest.TestCase):
    def test_the_two_goals_differ(self):
        nums = [0, 3, 5, 8]
        self.assertEqual(disjoint_pairs_min_total(nums, 2), [(0, 3), (5, 8)])
        self.assertEqual(disjoint_pairs_closest_first(nums, 2), [(3, 5), (0, 8)])
        self.assertEqual(disjoint_pairs_min_total(nums, 1), [(3, 5)])

    def test_k_above_half_is_capped(self):
        self.assertEqual(
            disjoint_pairs_min_total([1, 2, 10, 20, 21], 9), [(1, 2), (20, 21)]
        )
        self.assertEqual(
            disjoint_pairs_closest_first([1, 2, 10, 20, 21], 9),
            [(1, 2), (20, 21)],
        )

    def test_huge_numbers(self):
        big = 10**400
        self.assertEqual(
            disjoint_pairs_min_total([0, big, big + 1, 3 * big], 2),
            [(0, big), (big + 1, 3 * big)],
        )

    def test_float_distance_that_overflows(self):
        # Both numbers are finite, but their difference is infinite.
        big = 1.7e308
        for function in LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([-big, big], 1), [(-big, big)])
        self.assertEqual(
            disjoint_pairs_min_total([-big, big, big, big], 2),
            [(-big, big), (big, big)],
        )

    def test_all_equal_values(self):
        nums = [0] * 7
        self.assertEqual(disjoint_pairs_min_total(nums, 3), [(0, 0)] * 3)
        self.assertEqual(disjoint_pairs_closest_first(nums, 9), [(0, 0)] * 3)
        self.assertEqual(k_closest_pairs(nums, 99), [(0, 0)] * 21)
        self.assertEqual(kth_smallest_distance(nums, 21), 0)

    def test_closest_first_with_a_long_chain_of_joins(self):
        # Each gap outside [-v, v] is wider than 2 * v, so after every step the
        # two outer neighbors become the next closest pair.
        half = [4**i for i in range(200)]
        nums = [-v for v in reversed(half)] + half
        expected = [(-v, v) for v in half]
        self.assertEqual(disjoint_pairs_closest_first(nums, 200), expected)

    def test_min_total_random(self):
        rng = random.Random(34)
        for _ in range(500):
            nums = random_sorted(rng, 7, rng.choice([3, 30]))
            k = rng.randint(0, len(nums) // 2 + 1)
            with self.subTest(nums=nums, k=k):
                pairs = disjoint_pairs_min_total(nums, k)
                size = min(k, len(nums) // 2)
                self.assertEqual(len(pairs), size)
                self.assertEqual(
                    sum(b - a for a, b in pairs), brute_min_total(nums, size)
                )
                # The pairs run from left to right and use each position once.
                flat = [value for pair in pairs for value in pair]
                self.assertEqual(flat, sorted(flat))
                for value in set(flat):
                    self.assertLessEqual(flat.count(value), nums.count(value))

    def test_closest_first_random(self):
        rng = random.Random(35)
        for _ in range(1000):
            nums = random_sorted(rng, 10, rng.choice([3, 30]))
            k = rng.randint(0, len(nums) // 2 + 1)
            with self.subTest(nums=nums, k=k):
                self.assertEqual(
                    disjoint_pairs_closest_first(nums, k),
                    brute_closest_first(nums, k),
                )


class KthDistance(unittest.TestCase):
    def test_example(self):
        self.assertEqual(kth_smallest_distance(SAMPLE, 5), 4)

    def test_every_k_on_random_input(self):
        rng = random.Random(36)
        for _ in range(200):
            nums = random_sorted(rng, 8, rng.choice([2, 50]))
            distances = sorted(b - a for a, b in combinations(nums, 2))
            for k, expected in enumerate(distances, start=1):
                with self.subTest(nums=nums, k=k):
                    self.assertEqual(kth_smallest_distance(nums, k), expected)

    def test_huge_k(self):
        n = 20_000  # about 200 million pairs
        nums = list(range(n))
        # Distance d occurs n - d times, so the first n - 1 pairs have distance 1.
        self.assertEqual(kth_smallest_distance(nums, n - 1), 1)
        self.assertEqual(kth_smallest_distance(nums, n), 2)
        self.assertEqual(kth_smallest_distance(nums, n * (n - 1) // 2), n - 1)

    def test_bad_input(self):
        for nums, k in (
            ([1, 2, 3], 0), ([1, 2, 3], -1), ([1, 2, 3], 4), ([1, 2, 3], True),
            ([], 1), ([1], 1), ([2, 1], 1), ([1.0, 2.0], 1), ([False, True], 1),
        ):
            with self.subTest(nums=nums, k=k), self.assertRaises(ValueError):
                kth_smallest_distance(nums, k)


class TextFormat(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("6 2\n1 2 4 7 11 16\n"), "1 2\n2 4")

    def test_empty_results_and_signs(self):
        self.assertEqual(solve_text("0 0\n\n"), "")
        self.assertEqual(solve_text("3 0\n1 2 3"), "")
        self.assertEqual(solve_text("2 1\n-5 +3"), "-5 3")

    def test_bad_text(self):
        for text in (
            "", "3", "3 1\n1 2", "1 1\n1 2", "2 1\n1 x", "2 1\n1 2.5",
            "2 1\n1 1_0", "2 1\n1 \u0663", "2 -1\n1 2", "2 1\n2 1", "-1 0",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)


if __name__ == "__main__":
    unittest.main()
