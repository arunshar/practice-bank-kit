"""Tests for l020. They import only public names from solution."""

import itertools
import random
import unittest
from itertools import combinations

from solution import (
    combinations_with_reuse,
    count_unique_combinations,
    min_largest_part_sum,
    unique_combinations,
    unique_combinations_few_answers,
)

BAD_CANDIDATES = ([0], [3, -1], [1, 2.0], [True, 2], ["1"], [2, None], [50, 0])
BAD_TARGETS = (0, -1, 2.0, True, "3", None)


def brute_unique(candidates, target):
    """Try every subset of positions and keep the distinct sorted ones."""
    found = set()
    for size in range(1, len(candidates) + 1):
        for subset in combinations(sorted(candidates), size):
            if sum(subset) == target:
                found.add(subset)
    return [list(c) for c in sorted(found)]


def brute_reuse(candidates, target):
    """Grow every multiset one value at a time."""
    found = set()
    frontier = {()}
    while frontier:
        grown = set()
        for combo in frontier:
            for value in candidates:
                bigger = tuple(sorted(combo + (value,)))
                if sum(bigger) == target:
                    found.add(bigger)
                elif sum(bigger) < target:
                    grown.add(bigger)
        frontier = grown
    return [list(c) for c in sorted(found)]


def brute_split(numbers, parts):
    best = None
    for cuts in combinations(range(1, len(numbers)), parts - 1):
        edges = (0,) + cuts + (len(numbers),)
        worst = max(sum(numbers[a:b]) for a, b in zip(edges, edges[1:]))
        best = worst if best is None else min(best, worst)
    return best


