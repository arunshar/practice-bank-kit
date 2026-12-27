"""Tests for m063. Brute-force checks use a plain left-to-right scan."""
import itertools
import random
import unittest
from collections.abc import Sequence

from solution import (
    contains_rotated,
    find_rotation,
    search_from_start,
    search_rotated,
    search_sorted,
)


def scan(nums, target):
    for i, value in enumerate(nums):
        if value == target:
            return i
    return -1


def rotate(values, k):
    return values[k:] + values[:k]


class CountingList(Sequence):
    """A read-only list that counts reads and refuses slices and bad indices."""

    def __init__(self, values):
        self.values = values
        self.reads = 0

    def __len__(self):
        return len(self.values)

    def __getitem__(self, i):
        if not isinstance(i, int):
            raise TypeError("only single positions may be read")
        if not 0 <= i < len(self.values):
            raise IndexError(i)
        self.reads += 1
        return self.values[i]


class SearchRotatedTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([15, 18, 2, 3, 6, 12], 3, 3),
            ([15, 18, 2, 3, 6, 12], 18, 1),
            ([15, 18, 2, 3, 6, 12], 7, -1),
            ([1, 4, 9], 9, 2),
            ([3, 1], 1, 1),
            ([5], 5, 0),
            ([], 5, -1),
        ]
        for nums, target, expected in cases:
            with self.subTest(nums=nums, target=target):
                self.assertEqual(search_rotated(nums, target), expected)

    def test_every_rotation_and_target_up_to_nine_values(self):
        # Even values, so the odd targets fall in every gap and outside both ends.
        for n in range(10):
            base = [2 * i - 6 for i in range(n)]
            for k in range(max(n, 1)):
                nums = rotate(base, k)
                for target in range(-8, 2 * n - 4):
                    with self.subTest(nums=nums, target=target):
                        self.assertEqual(search_rotated(nums, target), scan(nums, target))

    def test_random_against_scan(self):
        rng = random.Random(63)
        for _ in range(2000):
            n = rng.randint(1, 60)
            base = sorted(rng.sample(range(-100, 100), n))
            nums = rotate(base, rng.randrange(n))
            target = rng.choice(nums) if rng.random() < 0.5 else rng.randint(-110, 110)
            self.assertEqual(search_rotated(nums, target), scan(nums, target))

    def test_input_is_unchanged(self):
        nums = [4, 5, 1, 2]
        search_rotated(nums, 2)
        self.assertEqual(nums, [4, 5, 1, 2])


class SearchSortedTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ([2, 4, 4, 4, 7], 4, 1),
            ([2, 4, 4, 4, 7], 5, -1),
            ([2, 4, 4, 4, 7], 1, -1),
            ([2, 4, 4, 4, 7], 8, -1),
            ([2, 4, 4, 4, 7], 7, 4),
            ([3, 3, 3], 3, 0),
            ([], 3, -1),
        ]
        for nums, target, expected in cases:
            with self.subTest(nums=nums, target=target):
                self.assertEqual(search_sorted(nums, target), expected)

    def test_random_against_scan(self):
        rng = random.Random(64)
        for _ in range(2000):
            nums = sorted(rng.randint(-8, 8) for _ in range(rng.randint(0, 25)))
            target = rng.randint(-10, 10)
            self.assertEqual(search_sorted(nums, target), scan(nums, target))


class FindRotationTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_rotation([15, 18, 2, 3, 6, 12]), 2)
        self.assertEqual(find_rotation([1, 4, 9]), 0)
        self.assertEqual(find_rotation([7]), 0)

    def test_every_rotation(self):
        for n in range(1, 40):
            for k in range(n):
                nums = rotate(list(range(n)), k)
                self.assertEqual(find_rotation(nums), nums.index(0))

    def test_empty_list_is_rejected(self):
        with self.assertRaises(ValueError):
            find_rotation([])


