"""Tests for a068: Two Sum and the two-movie flight variant."""
import random
import unittest
from itertools import combinations

from solution import (
    PairStore,
    count_pairs,
    distinct_value_pairs,
    longest_pair_within,
    recommend_movies,
    two_sum,
    two_sum_sorted,
    two_sum_text,
)


def all_pairs(nums, target):
    """Every (i, j), i < j, that sums to target, ordered by j and then by i."""
    return [(i, j) for j in range(len(nums)) for i in range(j) if nums[i] + nums[j] == target]


def best_within(runtimes, limit):
    """Slow model of longest_pair_within, straight from its stated tie rules."""
    best_key, best_pair = None, None
    for i, j in combinations(range(len(runtimes)), 2):
        total = runtimes[i] + runtimes[j]
        if total > limit:
            continue
        key = (total, max(runtimes[i], runtimes[j]))
        if best_key is None or key > best_key:
            best_key = key
    if best_key is None:
        return None
    total, long = best_key
    short = total - long
    where_short = [k for k, r in enumerate(runtimes) if r == short]
    where_long = [k for k, r in enumerate(runtimes) if r == long]
    best_pair = where_short[:2] if short == long else [where_short[0], where_long[0]]
    return tuple(sorted(best_pair))


class TwoSumTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(two_sum([2, 7, 11, 15], 9), (0, 1))

    def test_equal_values(self):
        self.assertEqual(two_sum([3, 3], 6), (0, 1))

    def test_element_is_not_paired_with_itself(self):
        self.assertEqual(two_sum([3, 2, 4], 6), (1, 2))
        with self.assertRaises(ValueError):
            two_sum([3, 1], 6)

    def test_negative_zero_and_zero_target(self):
        self.assertEqual(two_sum([-5, 8, 0, 5, 1], 0), (0, 3))
        self.assertEqual(two_sum([0, 4, 0], 0), (0, 2))

    def test_repeats_outside_the_answer(self):
        self.assertEqual(two_sum([5, 5, 1, 2], 3), (2, 3))

    def test_extreme_values(self):
        big = 10 ** 9
        self.assertEqual(two_sum([big, 7, -big], 0), (0, 2))
        self.assertEqual(two_sum([-big, 5, 0], -big), (0, 2))

    def test_tie_rule(self):
        self.assertEqual(two_sum([1, 4, 6, 9], 10), (1, 2))
        self.assertEqual(two_sum([4, 4, 6], 10), (0, 2))

    def test_no_pair(self):
        for nums in ([], [9], [1, 2, 3]):
            with self.assertRaises(ValueError):
                two_sum(nums, 9)

    def test_input_is_not_changed(self):
        nums = [15, 2, 11, 7]
        self.assertEqual(two_sum(nums, 9), (1, 3))
        self.assertEqual(nums, [15, 2, 11, 7])

    def test_full_size(self):
        n = 100_000
        nums = list(range(n - 1)) + [10 ** 9 - (n - 2)]
        self.assertEqual(two_sum(nums, 10 ** 9), (n - 2, n - 1))

    def test_random_against_brute_force(self):
        rng = random.Random(68)
        for _ in range(3000):
            nums = [rng.randint(-8, 8) for _ in range(rng.randint(0, 9))]
            target = rng.randint(-16, 16)
            pairs = all_pairs(nums, target)
            if pairs:
                self.assertEqual(two_sum(nums, target), pairs[0], (nums, target))
            else:
                with self.assertRaises(ValueError):
                    two_sum(nums, target)


class TwoSumTextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(two_sum_text("4\n2 7 11 15\n9\n"), "0 1")

    def test_shortest_and_negative(self):
        self.assertEqual(two_sum_text("2\n-3 1\n-2"), "0 1")

    def test_malformed(self):
        bad = [
            "", "0\n\n0", "-1\n5\n5", "1\n5\n5", "3\n1 2\n3", "2\n1 2 3\n3", "2\n1 2",
            "2\n1 x\n3", "2\n1.0 2\n3", "2\n1_0 2\n12", "2\n\u0661 2\n3",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                two_sum_text(text)

    def test_no_pair(self):
        with self.assertRaises(ValueError):
            two_sum_text("2\n1 2\n4")

    def test_signs_and_values_past_the_limits(self):
        self.assertEqual(two_sum_text("3\n+4 -0 -4\n0"), "0 2")
        self.assertEqual(two_sum_text(f"2\n{10 ** 30} 1\n{10 ** 30 + 1}"), "0 1")


class RecommendMoviesTests(unittest.TestCase):
    def test_twelve_hours_is_the_default(self):
        self.assertEqual(recommend_movies([("A", 300), ("B", 360), ("C", 420)]), ("A", "C"))

    def test_no_fit(self):
        self.assertIsNone(recommend_movies([("A", 360), ("B", 200)]))
        self.assertIsNone(recommend_movies([("A", 300), ("B", 419)]))
        self.assertIsNone(recommend_movies([]))

    def test_two_half_length_movies_and_shared_title(self):
        self.assertEqual(recommend_movies([("A", 360), ("A", 360)]), ("A", "A"))

    def test_other_flight_length_and_tie_rule(self):
        movies = [("A", 90), ("B", 100), ("C", 110), ("D", 120), ("E", 100)]
        self.assertEqual(recommend_movies(movies, 210), ("B", "C"))

    def test_bad_minutes(self):
        for bad in (0, -300, 300.0, True, "300"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    recommend_movies([("A", 300), ("B", 420), ("C", bad)])
                with self.assertRaises(ValueError):
                    recommend_movies([("A", 300), ("B", 420)], bad)


class LongestPairWithinTests(unittest.TestCase):
    def test_exact_fit_is_allowed(self):
        self.assertEqual(longest_pair_within([300, 360, 420], 720), (0, 2))

    def test_just_under(self):
        self.assertEqual(longest_pair_within([300, 360, 421], 720), (0, 1))

    def test_total_tie_prefers_longest_single(self):
        self.assertEqual(longest_pair_within([100, 100, 50, 150], 200), (2, 3))

    def test_repeats_use_earliest_positions(self):
        self.assertEqual(longest_pair_within([70, 30, 70, 30], 100), (0, 1))
        self.assertEqual(longest_pair_within([50, 50, 50], 100), (0, 1))

    def test_none(self):
        self.assertIsNone(longest_pair_within([], 10))
        self.assertIsNone(longest_pair_within([5], 10))
        self.assertIsNone(longest_pair_within([6, 5], 10))

    def test_bad_minutes(self):
        for bad in (0, -5, 2.5, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    longest_pair_within([5, 5, bad], 10)
                with self.assertRaises(ValueError):
                    longest_pair_within([5, 5], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(720)
        for _ in range(3000):
            runtimes = [rng.randint(1, 12) for _ in range(rng.randint(0, 9))]
            limit = rng.randint(1, 26)
            self.assertEqual(
                longest_pair_within(runtimes, limit), best_within(runtimes, limit), (runtimes, limit)
            )

    def test_only_the_two_shortest_fit(self):
        self.assertEqual(longest_pair_within([9, 1, 8, 1], 2), (1, 3))
        self.assertIsNone(longest_pair_within([9, 1, 8, 1], 1))


class OtherVariantTests(unittest.TestCase):
    def test_sorted_examples(self):
        self.assertEqual(two_sum_sorted([2, 7, 11, 15], 9), (0, 1))
        self.assertEqual(two_sum_sorted([3, 3], 6), (0, 1))
        self.assertEqual(two_sum_sorted([-5, 0, 1, 5, 8], 0), (0, 3))

    def test_sorted_rejects(self):
        for nums, target in (([2, 1], 3), ([1, 5, 3], 6), ([], 0), ([3], 6), ([1, 3], 6)):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                two_sum_sorted(nums, target)

    def test_count_examples(self):
        self.assertEqual(count_pairs([1, 1, 1], 2), 3)
        self.assertEqual(count_pairs([1, 5, 1, 5], 6), 4)
        self.assertEqual(count_pairs([3], 6), 0)
        self.assertEqual(count_pairs([], 0), 0)

    def test_distinct_examples(self):
        self.assertEqual(distinct_value_pairs([5, 1, 1, 5, 3, 3, 3], 6), [(1, 5), (3, 3)])
        self.assertEqual(distinct_value_pairs([3, 4], 6), [])

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(3000):
            nums = [rng.randint(-6, 6) for _ in range(rng.randint(0, 9))]
            target = rng.randint(-12, 12)
            pairs = all_pairs(nums, target)
            self.assertEqual(count_pairs(nums, target), len(pairs))
            values = sorted({tuple(sorted((nums[i], nums[j]))) for i, j in pairs})
            self.assertEqual(distinct_value_pairs(nums, target), values)
            ordered = sorted(nums)
            if pairs:
                self.assertIn(two_sum_sorted(ordered, target), all_pairs(ordered, target))
            else:
                with self.assertRaises(ValueError):
                    two_sum_sorted(ordered, target)

    def test_all_values_equal(self):
        n = 50_000
        self.assertEqual(count_pairs([0] * n, 0), n * (n - 1) // 2)
        self.assertEqual(distinct_value_pairs([0] * n, 0), [(0, 0)])
        self.assertEqual(count_pairs([-7] * n, 0), 0)


class PairStoreTests(unittest.TestCase):
    def test_small(self):
        store = PairStore()
        self.assertFalse(store.has_pair(0))
        store.add(3)
        self.assertFalse(store.has_pair(6))
        self.assertFalse(store.has_pair(3))
        store.add(3)
        self.assertTrue(store.has_pair(6))
        store.add(-1)
        self.assertTrue(store.has_pair(2))

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(200):
            store, values = PairStore(), []
            for _ in range(8):
                value = rng.randint(-6, 6)
                store.add(value)
                values.append(value)
                for target in range(-13, 14):
                    self.assertEqual(store.has_pair(target), bool(all_pairs(values, target)))


if __name__ == "__main__":
    unittest.main()
