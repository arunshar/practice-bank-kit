"""Tests for k017. Where any valid index is accepted, the tests check the property."""
import itertools
import random
import unittest
from collections.abc import Sequence

from solution import (
    find_all_local_maxima,
    find_first_local_maximum,
    find_flat_tops,
    find_local_maximum,
    find_local_minimum,
    local_maximum_value,
)

INF = float("inf")


def strict_maxima(nums):
    padded = [-INF, *nums, -INF]
    return [i for i in range(len(nums)) if padded[i] < padded[i + 1] > padded[i + 2]]


def loose_maxima(nums):
    padded = [-INF, *nums, -INF]
    return [i for i in range(len(nums)) if padded[i] <= padded[i + 1] >= padded[i + 2]]


def flat_tops(nums):
    """Try every pair of ends."""
    padded = [-INF, *nums, -INF]
    return [
        (a, b)
        for a in range(len(nums))
        for b in range(a, len(nums))
        if len(set(nums[a:b + 1])) == 1
        and padded[a] < nums[a]
        and padded[b + 2] < nums[b]
    ]


def negated(nums):
    return [-x for x in nums]


def random_line(rng, n, spread, ties):
    nums = []
    while len(nums) < n:
        value = rng.randint(-spread, spread)
        if ties or not nums or nums[-1] != value:
            nums.append(value)
    return nums