class SearchFromStartTest(unittest.TestCase):
    def test_every_rotation_and_target(self):
        for n in range(1, 10):
            base = [2 * i for i in range(n)]
            for k in range(n):
                nums = rotate(base, k)
                for target in range(-1, 2 * n + 1):
                    with self.subTest(nums=nums, target=target):
                        self.assertEqual(
                            search_from_start(nums, nums.index(0), target),
                            scan(nums, target),
                        )

    def test_empty_list(self):
        self.assertEqual(search_from_start([], 0, 4), -1)

    def test_bad_start_is_rejected(self):
        for nums, start in [([3, 1, 2], -1), ([3, 1, 2], 3), ([], 1), ([], -1)]:
            with self.subTest(nums=nums, start=start):
                with self.assertRaises(ValueError):
                    search_from_start(nums, start, 1)


class ContainsRotatedTest(unittest.TestCase):
    def test_examples_and_edges(self):
        self.assertIs(contains_rotated([1, 1, 1, 0, 1], 0), True)
        self.assertIs(contains_rotated([1, 1, 1, 0, 1], 2), False)
        self.assertIs(contains_rotated([], 1), False)
        self.assertIs(contains_rotated([2, 2], 2), True)

    def test_every_small_list(self):
        for n in range(1, 8):
            for base in itertools.combinations_with_replacement([0, 2, 4], n):
                for k in range(n):
                    nums = rotate(list(base), k)
                    for target in range(-1, 6):
                        with self.subTest(nums=nums, target=target):
                            self.assertIs(contains_rotated(nums, target), target in nums)

    def test_random_against_scan(self):
        rng = random.Random(65)
        for _ in range(2000):
            n = rng.randint(1, 30)
            base = sorted(rng.randint(0, 9) for _ in range(n))
            nums = rotate(base, rng.randrange(n))
            target = rng.randint(-1, 10)
            self.assertIs(contains_rotated(nums, target), target in nums)


class ReadCountTest(unittest.TestCase):
    """The stated time target means that few positions are read."""

    N = 100_000
    LIMIT = 120  # about 7 reads for each of the 17 halvings of N

    def check(self, call):
        for k in (0, 1, 37_123, self.N - 1):
            values = rotate(list(range(self.N)), k)
            for target in (-1, 0, 50_000, self.N - 1, self.N):
                nums = CountingList(values)
                call(nums, values, target)
                self.assertLessEqual(nums.reads, self.LIMIT)

    def test_search_rotated(self):
        self.check(lambda nums, values, target: self.assertEqual(
            search_rotated(nums, target), scan(values, target)))

    def test_find_rotation(self):
        self.check(lambda nums, values, target: self.assertEqual(
            find_rotation(nums), values.index(0)))

    def test_search_from_start(self):
        self.check(lambda nums, values, target: self.assertEqual(
            search_from_start(nums, values.index(0), target), scan(values, target)))

    def test_search_sorted_with_all_values_equal(self):
        nums = CountingList([5] * self.N)
        self.assertEqual(search_sorted(nums, 5), 0)
        self.assertLessEqual(nums.reads, self.LIMIT)


class AdversarialTest(unittest.TestCase):
    def test_contains_rotated_reads_little_when_values_are_distinct(self):
        n = 100_000
        for k in (0, 1, 37_123, n - 1):
            values = rotate(list(range(n)), k)
            for target in (-1, 0, 50_000, n - 1, n):
                nums = CountingList(values)
                self.assertIs(contains_rotated(nums, target), 0 <= target < n)
                self.assertLessEqual(nums.reads, 160)

    def test_one_odd_value_at_every_position(self):
        # The odd value is the smallest or the largest, so both are rotations.
        for odd in (0, 2):
            for n in range(1, 40):
                for place in range(n):
                    nums = [1] * n
                    nums[place] = odd
                    self.assertIs(contains_rotated(nums, odd), True)
                    self.assertIs(contains_rotated(nums, 1), n > 1)
                    self.assertIs(contains_rotated(nums, 2 - odd), False)

    def test_target_at_both_sides_of_the_drop_and_at_both_ends(self):
        for n in range(2, 60):
            for k in range(1, n):
                nums = rotate([v - n // 2 for v in range(n)], k)
                for index in (0, n - k - 1, n - k, n - 1):
                    self.assertEqual(search_rotated(nums, nums[index]), index)


if __name__ == "__main__":
    unittest.main()
