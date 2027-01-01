"""Tests for p137. Run with: practicebank test p137 --target solution"""

import itertools
import random
import unittest
from math import comb, factorial

from solution import (
    count_unique_permutations,
    iter_unique_permutations,
    kth_unique_permutation,
    next_permutation,
    permute,
    unique_arrangements,
    unique_permutations,
)


def brute_force(nums, length=None):
    """All distinct orderings in lexicographic order, from all positions."""
    return [list(p) for p in sorted(set(itertools.permutations(nums, length)))]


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


class PermuteTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([1, 2, 3],
             [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]),
            ([0, 1], [[0, 1], [1, 0]]),
            ([1], [[1]]),
            ([5, -5], [[-5, 5], [5, -5]]),
            ([], [[]]),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                # Comparing sorted lists also catches a repeated ordering.
                self.assertEqual(sorted(permute(nums)), expected)

    def test_random_distinct_lists_against_brute_force(self):
        rng = random.Random(137)
        for _ in range(60):
            nums = rng.sample(range(-10, 11), rng.randint(1, 6))
            with self.subTest(nums=nums):
                before = nums[:]
                result = permute(nums)
                self.assertEqual(sorted(result), brute_force(nums))
                self.assertEqual(nums, before)
                self.assertEqual(sorted(result), sorted(unique_permutations(nums)))

    def test_results_are_independent(self):
        result = permute([3, 1, 2])
        self.assertEqual(len({id(ordering) for ordering in result}), 6)
        result[0].append(99)
        self.assertTrue(all(len(ordering) == 3 for ordering in result[1:]))

    def test_above_the_source_limit(self):
        result = permute(range(8))
        self.assertEqual(len(result), 40320)
        self.assertEqual(len(set(map(tuple, result))), 40320)

    def test_rejects_repeats_and_non_integers(self):
        for nums in [[1, 1], [2, 0, 2], [0, False], *BAD_LISTS]:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                permute(nums)


class UniquePermutationsTest(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                # Comparing sorted lists also catches a repeated ordering.
                self.assertEqual(sorted(unique_permutations(nums)), expected)

    def test_two_values_with_two_copies_each(self):
        result = unique_permutations([2, 1, 2, 1])
        self.assertEqual(len(result), 6)
        self.assertEqual(sorted(result), brute_force([1, 1, 2, 2]))

    def test_random_against_brute_force(self):
        for nums in random_lists(38, 250):
            with self.subTest(nums=nums):
                self.assertEqual(
                    sorted(unique_permutations(nums)), brute_force(nums))

    def test_input_is_unchanged_and_results_are_independent(self):
        nums = [3, 1, 3]
        result = unique_permutations(nums)
        self.assertEqual(nums, [3, 1, 3])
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
        nums = [0, 10**30, 0, -(10**30), 10**30]
        result = unique_permutations(nums)
        self.assertEqual(len(result), 30)
        self.assertEqual(sorted(result), brute_force(nums))

    def test_rejects_non_integers(self):
        for nums in BAD_LISTS:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                unique_permutations(nums)


class UniqueArrangementsTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            sorted(unique_arrangements([1, 1, 2], 2)), [[1, 1], [1, 2], [2, 1]])
        self.assertEqual(
            sorted(unique_arrangements([1, 2, 3], 2)),
            [[1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2]])

    def test_length_zero_and_full_length(self):
        self.assertEqual(unique_arrangements([1, 1, 2], 0), [[]])
        self.assertEqual(unique_arrangements([], 0), [[]])
        self.assertEqual(
            sorted(unique_arrangements([1, 1, 2], 3)), brute_force([1, 1, 2]))

    def test_random_against_brute_force(self):
        for nums in random_lists(39, 100):
            for length in range(len(nums) + 1):
                with self.subTest(nums=nums, length=length):
                    self.assertEqual(
                        sorted(unique_arrangements(nums, length)),
                        brute_force(nums, length))

    def test_short_orderings_of_a_long_list(self):
        nums = [3] * 3000 + [-3]
        self.assertEqual(
            sorted(unique_arrangements(nums, 2)), [[-3, 3], [3, -3], [3, 3]])

    def test_rejects_bad_input(self):
        for length in (-1, 4, 1.0, True, None):
            with self.subTest(length=length), self.assertRaises(ValueError):
                unique_arrangements([1, 1, 2], length)
        for nums in BAD_LISTS:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                unique_arrangements(nums, 1)


