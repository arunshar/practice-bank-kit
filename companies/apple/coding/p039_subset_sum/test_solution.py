"""Tests for p039. Run with: practicebank test p039 --target solution"""

import random
import unittest
from itertools import combinations, permutations

from solution import (
    all_subsets_with_sum,
    count_subsets_with_sum,
    distinct_subsets_with_sum,
    find_one_subset,
    has_subset_sum,
    has_subset_sum_any_integers,
    iter_subsets_with_sum,
)

# (arr, target, expected subsets by position, sorted)
CASES = [
    ([5, 1, 8, 3, 2], 10, [[5, 3, 2], [8, 2]]),
    ([4, 6, 10], 9, []),
    ([2, 2, 3], 5, [[2, 3], [2, 3]]),
    ([0, 7], 7, [[0, 7], [7]]),
    ([3, 1], 0, [[]]),
    ([], 4, []),
    ([], 0, [[]]),
    ([0, 0], 0, [[], [0], [0], [0, 0]]),
    ([5], 5, [[5]]),
    ([5], 10, []),  # One element cannot be used twice.
    ([3, 5], 6, []),
    ([1, 2, 3], 6, [[1, 2, 3]]),
    ([1, 2, 3], 7, []),
    ([4, 0], 4, [[4], [4, 0]]),  # The zero comes after the sum is complete.
    ([3, 1], -1, []),
]


def brute_force(arr, target):
    """Try every set of positions."""
    return sorted(
        [arr[i] for i in positions]
        for size in range(len(arr) + 1)
        for positions in combinations(range(len(arr)), size)
        if sum(arr[i] for i in positions) == target
    )


def is_subsequence(part, whole):
    rest = iter(whole)
    return all(any(value == other for other in rest) for value in part)


class ExampleTests(unittest.TestCase):
    def check(self, arr, target, expected):
        """Compare every function with the expected subsets."""
        original = list(arr)
        self.assertIs(has_subset_sum(arr, target), bool(expected))
        self.assertIs(has_subset_sum_any_integers(arr, target), bool(expected))
        self.assertEqual(sorted(all_subsets_with_sum(arr, target)), expected)
        self.assertEqual(sorted(iter_subsets_with_sum(arr, target)), expected)
        self.assertEqual(count_subsets_with_sum(arr, target), len(expected))

        distinct = distinct_subsets_with_sum(arr, target)
        wanted = sorted({tuple(sorted(subset)) for subset in expected})
        self.assertEqual(sorted(map(tuple, distinct)), wanted)

        witness = find_one_subset(arr, target)
        if expected:
            self.assertIsNotNone(witness)
            self.assertEqual(sum(witness), target)
            self.assertTrue(is_subsequence(witness, arr))
        else:
            self.assertIsNone(witness)
        self.assertEqual(arr, original)

    def test_listed_cases(self):
        for arr, target, expected in CASES:
            with self.subTest(arr=arr, target=target):
                self.check(arr, target, expected)

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(600):
            arr = [rng.randint(0, 9) for _ in range(rng.randint(0, 8))]
            target = rng.randint(-1, sum(arr) + 2)
            with self.subTest(arr=arr, target=target):
                self.check(arr, target, brute_force(arr, target))


