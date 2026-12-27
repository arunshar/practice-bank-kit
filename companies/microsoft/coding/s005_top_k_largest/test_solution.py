"""Tests for s005. Run: practicebank test s005 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    Store,
    keep_k_largest,
    keep_k_largest_tighter,
    keep_k_largest_with_ties,
    rank_stores,
    top_k_distinct,
    top_k_largest,
    top_k_largest_tighter,
)

KEEP_FUNCTIONS = (keep_k_largest, keep_k_largest_tighter)
TOP_FUNCTIONS = (top_k_largest, top_k_largest_tighter)
LIST_FUNCTIONS = KEEP_FUNCTIONS + TOP_FUNCTIONS + (
    keep_k_largest_with_ties,
    top_k_distinct,
)
BAD_K = (-1, -5, True, False, 1.0, "1", None)
NAN = float("nan")
INF = float("inf")


def brute_top_k(nums, k):
    """Remove the maximum up to k times."""
    rest = list(nums)
    result = []
    while rest and len(result) < k:
        best = max(rest)
        rest.remove(best)
        result.append(best)
    return result


def brute_keep(nums, k):
    """Keep position i when fewer than k positions beat it."""
    kept = []
    for i, value in enumerate(nums):
        better = sum(
            other > value or (other == value and j < i)
            for j, other in enumerate(nums)
        )
        if better < k:
            kept.append(value)
    return kept


def brute_keep_with_ties(nums, k):
    """Keep a value when fewer than k values are strictly larger."""
    return [v for v in nums if sum(other > v for other in nums) < k]


def store_beats(a, b, rule):
    """Tell whether store a is strictly better than store b."""
    if a.score != b.score:
        return a.score > b.score
    if a.distance != b.distance:
        return a.distance < b.distance
    return rule == "tiebreak" and a.is_open and not b.is_open


def brute_rank(stores, k, rule):
    """Pick the first unbeaten store again and again."""
    rest = [s for s in stores if s.is_open or rule != "filter"]
    result = []
    while rest and len(result) < k:
        for i, store in enumerate(rest):
            if not any(store_beats(other, store, rule) for other in rest):
                result.append(rest.pop(i))
                break
    return result


class CountedInt(int):
    """An integer that counts how often it is compared."""

    comparisons = 0

    def _counted(name):
        plain = getattr(int, name)

        def compare(self, other):
            CountedInt.comparisons += 1
            return plain(self, other)

        return compare

    __lt__, __le__ = _counted("__lt__"), _counted("__le__")
    __gt__, __ge__ = _counted("__gt__"), _counted("__ge__")


class SharedListTests(unittest.TestCase):
    def test_bad_k(self):
        for function in LIST_FUNCTIONS:
            for bad in BAD_K:
                for nums in ([], [1, 2]):
                    with self.subTest(function=function.__name__, k=bad):
                        with self.assertRaises(ValueError):
                            function(nums, bad)

    def test_k_zero_and_empty_list(self):
        for function in LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([7, 7], 0), [])
                self.assertEqual(function([], 0), [])
                self.assertEqual(function([], 3), [])

    def test_input_is_not_changed(self):
        for function in LIST_FUNCTIONS:
            for k in (1, 3, 6, 9):
                nums = [3, 2, 1, 5, 6, 4]
                result = function(nums, k)
                result.append(0)  # the result must be a new list
                self.assertEqual(nums, [3, 2, 1, 5, 6, 4])


    def test_k_beyond_the_machine_word(self):
        for function in LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(sorted(function([2, 9, 4], 10**30)), [2, 4, 9])
                self.assertEqual(function([], 10**30), [])


class KeepInOrderTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for function in KEEP_FUNCTIONS:
            with self.subTest(function=function.__name__, k=k):
                self.assertEqual(function(nums, k), expected)

    def test_original_order(self):
        self.check([3, 1, 5, 2, 4], 3, [3, 5, 4])

    def test_tie_at_the_cutoff_keeps_exactly_k_and_the_earlier_ones(self):
        self.check([4, 7, 4, 9, 4], 3, [4, 7, 9])
        self.check([4, 7, 4, 9, 4], 4, [4, 7, 4, 9])
        self.check([7, 4, 9, 4], 3, [7, 4, 9])
        self.check([2, 2, 2, 2], 2, [2, 2])

    def test_k_at_and_past_the_length(self):
        self.check([2, 1], 2, [2, 1])
        self.check([2, 1], 5, [2, 1])

    def test_negative_values(self):
        self.check([-4, -1, -9, -1], 2, [-1, -1])
        self.check([-4, -1, -9], 2, [-4, -1])

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(1200):
            spread = rng.choice((1, 4, 10**9))
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 18))]
            k = rng.randint(0, len(nums) + 2)
            self.check(nums, k, brute_keep(nums, k))

    def test_large_input(self):
        nums = list(range(100000)) + [0] * 100000
        self.check(nums, 10, list(range(99990, 100000)))
        self.check([1] * 200000, 100000, [1] * 100000)


class KeepWithTiesTests(unittest.TestCase):
    def test_result_may_be_longer_than_k(self):
        nums = [4, 7, 4, 9, 4]
        self.assertEqual(keep_k_largest_with_ties(nums, 3), nums)
        self.assertEqual(keep_k_largest_with_ties(nums, 2), [7, 9])
        self.assertEqual(keep_k_largest_with_ties(nums, 1), [9])

    def test_k_past_the_length(self):
        self.assertEqual(keep_k_largest_with_ties([2, 1], 5), [2, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(1200):
            spread = rng.choice((1, 4, 10**9))
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 18))]
            k = rng.randint(0, len(nums) + 2)
            self.assertEqual(
                keep_k_largest_with_ties(nums, k), brute_keep_with_ties(nums, k)
            )


class RankStoresTests(unittest.TestCase):
    A = Store(4.5, 2.0, True)
    B = Store(4.8, 9.0, True)
    C = Store(4.5, 1.0, True)
    D = Store(4.9, 0.5, False)

    def test_question_example(self):
        stores = [self.A, self.B, self.C, self.D]
        self.assertEqual(rank_stores(stores, 2), [self.B, self.C])
        self.assertEqual(rank_stores(stores, 2, "filter"), [self.B, self.C])
        self.assertEqual(rank_stores(stores, 2, "ignore"), [self.D, self.B])
        self.assertEqual(
            rank_stores(stores, 4, "ignore"), [self.D, self.B, self.C, self.A]
        )

    def test_flag_breaks_a_tie_only_after_distance(self):
        closed_near = Store(4, 1, False)
        closed_far = Store(4, 2, False)
        open_far = Store(4, 2, True)
        stores = [closed_far, open_far, closed_near]
        self.assertEqual(
            rank_stores(stores, 3, "tiebreak"), [closed_near, open_far, closed_far]
        )
        self.assertEqual(
            rank_stores(stores, 3, "ignore"), [closed_near, closed_far, open_far]
        )

    def test_full_tie_keeps_input_order_also_at_the_cutoff(self):
        # 1 == 1.0, so only the types show which store came back.
        stores = [Store(1, 5, True), Store(1.0, 5, True), Store(1, 5.0, True)]
        result = rank_stores(stores, 2)
        self.assertEqual(len(result), 2)
        self.assertIs(result[0], stores[0])
        self.assertIs(result[1], stores[1])

    def test_k_past_the_number_of_open_stores(self):
        stores = [self.D, self.A, self.D]
        self.assertEqual(rank_stores(stores, 3), [self.A])
        self.assertEqual(rank_stores([self.D], 1), [])

    def test_edges(self):
        self.assertEqual(rank_stores([], 0), [])
        self.assertEqual(rank_stores([], 2), [])
        self.assertEqual(rank_stores([self.A], 0), [])
        zero = Store(0, 0, True)
        far = Store(INF, INF, True)
        self.assertEqual(rank_stores([zero, far], 2), [far, zero])

    def test_huge_k_and_scores_that_a_float_would_merge(self):
        low = Store(2**53, 0, True)
        high = Store(2**53 + 1, 5, True)
        self.assertEqual(rank_stores([low, high], 1), [high])
        self.assertEqual(rank_stores([low, high], 10**30), [high, low])

    def test_bad_arguments(self):
        for bad in BAD_K:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                rank_stores([self.A], bad)
        for bad in ("", "Filter", "closed", None):
            with self.subTest(rule=bad), self.assertRaises(ValueError):
                rank_stores([self.A], 1, bad)

    def test_bad_fields_are_found_at_any_position_and_k(self):
        bad_stores = (
            Store(NAN, 1.0, True),
            Store(1.0, NAN, False),
            Store(1.0, -0.5, False),
            Store(1.0, 1.0, "False"),
            Store(1.0, 1.0, 1),
        )
        for bad in bad_stores:
            for stores in ([bad, self.A], [self.A, bad]):
                for k in (0, 1, 2):
                    with self.subTest(bad=bad, k=k):
                        with self.assertRaises(ValueError):
                            rank_stores(stores, k)

    def test_input_is_not_changed(self):
        stores = [self.A, self.B, self.C, self.D]
        rank_stores(stores, 3, "ignore")
        self.assertEqual(stores, [self.A, self.B, self.C, self.D])

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1200):
            stores = [
                Store(rng.randint(-1, 2) / 2, rng.randint(0, 2), rng.random() < 0.6)
                for _ in range(rng.randint(0, 12))
            ]
            k = rng.randint(0, len(stores) + 2)
            for rule in ("filter", "ignore", "tiebreak"):
                result = rank_stores(stores, k, rule)
                expected = brute_rank(stores, k, rule)
                self.assertEqual(result, expected)
                # Compare identity too, so that swapped equal stores show up.
                self.assertEqual([id(s) for s in result], [id(s) for s in expected])


class TopKLargestTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for function in TOP_FUNCTIONS:
            with self.subTest(function=function.__name__, k=k):
                self.assertEqual(function(nums, k), expected)

    def test_question_examples(self):
        self.check([3, 2, 1, 5, 6, 4], 3, [6, 5, 4])
        self.check([5, 1, 5, 3], 2, [5, 5])

    def test_negative_values(self):
        self.check([-4, -1, -9], 2, [-1, -4])

    def test_k_at_and_past_the_length(self):
        self.check([2, 8, 4], 3, [8, 4, 2])
        self.check([2, 8, 4], 4, [8, 4, 2])
        self.check([2, 8, 4], 100, [8, 4, 2])

    def test_sorted_inputs(self):
        self.check(list(range(50)), 4, [49, 48, 47, 46])
        self.check(list(range(50, 0, -1)), 4, [50, 49, 48, 47])

    def test_random_against_brute_force(self):
        rng = random.Random(74)
        for _ in range(1500):
            spread = rng.choice((1, 5, 10**9))
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 25))]
            k = rng.randint(0, len(nums) + 2)
            self.check(nums, k, brute_top_k(nums, k))

    def test_large_input(self):
        rng = random.Random(75)
        nums = [rng.randint(-(10**9), 10**9) for _ in range(200000)]
        ordered = sorted(nums, reverse=True)
        for k in (10, 100000):
            self.check(nums, k, ordered[:k])

    def test_no_full_sort_for_small_k(self):
        # A full sort of random values needs about n log2(n) = 14n comparisons.
        rng = random.Random(79)
        nums = [CountedInt(rng.randrange(10**9)) for _ in range(20000)]
        for function in TOP_FUNCTIONS:
            with self.subTest(function=function.__name__):
                CountedInt.comparisons = 0
                function(nums, 10)
                self.assertLess(CountedInt.comparisons, 3 * len(nums))

    def test_extra_space_stays_small_for_small_k(self):
        nums = list(range(200000))  # ascending, so every value enters the kept set
        for function in TOP_FUNCTIONS + (keep_k_largest, top_k_distinct):
            with self.subTest(function=function.__name__):
                tracemalloc.start()
                try:
                    function(nums, 10)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 100_000)  # one copy of nums needs 1.6 MB


class TopKDistinctTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(top_k_distinct([5, 1, 5, 3], 2), [5, 3])
        self.assertEqual(top_k_distinct([2, 2, 2], 2), [2])

    def test_value_that_left_and_comes_back(self):
        self.assertEqual(top_k_distinct([1, 5, 6, 1, 5], 2), [6, 5])

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(1200):
            spread = rng.choice((2, 6, 10**9))
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 20))]
            k = rng.randint(0, len(nums) + 2)
            self.assertEqual(top_k_distinct(nums, k), brute_top_k(set(nums), k))


if __name__ == "__main__":
    unittest.main()
