import random
import unittest
from itertools import combinations

from solution import (
    choose_values_to_halve,
    min_values_to_halve,
    min_values_to_halve_linear,
    min_values_to_remove,
)

EXAMPLES = [
    ([4, 9, 4, 1, 4, 9, 4, 1], 1),
    ([1, 1, 2, 2, 3, 3, 4, 5], 2),
    ([1, 1, 1, 2, 3, 4, 5], 2),
    ([7, 7, 7], 1),
    ([1, 2, 3, 4, 5, 6], 3),
]

EDGES = [
    ([], 0),
    ([5], 1),
    ([5, 5], 1),
    ([5, 6], 1),
    ([1, 2, 3], 2),
    ([1, 2, 3, 4, 5], 3),
    ([-1, -1, 0, 0, 2, 3], 2),
    ([0, 0, 0, -3, -2], 1),
    # Two values share the top count, and only one of them is needed.
    ([1, 1, 1, 2, 2, 2], 1),
    # Two values with 3 copies delete 6 of 13, so a third value is needed.
    ([1] * 3 + [2] * 3 + [3] * 3 + [4] * 2 + [5] * 2, 3),
    # The counts are 4, 3, 2 and 1, and 4 is one short of half.
    ([0] * 4 + [-1] * 3 + [10**30] * 2 + [-(10**30)], 2),
    # The search must pass a gap between counts 5 and 1.
    ([1] * 5 + list(range(10, 18)), 3),
]


def brute_force(nums, target):
    """Try every subset of the distinct values, smallest subsets first."""
    distinct = sorted(set(nums))
    for size in range(len(distinct) + 1):
        for chosen in combinations(distinct, size):
            if sum(x in chosen for x in nums) >= target:
                return size
    raise AssertionError("removing every value must reach the target")


def random_arrays(seed, rounds):
    rng = random.Random(seed)
    for _ in range(rounds):
        top = rng.randint(1, 8)
        yield [rng.randint(-2, top - 2) for _ in range(rng.randint(0, 13))]


class HalveTests(unittest.TestCase):
    functions = (min_values_to_halve, min_values_to_halve_linear)

    def test_examples(self):
        for function in self.functions:
            for nums, expected in EXAMPLES:
                with self.subTest(function=function.__name__, nums=nums):
                    self.assertEqual(function(nums), expected)

    def test_edges(self):
        for function in self.functions:
            for nums, expected in EDGES:
                with self.subTest(function=function.__name__, nums=nums):
                    self.assertEqual(function(nums), expected)

    def test_random_against_brute_force(self):
        for nums in random_arrays(38, 600):
            expected = brute_force(nums, (len(nums) + 1) // 2)
            for function in self.functions:
                with self.subTest(function=function.__name__, nums=nums):
                    self.assertEqual(function(nums), expected)

    def test_large_inputs(self):
        n = 100_000
        for function in self.functions:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(list(range(n))), n // 2)
                self.assertEqual(function([3] * n), 1)
                self.assertEqual(function([i % 1000 for i in range(n)]), 500)

    def test_input_is_not_changed(self):
        for function in self.functions + (choose_values_to_halve,):
            nums = [3, 1, 3, 2]
            function(nums)
            self.assertEqual(nums, [3, 1, 3, 2])


class ChooseValuesTests(unittest.TestCase):
    def check(self, nums, expected_size):
        chosen = choose_values_to_halve(nums)
        self.assertIsInstance(chosen, list)
        self.assertEqual(len(chosen), expected_size)
        self.assertEqual(len(set(chosen)), len(chosen))
        self.assertLessEqual(set(chosen), set(nums))
        removed = sum(x in chosen for x in nums)
        self.assertGreaterEqual(2 * removed, len(nums))

    def test_examples_and_edges(self):
        for nums, expected in EXAMPLES + EDGES:
            with self.subTest(nums=nums):
                self.check(nums, expected)

    def test_single_valid_answer(self):
        self.assertEqual(choose_values_to_halve([4, 9, 4, 1, 4, 9, 4, 1]), [4])
        self.assertEqual(choose_values_to_halve([]), [])

    def test_random(self):
        for nums in random_arrays(39, 300):
            with self.subTest(nums=nums):
                self.check(nums, brute_force(nums, (len(nums) + 1) // 2))


class TargetTests(unittest.TestCase):
    def test_half_rounded_down_differs_on_odd_length(self):
        nums = [1, 1, 1, 2, 3, 4, 5]
        self.assertEqual(min_values_to_remove(nums, 3), 1)
        self.assertEqual(min_values_to_remove(nums, 4), 2)

    def test_boundaries(self):
        nums = [8, 8, 9]
        self.assertEqual(min_values_to_remove(nums, 0), 0)
        self.assertEqual(min_values_to_remove(nums, 3), 2)
        self.assertEqual(min_values_to_remove([], 0), 0)

    def test_bad_target(self):
        for nums, target in (([8, 8, 9], -1), ([8, 8, 9], 4), ([], 1)):
            with self.subTest(nums=nums, target=target):
                with self.assertRaises(ValueError):
                    min_values_to_remove(nums, target)

    def test_random_every_target(self):
        for nums in random_arrays(40, 80):
            for target in range(len(nums) + 1):
                with self.subTest(nums=nums, target=target):
                    self.assertEqual(
                        min_values_to_remove(nums, target),
                        brute_force(nums, target),
                    )


if __name__ == "__main__":
    unittest.main()
