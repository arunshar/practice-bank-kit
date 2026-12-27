import itertools
import random
import unittest
from unittest import mock

from solution import (
    dedupe,
    dedupe_bounded,
    dedupe_in_order,
    dedupe_in_order_without_helpers_large,
    dedupe_in_order_without_helpers,
    dedupe_in_place,
    dedupe_without_helpers,
)

# (input, distinct values sorted, distinct values in first-appearance order)
CASES = [
    ([4, 1, 4, 3, 1], [1, 3, 4], [4, 1, 3]),
    ([], [], []),
    ([7, 7, 7], [7], [7]),
    ([-2, 5, -2, 0], [-2, 0, 5], [-2, 5, 0]),
    ([9], [9], [9]),
    ([2, 1], [1, 2], [2, 1]),
    ([1, 2, 3, 4, 5], [1, 2, 3, 4, 5], [1, 2, 3, 4, 5]),
    ([5, 4, 3, 2, 1], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]),
    ([0, 0, 1], [0, 1], [0, 1]),
    ([1, 0, 0], [0, 1], [1, 0]),
    ([10**30, -(10**30), 10**30, -1], [-(10**30), -1, 10**30], [10**30, -(10**30), -1]),
]

ANY_ORDER = (dedupe, dedupe_without_helpers)
KEEP_ORDER = (dedupe_in_order, dedupe_in_order_without_helpers, dedupe_in_order_without_helpers_large)


def brute_in_order(nums):
    return [value for i, value in enumerate(nums) if value not in nums[:i]]


class NoHash(int):
    """An integer that no hash set or hash map can hold."""

    __hash__ = None


def banned(*args, **kwargs):
    raise AssertionError("a built-in sort was called")


class DedupeTests(unittest.TestCase):
    def check_all(self, nums, ordered):
        original = list(nums)
        for function in ANY_ORDER:
            result = function(nums)
            self.assertEqual(sorted(result), sorted(ordered), function.__name__)
        for function in KEEP_ORDER:
            self.assertEqual(function(nums), ordered, function.__name__)
        self.assertEqual(nums, original, "the input changed")
        work = list(nums)
        count = dedupe_in_place(work)
        self.assertEqual(count, len(ordered))
        self.assertEqual(sorted(work[:count]), sorted(ordered))

    def test_examples_and_edges(self):
        for nums, by_value, ordered in CASES:
            with self.subTest(nums=nums):
                self.assertEqual(sorted(ordered), by_value)
                self.check_all(list(nums), ordered)

    def test_results_are_new_lists(self):
        for function in ANY_ORDER + KEEP_ORDER:
            nums = [1, 2, 3]
            self.assertIsNot(function(nums), nums, function.__name__)

    def test_random_against_brute_force(self):
        rng = random.Random(97)
        for _ in range(1500):
            spread = rng.choice([1, 3, 10, 1000])
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 40))]
            self.check_all(nums, brute_in_order(nums))

    def test_restricted_functions_do_not_hash_or_call_sorted(self):
        values = [3, 1, 3, 2, 1, 3]
        with mock.patch("builtins.sorted", banned):
            any_order = dedupe_without_helpers([NoHash(v) for v in values])
            in_order = dedupe_in_order_without_helpers([NoHash(v) for v in values])
            work = [NoHash(v) for v in values]
            count = dedupe_in_place(work)
            rewritten = dedupe_in_order_without_helpers_large([NoHash(v) for v in values])
        self.assertEqual(sorted(any_order), [1, 2, 3])
        self.assertEqual(in_order, [3, 1, 2])
        self.assertEqual(sorted(work[:count]), [1, 2, 3])
        self.assertEqual(rewritten, [3, 1, 2])

    def test_large_distinct_input(self):
        # Quadratic work would need about 800 million comparisons here.
        nums = list(range(40000))
        random.Random(1).shuffle(nums)
        self.assertEqual(dedupe_in_order_without_helpers_large(nums), nums)
        self.assertEqual(sorted(dedupe_without_helpers(nums)), list(range(40000)))

    def test_bounded(self):
        self.assertEqual(dedupe_bounded([4, 1, 4, 0, 1], 4), [4, 1, 0])
        self.assertEqual(dedupe_bounded([], 0), [])
        self.assertEqual(dedupe_bounded([0, 0], 0), [0])
        rng = random.Random(5)
        for _ in range(300):
            limit = rng.randint(0, 8)
            nums = [rng.randint(0, limit) for _ in range(rng.randint(0, 20))]
            self.assertEqual(dedupe_bounded(nums, limit), brute_in_order(nums))

    def test_bounded_rejects_bad_input(self):
        for nums, limit in [([-1], 3), ([4], 3), ([0, -4], 3), ([], -1)]:
            with self.subTest(nums=nums, limit=limit):
                with self.assertRaises(ValueError):
                    dedupe_bounded(nums, limit)


class AdversarialTests(unittest.TestCase):
    def test_every_short_array_over_a_small_alphabet(self):
        for size in range(7):
            for combo in itertools.product((-2, -1, 0, 1), repeat=size):
                nums = list(combo)
                ordered = brute_in_order(nums)
                for function in KEEP_ORDER:
                    self.assertEqual(function(list(nums)), ordered, (function.__name__, nums))
                for function in ANY_ORDER:
                    self.assertEqual(sorted(function(list(nums))), sorted(ordered), nums)

    def test_values_that_are_multiples_of_the_length(self):
        nums = [-4, 4, 0, -4, -8, 8, 4]
        nums += [-1] * (8 - len(nums))
        for function in KEEP_ORDER:
            self.assertEqual(function(nums), [-4, 4, 0, -8, 8, -1], function.__name__)


if __name__ == "__main__":
    unittest.main()
