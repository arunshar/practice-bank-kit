"""Tests for m074. Run: practicebank test m074 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    merge_top_k,
    solve_text,
    top_k_frequent,
    top_k_indices,
    top_k_largest,
    top_k_largest_tighter,
)

BASE_FUNCTIONS = (top_k_largest, top_k_largest_tighter)
BAD_K = (-1, True, False, 1.0, "1", None)


def brute_top_k(nums, k):
    """Remove the maximum k times."""
    rest = list(nums)
    result = []
    for _ in range(k):
        best = max(rest)
        rest.remove(best)
        result.append(best)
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


class TopKLargestTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__, k=k):
                self.assertEqual(function(nums, k), expected)

    def test_source_example(self):
        self.check([3, 2, 1, 5, 6, 4], 3, [6, 5, 4])

    def test_duplicates_keep_separate_places(self):
        self.check([5, 1, 5, 3], 2, [5, 5])
        self.check([2, 2, 2, 2, 2], 2, [2, 2])

    def test_negative_values(self):
        self.check([-4, -1, -9], 2, [-1, -4])

    def test_k_equals_n(self):
        self.check([2, 8, 4], 3, [8, 4, 2])
        self.check([42], 1, [42])

    def test_k_zero(self):
        self.check([7, 7], 0, [])
        self.check([], 0, [])

    def test_k_one(self):
        self.check([1, 9, 3, 9, 2], 1, [9])

    def test_sorted_inputs(self):
        self.check(list(range(50)), 4, [49, 48, 47, 46])
        self.check(list(range(50, 0, -1)), 4, [50, 49, 48, 47])

    def test_extreme_values(self):
        big = 10**9
        self.check([0, -big, big, -big], 3, [big, 0, -big])

    def test_k_out_of_range_or_not_an_integer(self):
        for function in BASE_FUNCTIONS:
            for bad in BAD_K + (3,):
                with self.subTest(function=function.__name__, k=bad):
                    with self.assertRaises(ValueError):
                        function([1, 2], bad)
            with self.assertRaises(ValueError):
                function([], 1)

    def test_input_is_not_changed(self):
        for function in BASE_FUNCTIONS:
            for k in (1, 3, 6):
                nums = [3, 2, 1, 5, 6, 4]
                function(nums, k)
                self.assertEqual(nums, [3, 2, 1, 5, 6, 4])

    def test_random_against_brute_force(self):
        rng = random.Random(74)
        for _ in range(1500):
            n = rng.randint(0, 25)
            spread = rng.choice((1, 5, 10**9))
            nums = [rng.randint(-spread, spread) for _ in range(n)]
            k = rng.randint(0, n)
            self.check(nums, k, brute_top_k(nums, k))

    def test_largest_allowed_size(self):
        rng = random.Random(75)
        nums = [rng.randint(-(10**9), 10**9) for _ in range(200000)]
        ordered = sorted(nums, reverse=True)
        for k in (10, 100000):
            self.check(nums, k, ordered[:k])
        self.check([1] * 200000, 50000, [1] * 50000)


    def test_no_full_sort_for_small_k(self):
        # A full sort of random values needs about n log2(n) = 14n comparisons.
        rng = random.Random(79)
        nums = [CountedInt(rng.randrange(10**9)) for _ in range(20000)]
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                CountedInt.comparisons = 0
                function(nums, 10)
                self.assertLess(CountedInt.comparisons, 3 * len(nums))

    def test_extra_space_stays_small_for_small_k(self):
        nums = list(range(200000))  # ascending, so every value enters the kept set
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                tracemalloc.start()
                try:
                    function(nums, 10)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 100_000)  # one copy of nums needs 1.6 MB


class SolveTextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("6 3\n3 2 1 5 6 4\n"), "6 5 4")

    def test_k_zero_gives_an_empty_line(self):
        self.assertEqual(solve_text("2 0\n7 7\n"), "")

    def test_empty_list(self):
        self.assertEqual(solve_text("0 0\n\n"), "")
        self.assertEqual(solve_text("0 0"), "")

    def test_signs(self):
        self.assertEqual(solve_text("3 2\n-4 +1 -9"), "1 -4")

    def test_bad_text(self):
        cases = (
            "", "3", "2 1\n5", "2 1\n5 6 7", "-1 0", "1 1\nx", "1 1\n1.5",
            "1 2\n5", "1 -1\n5", "1 1\n1_0", "1 1\n\u0663", "1 1\n-",
        )
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class TopKIndicesTests(unittest.TestCase):
    def test_example_with_a_tie(self):
        self.assertEqual(top_k_indices([0.2, 0.9, 0.9, 0.1], 3), [1, 2, 0])

    def test_tie_at_the_cutoff_keeps_the_smaller_position(self):
        self.assertEqual(top_k_indices([5, 5, 5, 5], 2), [0, 1])
        self.assertEqual(top_k_indices([1, 5, 9, 5], 2), [2, 1])

    def test_edges(self):
        self.assertEqual(top_k_indices([], 0), [])
        self.assertEqual(top_k_indices([3, 4], 0), [])
        inf = float("inf")
        self.assertEqual(top_k_indices([-inf, 0.0, inf], 3), [2, 1, 0])

    def test_nan_is_rejected_at_any_position_and_k(self):
        nan = float("nan")
        for scores in ([nan, 1.0], [1.0, nan]):
            for k in (0, 1, 2):
                with self.assertRaises(ValueError):
                    top_k_indices(scores, k)

    def test_bad_k(self):
        for bad in BAD_K + (3,):
            with self.assertRaises(ValueError):
                top_k_indices([0.1, 0.2], bad)

    def test_random_against_full_ordering(self):
        rng = random.Random(76)
        for _ in range(800):
            scores = [rng.randint(0, 6) / 4 for _ in range(rng.randint(0, 20))]
            k = rng.randint(0, len(scores))
            order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
            self.assertEqual(top_k_indices(scores, k), order[:k])


class TopKFrequentTests(unittest.TestCase):
    def test_example_with_a_tie(self):
        self.assertEqual(top_k_frequent([4, 4, 1, 1, 9], 2), [1, 4])

    def test_tie_at_the_cutoff_keeps_the_smaller_value(self):
        self.assertEqual(top_k_frequent([3, -2, 8, 8], 2), [8, -2])

    def test_edges(self):
        self.assertEqual(top_k_frequent([], 0), [])
        self.assertEqual(top_k_frequent([6, 6], 0), [])
        self.assertEqual(top_k_frequent([6, 6], 1), [6])

    def test_k_is_limited_by_the_number_of_different_values(self):
        for bad in BAD_K + (2,):
            with self.assertRaises(ValueError):
                top_k_frequent([6, 6, 6], bad)

    def test_random_against_full_ordering(self):
        rng = random.Random(77)
        for _ in range(800):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(0, 25))]
            order = sorted(set(nums), key=lambda v: (-nums.count(v), v))
            k = rng.randint(0, len(order))
            self.assertEqual(top_k_frequent(nums, k), order[:k])


class MergeTopKTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(merge_top_k([[9, 4], [], [8, 7, 1]], 3), [9, 8, 7])

    def test_edges(self):
        self.assertEqual(merge_top_k([], 0), [])
        self.assertEqual(merge_top_k([[], []], 0), [])
        self.assertEqual(merge_top_k([[2, 2], [2]], 3), [2, 2, 2])

    def test_bad_k(self):
        for bad in BAD_K + (3,):
            with self.assertRaises(ValueError):
                merge_top_k([[5], [4]], bad)

    def test_shards_are_not_changed(self):
        shards = [[9, 4], [8, 7]]
        merge_top_k(shards, 4)
        self.assertEqual(shards, [[9, 4], [8, 7]])

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(800):
            shards = [
                sorted((rng.randint(-9, 9) for _ in range(rng.randint(0, 6))),
                       reverse=True)
                for _ in range(rng.randint(0, 5))
            ]
            everything = [value for shard in shards for value in shard]
            k = rng.randint(0, len(everything))
            self.assertEqual(merge_top_k(shards, k), brute_top_k(everything, k))


if __name__ == "__main__":
    unittest.main()