class UniqueCombinationsCases:
    """Shared cases for the two functions with the same contract."""

    def solve(self, candidates, target):
        raise NotImplementedError

    def test_source_example_one(self):
        self.assertEqual(
            self.solve([10, 1, 2, 7, 6, 1, 5], 8),
            [[1, 1, 6], [1, 2, 5], [1, 7], [2, 6]],
        )

    def test_source_example_two(self):
        self.assertEqual(self.solve([2, 5, 2, 1, 2], 5), [[1, 2, 2], [5]])

    def test_equal_values_can_share_a_combination(self):
        self.assertEqual(self.solve([1, 1, 1], 2), [[1, 1]])
        self.assertEqual(self.solve([1, 1, 1], 3), [[1, 1, 1]])

    def test_an_element_is_not_reused(self):
        self.assertEqual(self.solve([2], 4), [])
        self.assertEqual(self.solve([1, 1], 3), [])

    def test_no_answer_and_single_answer(self):
        self.assertEqual(self.solve([3], 2), [])
        self.assertEqual(self.solve([5], 5), [[5]])
        self.assertEqual(self.solve([50, 50], 30), [])

    def test_empty_candidates(self):
        self.assertEqual(self.solve([], 1), [])

    def test_whole_list_is_the_answer(self):
        self.assertEqual(self.solve([4, 3, 2, 1], 10), [[1, 2, 3, 4]])

    def test_lexicographic_order_is_numeric(self):
        self.assertEqual(self.solve([10, 9, 2, 1], 11), [[1, 10], [2, 9]])

    def test_input_is_not_modified_and_tuple_works(self):
        data = [3, 1, 2]
        self.solve(data, 3)
        self.assertEqual(data, [3, 1, 2])
        self.assertEqual(self.solve((3, 1, 2), 3), [[1, 2], [3]])

    def test_result_lists_are_independent(self):
        result = self.solve([1, 2, 3], 3)
        result[0].append(99)
        self.assertEqual(result, [[1, 2, 99], [3]])

    def test_deep_combination(self):
        self.assertEqual(self.solve([1] * 3000, 3000), [[1] * 3000])

    def test_invalid_inputs(self):
        for bad in BAD_CANDIDATES:
            with self.subTest(candidates=bad), self.assertRaises(ValueError):
                self.solve(bad, 3)
        for bad in BAD_TARGETS:
            with self.subTest(target=bad), self.assertRaises(ValueError):
                self.solve([1, 2], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(400):
            data = [rng.randint(1, 9) for _ in range(rng.randint(0, 10))]
            target = rng.randint(1, 25)
            with self.subTest(data=data, target=target):
                self.assertEqual(self.solve(data, target), brute_unique(data, target))


class TestUniqueCombinations(UniqueCombinationsCases, unittest.TestCase):
    def solve(self, candidates, target):
        return unique_combinations(candidates, target)

    def test_largest_source_limits(self):
        data = [1 + i % 50 for i in range(100)]  # two copies of 1 to 50
        result = unique_combinations(data, 30)
        self.assertEqual(result, sorted(result))
        self.assertEqual(len(result), len({tuple(c) for c in result}))
        for combo in result:
            self.assertEqual(sum(combo), 30)
            self.assertTrue(all(combo.count(v) <= 2 for v in combo))
        self.assertEqual(len(result), count_unique_combinations(data, 30))


class TestFewAnswers(UniqueCombinationsCases, unittest.TestCase):
    def solve(self, candidates, target):
        return unique_combinations_few_answers(candidates, target)

    def test_many_partial_sums_but_no_answer(self):
        evens = list(range(2, 202, 2))
        self.assertEqual(unique_combinations_few_answers(evens, 2001), [])

    def test_many_partial_sums_but_one_answer(self):
        evens = list(range(2, 202, 2))  # total 10100
        self.assertEqual(unique_combinations_few_answers(evens, 10100), [evens])
        self.assertEqual(unique_combinations_few_answers(evens, 10098), [evens[1:]])


class TestReuse(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(combinations_with_reuse([2, 3, 5], 8),
                         [[2, 2, 2, 2], [2, 3, 3], [3, 5]])
        self.assertEqual(combinations_with_reuse([2], 3), [])
        self.assertEqual(combinations_with_reuse([], 3), [])

    def test_repeated_input_value_counts_once(self):
        self.assertEqual(combinations_with_reuse([2, 2], 4), [[2, 2]])

    def test_deep_combination(self):
        self.assertEqual(combinations_with_reuse([1], 3000), [[1] * 3000])

    def test_invalid_inputs(self):
        for bad in BAD_CANDIDATES:
            with self.subTest(candidates=bad), self.assertRaises(ValueError):
                combinations_with_reuse(bad, 3)
        for bad in BAD_TARGETS:
            with self.subTest(target=bad), self.assertRaises(ValueError):
                combinations_with_reuse([1, 2], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(200):
            data = [rng.randint(1, 8) for _ in range(rng.randint(0, 5))]
            target = rng.randint(1, 14)
            with self.subTest(data=data, target=target):
                self.assertEqual(combinations_with_reuse(data, target),
                                 brute_reuse(data, target))


class TestCount(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_unique_combinations([10, 1, 2, 7, 6, 1, 5], 8), 4)
        self.assertEqual(count_unique_combinations([2, 5, 2, 1, 2], 5), 2)
        self.assertEqual(count_unique_combinations([], 5), 0)
        self.assertEqual(count_unique_combinations([4], 3), 0)

    def test_huge_count(self):
        # Subsets of 1..100 pair up with their complements around 2525.
        data = list(range(1, 101))
        count = count_unique_combinations(data, 2525)
        self.assertGreater(count, 10 ** 26)
        self.assertEqual(count_unique_combinations(data, 2500),
                         count_unique_combinations(data, 2550))

    def test_invalid_inputs(self):
        for bad in BAD_CANDIDATES:
            with self.subTest(candidates=bad), self.assertRaises(ValueError):
                count_unique_combinations(bad, 3)
        for bad in BAD_TARGETS:
            with self.subTest(target=bad), self.assertRaises(ValueError):
                count_unique_combinations([1, 2], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(40)
        for _ in range(300):
            data = [rng.randint(1, 7) for _ in range(rng.randint(0, 10))]
            target = rng.randint(1, 25)
            with self.subTest(data=data, target=target):
                self.assertEqual(count_unique_combinations(data, target),
                                 len(brute_unique(data, target)))


class TestMinLargestPartSum(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_largest_part_sum([4, 1, 6, 3], 2), 9)
        self.assertEqual(min_largest_part_sum([4, 1, 6, 3], 1), 14)
        self.assertEqual(min_largest_part_sum([4, 1, 6, 3], 4), 6)

    def test_zeros(self):
        self.assertEqual(min_largest_part_sum([0, 0, 0], 2), 0)
        self.assertEqual(min_largest_part_sum([0], 1), 0)

    def test_invalid_inputs(self):
        for numbers, parts in (([], 1), ([1, 2], 0), ([1, 2], 3), ([1, 2], -1),
                               ([1, -2], 1), ([1, 2.5], 1), ([True], 1),
                               ([1, 2], True), ([1, 2], 1.0)):
            with self.subTest(numbers=numbers, parts=parts):
                with self.assertRaises(ValueError):
                    min_largest_part_sum(numbers, parts)

    def test_random_against_brute_force(self):
        rng = random.Random(410)
        for _ in range(400):
            data = [rng.randint(0, 12) for _ in range(rng.randint(1, 9))]
            parts = rng.randint(1, len(data))
            with self.subTest(data=data, parts=parts):
                self.assertEqual(min_largest_part_sum(data, parts),
                                 brute_split(data, parts))


class TestAdversarial(unittest.TestCase):
    def test_every_short_list(self):
        for size in range(6):
            for data in itertools.product((1, 2, 3), repeat=size):
                for target in range(1, 8):
                    expected = brute_unique(data, target)
                    case = (data, target)
                    self.assertEqual(unique_combinations(data, target), expected, case)
                    self.assertEqual(
                        unique_combinations_few_answers(data, target), expected, case)
                    self.assertEqual(
                        count_unique_combinations(data, target), len(expected), case)

    def test_all_partitions_of_thirty(self):
        # Enough copies of each value to write 30 in every possible way.
        data = [v for v in range(1, 31) for _ in range(30 // v)]
        result = unique_combinations(data, 30)
        self.assertEqual(len(result), 5604)
        self.assertEqual(result[0], [1] * 30)
        self.assertEqual(result[-1], [30])
        self.assertEqual(unique_combinations_few_answers(data, 30), result)
        self.assertEqual(count_unique_combinations(data, 30), 5604)

    def test_many_equal_copies(self):
        self.assertEqual(unique_combinations([1] * 100, 30), [[1] * 30])
        self.assertEqual(count_unique_combinations([1] * 100, 30), 1)
        data = [2] * 1000 + [3]
        self.assertEqual(
            unique_combinations_few_answers(data, 2001), [[2] * 999 + [3]])

    def test_split_with_large_numbers(self):
        big = 10**30
        self.assertEqual(min_largest_part_sum([big, 1, big], 2), big + 1)
        self.assertEqual(min_largest_part_sum([0, big, 0], 3), big)


if __name__ == "__main__":
    unittest.main()