class VariantTests(unittest.TestCase):
    def test_distinct_example(self):
        self.assertEqual(distinct_subsets_with_sum([2, 2, 3], 5), [[2, 3]])

    def test_distinct_keeps_repeated_values_inside_a_subset(self):
        found = distinct_subsets_with_sum([2, 1, 2, 1, 4], 4)
        self.assertEqual(sorted(found), [[1, 1, 2], [2, 2], [4]])

    def test_distinct_counts_zeros_by_how_many_are_used(self):
        found = distinct_subsets_with_sum([0, 3, 0, 3], 3)
        self.assertEqual(sorted(found), [[0, 0, 3], [0, 3], [3]])
        self.assertEqual(sorted(distinct_subsets_with_sum([0, 0], 0)), [[], [0], [0, 0]])

    def test_one_witness_never_reuses_an_item(self):
        # Two copies of 4 or four copies of 2 would reach 8, but one of each does not.
        self.assertIsNone(find_one_subset([2, 4], 8))
        self.assertEqual(find_one_subset([4, 2, 0, 4], 8), [4, 4])
        self.assertFalse(has_subset_sum([2, 4, 0], 8))

    def test_array_order_does_not_change_the_answers(self):
        for arr in permutations([0, 1, 2, 2, 5]):
            self.assertTrue(has_subset_sum(arr, 5))
            self.assertEqual(count_subsets_with_sum(arr, 5), 4)
            self.assertEqual(len(all_subsets_with_sum(arr, 5)), 4)
            self.assertEqual(sorted(distinct_subsets_with_sum(arr, 5)),
                             [[0, 1, 2, 2], [0, 5], [1, 2, 2], [5]])

    def test_any_integers_edges(self):
        self.assertTrue(has_subset_sum_any_integers([], 0))
        self.assertFalse(has_subset_sum_any_integers([], -1))
        self.assertTrue(has_subset_sum_any_integers([-7], -7))
        self.assertFalse(has_subset_sum_any_integers([-7], 7))
        self.assertTrue(has_subset_sum_any_integers([-10**18, 10**18 + 1], 1))

    def test_any_integers_random(self):
        rng = random.Random(40)
        for _ in range(400):
            arr = [rng.randint(-9, 9) for _ in range(rng.randint(0, 8))]
            target = rng.randint(-20, 20)
            with self.subTest(arr=arr, target=target):
                self.assertIs(
                    has_subset_sum_any_integers(arr, target),
                    bool(brute_force(arr, target)),
                )

    def test_any_integers_huge_values(self):
        arr = [10**15 + 2 * i for i in range(30)]
        self.assertTrue(has_subset_sum_any_integers(arr, arr[0] + arr[17] + arr[29]))
        self.assertFalse(has_subset_sum_any_integers(arr, 3 * 10**15 + 1))

    def test_iterator_returns_independent_lists(self):
        found = []
        for subset in iter_subsets_with_sum([0, 7], 7):
            found.append(list(subset))
            subset.append(99)
        self.assertEqual(sorted(found), [[0, 7], [7]])


class SizeTests(unittest.TestCase):
    def test_decision_on_a_larger_input(self):
        evens = [2 * i for i in range(1, 101)]  # The total is 10100.
        self.assertFalse(has_subset_sum(evens, 5001))
        self.assertTrue(has_subset_sum(evens, 5002))
        self.assertIsNone(find_one_subset(evens, 5001))
        self.assertEqual(sum(find_one_subset(evens, 5002)), 5002)

    def test_target_far_above_the_total(self):
        self.assertFalse(has_subset_sum([1, 2], 10**15))
        self.assertIsNone(find_one_subset([1, 2], 10**15))
        self.assertEqual(count_subsets_with_sum([1, 2], 10**15), 0)
        self.assertEqual(list(iter_subsets_with_sum([1, 2], 10**15)), [])

    def test_large_count(self):
        self.assertEqual(count_subsets_with_sum([0] * 200, 0), 2**200)

    def test_iterator_long_array_one_answer(self):
        ones = [1] * 1500
        self.assertEqual(list(iter_subsets_with_sum(ones, 1500)), [ones])

    def test_iterator_can_stop_early(self):
        first = next(iter(iter_subsets_with_sum([1] * 60, 30)))
        self.assertEqual(first, [1] * 30)

    def test_long_array_with_small_subsets(self):
        self.assertEqual(len(all_subsets_with_sum([1] * 3000, 1)), 3000)


class ValidationTests(unittest.TestCase):
    NON_NEGATIVE_ONLY = [
        has_subset_sum,
        all_subsets_with_sum,
        distinct_subsets_with_sum,
        find_one_subset,
        count_subsets_with_sum,
        iter_subsets_with_sum,
    ]

    def test_negative_element(self):
        for function in self.NON_NEGATIVE_ONLY:
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function([3, -1], 2)

    def test_non_integers(self):
        bad = [([1.0, 2], 2), (["1"], 1), ([True], 1), ([1], 1.0), ([1], True), ([1], None)]
        for function in self.NON_NEGATIVE_ONLY + [has_subset_sum_any_integers]:
            for arr, target in bad:
                with self.subTest(function=function.__name__, arr=arr, target=target):
                    with self.assertRaises(ValueError):
                        function(arr, target)


if __name__ == "__main__":
    unittest.main()
