"""Tests for l038. They import only from the module solution."""

import itertools
import random
import unittest

from solution import (
    count_unique_permutations,
    iter_unique_permutations,
    kth_unique_permutation,
    next_permutation,
    unique_arrangements,
    unique_permutations,
)


def brute_force(numbers, length=None):
    """All distinct orderings in lexicographic order, from all positions."""
    return [list(p) for p in sorted(set(itertools.permutations(numbers, length)))]


EXAMPLES = [
    ([1, 1, 2], [[1, 1, 2], [1, 2, 1], [2, 1, 1]]),
    ([1, 2, 3], [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]),
    ([0, -1, 0], [[-1, 0, 0], [0, -1, 0], [0, 0, -1]]),
    ([7, 7, 7], [[7, 7, 7]]),
    ([5], [[5]]),
    ([], [[]]),
]
BAD_LISTS = [[1, 1.0], ["1"], [None, 2], [True, 1]]


def random_lists(seed, rounds, max_size=6):
    rng = random.Random(seed)
    for _ in range(rounds):
        size = rng.randint(0, max_size)
        spread = rng.randint(0, 4)
        yield [rng.randint(-spread, spread) for _ in range(size)]


class UniquePermutationsTest(unittest.TestCase):
    def test_examples(self):
        for numbers, expected in EXAMPLES:
            with self.subTest(numbers=numbers):
                # Comparing sorted lists also catches a repeated ordering.
                self.assertEqual(sorted(unique_permutations(numbers)), expected)

    def test_two_values_with_two_copies_each(self):
        result = unique_permutations([2, 1, 2, 1])
        self.assertEqual(len(result), 6)
        self.assertEqual(sorted(result), brute_force([1, 1, 2, 2]))

    def test_random_against_brute_force(self):
        for numbers in random_lists(38, 250):
            with self.subTest(numbers=numbers):
                self.assertEqual(
                    sorted(unique_permutations(numbers)), brute_force(numbers))

    def test_input_is_unchanged_and_results_are_independent(self):
        numbers = [3, 1, 3]
        result = unique_permutations(numbers)
        self.assertEqual(numbers, [3, 1, 3])
        self.assertEqual(len({id(ordering) for ordering in result}), 3)
        result[0].append(99)
        self.assertTrue(all(len(ordering) == 3 for ordering in result[1:]))

    def test_accepts_a_tuple(self):
        self.assertEqual(sorted(unique_permutations((2, 1))), [[1, 2], [2, 1]])

    def test_long_list_of_equal_values(self):
        self.assertEqual(unique_permutations([4] * 5000), [[4] * 5000])

    def test_many_copies_with_one_different_value(self):
        result = unique_permutations([0] * 59 + [1])
        self.assertEqual(sorted(o.index(1) for o in result), list(range(60)))

    def test_interleaved_equal_values_with_zero_and_large_integers(self):
        numbers = [0, 10**30, 0, -(10**30), 10**30]
        result = unique_permutations(numbers)
        self.assertEqual(len(result), 30)
        self.assertEqual(sorted(result), brute_force(numbers))

    def test_rejects_non_integers(self):
        for numbers in BAD_LISTS:
            with self.subTest(numbers=numbers), self.assertRaises(ValueError):
                unique_permutations(numbers)


class UniqueArrangementsTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            sorted(unique_arrangements([1, 1, 2], 2)), [[1, 1], [1, 2], [2, 1]])

    def test_length_zero_and_full_length(self):
        self.assertEqual(unique_arrangements([1, 1, 2], 0), [[]])
        self.assertEqual(unique_arrangements([], 0), [[]])
        self.assertEqual(
            sorted(unique_arrangements([1, 1, 2], 3)), brute_force([1, 1, 2]))

    def test_random_against_brute_force(self):
        for numbers in random_lists(39, 100):
            for length in range(len(numbers) + 1):
                with self.subTest(numbers=numbers, length=length):
                    self.assertEqual(
                        sorted(unique_arrangements(numbers, length)),
                        brute_force(numbers, length))

    def test_short_orderings_of_a_long_list(self):
        numbers = [3] * 3000 + [-3]
        self.assertEqual(
            sorted(unique_arrangements(numbers, 2)), [[-3, 3], [3, -3], [3, 3]])

    def test_rejects_bad_input(self):
        for length in (-1, 4, 1.0, True, None):
            with self.subTest(length=length), self.assertRaises(ValueError):
                unique_arrangements([1, 1, 2], length)
        for numbers in BAD_LISTS:
            with self.subTest(numbers=numbers), self.assertRaises(ValueError):
                unique_arrangements(numbers, 1)