class IterUniquePermutationsTest(unittest.TestCase):
    def test_examples_in_order(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(list(iter_unique_permutations(nums)), expected)
        self.assertEqual(
            list(iter_unique_permutations([2, 1, 1])),
            [[1, 1, 2], [1, 2, 1], [2, 1, 1]])

    def test_random_in_order_against_brute_force(self):
        for nums in random_lists(40, 250):
            with self.subTest(nums=nums):
                self.assertEqual(
                    list(iter_unique_permutations(nums)), brute_force(nums))

    def test_first_results_of_a_huge_output(self):
        # 30 different values have far too many orderings to build first.
        orderings = iter_unique_permutations(range(30))
        first = [next(orderings) for _ in range(3)]
        head = list(range(27))
        self.assertEqual(
            first, [head + [27, 28, 29], head + [27, 29, 28], head + [28, 27, 29]])

    def test_changing_a_result_does_not_disturb_the_rest(self):
        nums = [2, 1, 1]
        seen = []
        for ordering in iter_unique_permutations(nums):
            seen.append(ordering[:])
            ordering.clear()
        self.assertEqual(seen, [[1, 1, 2], [1, 2, 1], [2, 1, 1]])
        self.assertEqual(nums, [2, 1, 1])

    def test_rejects_bad_input_at_the_call(self):
        for nums in BAD_LISTS:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                iter_unique_permutations(nums)


class NextPermutationTest(unittest.TestCase):
    def test_known_steps(self):
        cases = [
            ([1, 3, 2], [2, 1, 3]),
            ([1, 2, 2], [2, 1, 2]),
            ([1, 5, 1], [5, 1, 1]),
            ([2, 3, 3, 2, 2, 1], [3, 1, 2, 2, 2, 3]),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                before = nums[:]
                self.assertEqual(next_permutation(nums), expected)
                self.assertEqual(nums, before)

    def test_last_ordering_gives_none(self):
        for nums in ([], [5], [7, 7], [3, 2, 1], [2, 2, 1]):
            with self.subTest(nums=nums):
                self.assertIsNone(next_permutation(nums))

    def test_every_step_against_brute_force(self):
        for nums in random_lists(41, 60, max_size=5):
            ordered = brute_force(nums)
            for current, following in zip(ordered, ordered[1:] + [None]):
                with self.subTest(current=current):
                    self.assertEqual(next_permutation(current), following)

    def test_rejects_non_integers(self):
        for nums in BAD_LISTS:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                next_permutation(nums)


class CountTest(unittest.TestCase):
    def test_known_counts(self):
        cases = [([1, 2, 3], 6), ([1, 1, 2], 3), ([], 1), ([5], 1), ([7, 7, 7], 1),
                 ([1, 1, 2, 2], 6), (list(range(10)), 3628800),
                 ([0] * 50 + [1] * 2, 1326)]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(count_unique_permutations(nums), expected)

    def test_random_against_brute_force(self):
        for nums in random_lists(42, 150):
            with self.subTest(nums=nums):
                self.assertEqual(
                    count_unique_permutations(nums), len(brute_force(nums)))

    def test_rejects_non_integers(self):
        for nums in BAD_LISTS:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                count_unique_permutations(nums)


class KthTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(kth_unique_permutation([1, 2, 3], 4), [2, 3, 1])
        self.assertEqual(kth_unique_permutation([1, 1, 2], 2), [1, 2, 1])

    def test_every_place_against_brute_force(self):
        for nums in random_lists(43, 60, max_size=5):
            for k, expected in enumerate(brute_force(nums), start=1):
                with self.subTest(nums=nums, k=k):
                    self.assertEqual(kth_unique_permutation(nums, k), expected)

    def test_last_place_of_a_long_list(self):
        nums = list(range(20)) * 2
        last = factorial(40) // 2**20
        self.assertEqual(
            kth_unique_permutation(nums, last), sorted(nums, reverse=True))

    def test_input_is_unchanged(self):
        nums = [2, 1, 1]
        kth_unique_permutation(nums, 3)
        self.assertEqual(nums, [2, 1, 1])

    def test_rejects_bad_input(self):
        for k in (0, -1, 4, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kth_unique_permutation([1, 1, 2], k)
        with self.assertRaises(ValueError):
            kth_unique_permutation([], 2)
        for nums in BAD_LISTS:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                kth_unique_permutation(nums, 1)

def multiset_count(nums):
    """The number of distinct orderings, as a product of binomial coefficients."""
    total, size = 1, 0
    for value in sorted(set(nums)):
        size += nums.count(value)
        total *= comb(size, nums.count(value))
    return total


def place(ordering):
    """The place of ordering in lexicographic order, counted from 1."""
    earlier, rest = 0, list(ordering)
    for value in ordering:
        for smaller in {v for v in rest if v < value}:
            left = rest[:]
            left.remove(smaller)
            earlier += multiset_count(left)
        rest.remove(value)
    return earlier + 1


class AdversarialTest(unittest.TestCase):
    def test_places_on_lists_too_long_for_brute_force(self):
        rng = random.Random(1370)
        for _ in range(300):
            nums = [rng.randint(-2, 2) for _ in range(rng.randint(8, 20))]
            total = multiset_count(nums)
            self.assertEqual(count_unique_permutations(nums), total)
            k = rng.randint(1, total)
            self.assertEqual(place(kth_unique_permutation(nums, k)), k, (nums, k))
            following = next_permutation(nums)
            if following is None:
                self.assertEqual(place(nums), total)
            else:
                self.assertEqual(sorted(following), sorted(nums))
                self.assertEqual(place(following), place(nums) + 1, nums)

    def test_two_iterators_do_not_share_state(self):
        nums = [3, 1, 2]
        first, second = iter_unique_permutations(nums), iter_unique_permutations(nums)
        seen = []
        for ordering in first:
            seen.append((ordering, next(second)))
            nums.reverse()  # a later change of the input must not matter either
        self.assertEqual([a for a, _ in seen], brute_force([1, 2, 3]))
        self.assertTrue(all(a == b and a is not b for a, b in seen))


if __name__ == "__main__":
    unittest.main()