class Counted(Sequence):
    """A read-only sequence that computes its values and counts the reads."""

    def __init__(self, size, value_at):
        self.size, self.value_at, self.reads = size, value_at, 0

    def __len__(self):
        return self.size

    def __getitem__(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        self.reads += 1
        return self.value_at(i)


class LocalMaximumTests(unittest.TestCase):
    def test_examples(self):
        for nums, accepted in [
            ([1, 6, 4], {1}),
            ([2, 5, 9], {2}),
            ([9, 5, 2], {0}),
            ([1, 3, 2, 7, 4], {1, 3}),
            ([-8], {0}),
            ([4, 4], {0, 1}),
        ]:
            with self.subTest(nums=nums):
                self.assertIn(find_local_maximum(nums), accepted)

    def test_two_values(self):
        self.assertEqual(find_local_maximum([1, 2]), 1)
        self.assertEqual(find_local_maximum([2, 1]), 0)

    def test_single_top_at_every_position(self):
        for n in range(1, 40):
            for p in range(n):
                self.assertEqual(find_local_maximum([-abs(i - p) for i in range(n)]), p)
                self.assertEqual(find_local_minimum([abs(i - p) for i in range(n)]), p)

    def test_every_short_list(self):
        for n in range(1, 7):
            for nums in itertools.product(range(4), repeat=n):
                tied = any(a == b for a, b in zip(nums, nums[1:]))
                accepted = loose_maxima(nums) if tied else strict_maxima(nums)
                self.assertIn(find_local_maximum(nums), accepted)
                self.assertIn(find_local_minimum(negated(nums)), accepted)

    def test_random(self):
        rng = random.Random(28)
        for _ in range(3000):
            ties = rng.random() < 0.5
            nums = random_line(rng, rng.randint(1, 60), rng.choice([1, 3, 10**9]), ties)
            accepted = loose_maxima(nums) if ties else strict_maxima(nums)
            before = list(nums)
            self.assertIn(find_local_maximum(nums), accepted)
            self.assertIn(find_local_minimum(negated(nums)), accepted)
            self.assertIn(local_maximum_value(nums), {nums[i] for i in accepted})
            self.assertEqual(nums, before)

    def test_values_too_close_for_floats(self):
        big = 10**30
        self.assertEqual(find_local_maximum([big, big + 1, big]), 1)
        self.assertEqual(find_local_minimum([big, big - 1, big]), 1)

    def test_reads_few_values(self):
        n = 200_000
        for p in (0, 1, 77_777, n - 2, n - 1):
            for function, sign in ((find_local_maximum, -1), (find_local_minimum, 1)):
                line = Counted(n, lambda i: sign * abs(i - p))
                self.assertEqual(function(line), p)
                self.assertLessEqual(line.reads, 100)


class VariantExampleTests(unittest.TestCase):
    def test_value(self):
        self.assertIn(local_maximum_value([1, 3, 2, 7, 4]), {3, 7})
        self.assertEqual(local_maximum_value([-8]), -8)

    def test_minimum(self):
        self.assertEqual(find_local_minimum([9, 7, 3, 5, 8]), 2)
        self.assertEqual(find_local_minimum([1, 2]), 0)
        self.assertEqual(find_local_minimum([2, 1]), 1)

    def test_all(self):
        self.assertEqual(find_all_local_maxima([5, 1, 3, 2, 7]), [0, 2, 4])
        self.assertEqual(find_all_local_maxima([5, 1, 3, 2, 7], count_ends=False), [2])
        self.assertEqual(find_all_local_maxima([1, 4, 4, 1]), [])
        self.assertEqual(find_all_local_maxima([3]), [0])

    def test_ends_do_not_count_in_tiny_lists(self):
        for nums in ([3], [1, 2], [2, 1], [1, 2, 3]):
            self.assertEqual(find_all_local_maxima(nums, count_ends=False), [])

    def test_first(self):
        for nums, expected in [
            ([2, 2, 1, 3], 3),
            ([5, 5, 5], None),
            ([5], 0),
            ([5, 5], None),
            ([1, 1, 2], 2),
            ([2, 2, 1], None),
            ([1, 2, 2], None),
            ([1, 3, 2, 4], 1),
        ]:
            with self.subTest(nums=nums):
                self.assertEqual(find_first_local_maximum(nums), expected)

    def test_flat_tops(self):
        for nums, expected in [
            ([1, 4, 4, 1, 2], [(1, 2), (4, 4)]),
            ([5, 5, 5], [(0, 2)]),
            ([7], [(0, 0)]),
            ([1, 2, 2, 3], [(3, 3)]),
            ([3, 2, 2, 1], [(0, 0)]),
            ([3, 3, 1, 3, 3], [(0, 1), (3, 4)]),
        ]:
            with self.subTest(nums=nums):
                self.assertEqual(find_flat_tops(nums), expected)

    def test_empty_input(self):
        for function in (
            find_local_maximum,
            local_maximum_value,
            find_all_local_maxima,
            find_first_local_maximum,
            find_flat_tops,
            find_local_minimum,
        ):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function([])
        with self.assertRaises(ValueError):
            find_all_local_maxima([], count_ends=False)


class VariantBruteForceTests(unittest.TestCase):
    def check(self, nums):
        expected = strict_maxima(nums)
        inside = [i for i in expected if 0 < i < len(nums) - 1]
        self.assertEqual(find_all_local_maxima(nums), expected)
        self.assertEqual(find_all_local_maxima(nums, count_ends=False), inside)
        self.assertEqual(find_first_local_maximum(nums), expected[0] if expected else None)
        self.assertEqual(find_flat_tops(nums), flat_tops(nums))

    def test_every_short_list(self):
        for n in range(1, 8):
            for nums in itertools.product(range(3), repeat=n):
                self.check(list(nums))

    def test_random(self):
        rng = random.Random(1028)
        for _ in range(1000):
            nums = random_line(rng, rng.randint(1, 25), rng.choice([1, 3, 10**9]), True)
            before = list(nums)
            self.check(nums)
            self.assertEqual(nums, before)


class AdversarialTests(unittest.TestCase):
    def test_all_negative_and_zero_values(self):
        # Padding with 0 or -1 would drop these answers.
        self.assertEqual(find_all_local_maxima([-1, -2, -1]), [0, 2])
        self.assertEqual(find_flat_tops([0, 0, -1, 0]), [(0, 1), (3, 3)])
        self.assertEqual(find_first_local_maximum([-3, -2]), 1)
        self.assertEqual(local_maximum_value([-3, -2, -5]), -2)

    def test_first_position_never_compares_with_the_last_one(self):
        # nums[-1] is the largest value, so a wrapped read would hide index 0.
        self.assertEqual(find_all_local_maxima([5, 1, 9]), [0, 2])
        self.assertEqual(find_first_local_maximum([5, 1, 9]), 0)
        self.assertEqual(find_flat_tops([5, 5, 1, 9]), [(0, 1), (3, 3)])

    def test_last_interior_position_counts(self):
        self.assertEqual(find_all_local_maxima([1, 2, 1], count_ends=False), [1])
        self.assertEqual(find_all_local_maxima([9, 1, 2, 3, 1], count_ends=False), [3])

    def test_every_length_stays_within_the_comparison_bound(self):
        # Each comparison reads two values, and ceil(log2(n)) comparisons are enough.
        for n in range(1, 130):
            for p in range(n):
                for function, sign in ((find_local_maximum, -1), (find_local_minimum, 1)):
                    line = Counted(n, lambda i: sign * abs(i - p))
                    self.assertEqual(function(line), p)
                    self.assertLessEqual(line.reads, 2 * (n - 1).bit_length())

    def test_strict_answer_next_to_a_plateau(self):
        self.assertEqual(find_first_local_maximum([2, 3, 3, 1, 2, 1]), 4)
        self.assertEqual(find_all_local_maxima([3, 3, 4, 3, 3]), [2])
        self.assertEqual(find_flat_tops([2, 3, 3, 4, 4, 1]), [(3, 4)])

    def test_long_plateau_runs_in_linear_time(self):
        self.assertEqual(find_flat_tops([4] * 200_000), [(0, 199_999)])
        self.assertIsNone(find_first_local_maximum([4] * 200_000))


if __name__ == "__main__":
    unittest.main()