class IterUniquePermutationsTest(unittest.TestCase):
    def test_examples_in_order(self):
        for numbers, expected in EXAMPLES:
            with self.subTest(numbers=numbers):
                self.assertEqual(list(iter_unique_permutations(numbers)), expected)
        self.assertEqual(
            list(iter_unique_permutations([2, 1, 1])),
            [[1, 1, 2], [1, 2, 1], [2, 1, 1]])

    def test_random_in_order_against_brute_force(self):
        for numbers in random_lists(40, 250):
            with self.subTest(numbers=numbers):
                self.assertEqual(
                    list(iter_unique_permutations(numbers)), brute_force(numbers))

    def test_first_results_of_a_huge_output(self):
        # 30 different values have far too many orderings to build first.
        first = list(itertools.islice(iter_unique_permutations(range(30)), 3))
        head = list(range(27))
        self.assertEqual(
            first, [head + [27, 28, 29], head + [27, 29, 28], head + [28, 27, 29]])

    def test_changing_a_result_does_not_disturb_the_rest(self):
        numbers = [2, 1, 1]
        seen = []
        for ordering in iter_unique_permutations(numbers):
            seen.append(ordering[:])
            ordering.clear()
        self.assertEqual(seen, [[1, 1, 2], [1, 2, 1], [2, 1, 1]])
        self.assertEqual(numbers, [2, 1, 1])

    def test_rejects_bad_input_at_the_call(self):
        for numbers in BAD_LISTS:
            with self.subTest(numbers=numbers), self.assertRaises(ValueError):
                iter_unique_permutations(numbers)


class NextPermutationTest(unittest.TestCase):
    def test_known_steps(self):
        cases = [
            ([1, 3, 2], [2, 1, 3]),
            ([1, 2, 2], [2, 1, 2]),
            ([1, 5, 1], [5, 1, 1]),
            ([2, 3, 3, 2, 2, 1], [3, 1, 2, 2, 2, 3]),
        ]
        for numbers, expected in cases:
            with self.subTest(numbers=numbers):
                before = numbers[:]
                self.assertEqual(next_permutation(numbers), expected)
                self.assertEqual(numbers, before)

    def test_last_ordering_gives_none(self):
        for numbers in ([], [5], [7, 7], [3, 2, 1], [2, 2, 1]):
            with self.subTest(numbers=numbers):
                self.assertIsNone(next_permutation(numbers))

    def test_every_step_against_brute_force(self):
        for numbers in random_lists(41, 60, max_size=5):
            ordered = brute_force(numbers)
            for current, following in zip(ordered, ordered[1:] + [None]):
                with self.subTest(current=current):
                    self.assertEqual(next_permutation(current), following)

    def test_rejects_non_integers(self):
        for numbers in BAD_LISTS:
            with self.subTest(numbers=numbers), self.assertRaises(ValueError):
                next_permutation(numbers)


class CountTest(unittest.TestCase):
    def test_known_counts(self):
        cases = [([1, 1, 2], 3), ([], 1), ([5], 1), ([7, 7, 7], 1),
                 ([1, 1, 2, 2], 6), (list(range(10)), 3628800),
                 ([0] * 50 + [1] * 2, 1326)]
        for numbers, expected in cases:
            with self.subTest(numbers=numbers):
                self.assertEqual(count_unique_permutations(numbers), expected)

    def test_random_against_brute_force(self):
        for numbers in random_lists(42, 150):
            with self.subTest(numbers=numbers):
                self.assertEqual(
                    count_unique_permutations(numbers), len(brute_force(numbers)))

    def test_rejects_non_integers(self):
        for numbers in BAD_LISTS:
            with self.subTest(numbers=numbers), self.assertRaises(ValueError):
                count_unique_permutations(numbers)


class KthTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(kth_unique_permutation([1, 1, 2], 2), [1, 2, 1])

    def test_every_place_against_brute_force(self):
        for numbers in random_lists(43, 60, max_size=5):
            for k, expected in enumerate(brute_force(numbers), start=1):
                with self.subTest(numbers=numbers, k=k):
                    self.assertEqual(kth_unique_permutation(numbers, k), expected)

    def test_last_place_of_a_long_list(self):
        numbers = list(range(20)) * 2
        last = count_unique_permutations(numbers)
        self.assertEqual(
            kth_unique_permutation(numbers, last), sorted(numbers, reverse=True))

    def test_input_is_unchanged(self):
        numbers = [2, 1, 1]
        kth_unique_permutation(numbers, 3)
        self.assertEqual(numbers, [2, 1, 1])

    def test_rejects_bad_input(self):
        for k in (0, -1, 4, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kth_unique_permutation([1, 1, 2], k)
        with self.assertRaises(ValueError):
            kth_unique_permutation([], 2)
        for numbers in BAD_LISTS:
            with self.subTest(numbers=numbers), self.assertRaises(ValueError):
                kth_unique_permutation(numbers, 1)


if __name__ == "__main__":
    unittest.main()
