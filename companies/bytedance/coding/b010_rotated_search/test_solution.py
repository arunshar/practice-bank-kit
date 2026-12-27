"""Tests for b010. Run with: practicebank test b010 --target solution"""
import itertools
import random
import unittest

from solution import (
    find_rotation_start,
    first_index_with_duplicates,
    search_rotated,
    search_rotated_two_step,
    search_rotated_with_duplicates,
)


def rotate(values, k):
    """Move the first k values of the list to its back."""
    return values[k:] + values[:k]


def brute_indices(nums, target):
    """Return every index that holds target, found by a full scan."""
    return [i for i, value in enumerate(nums) if value == target]


def brute_rotation_start(nums):
    """Return the index of the only drop, or 0, found by a full scan."""
    for i in range(1, len(nums)):
        if nums[i - 1] > nums[i]:
            return i
    return 0


class CountingList:
    """A read-only sequence that counts how many elements are read."""

    def __init__(self, values):
        self._values = values
        self.reads = 0

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        if not isinstance(index, int) or not 0 <= index < len(self._values):
            raise AssertionError(f"index {index!r} is outside the list")
        self.reads += 1
        return self._values[index]


DISTINCT_SEARCHES = (search_rotated, search_rotated_two_step)
# These must also be correct when every value is distinct.
ALL_SEARCHES = DISTINCT_SEARCHES + (
    search_rotated_with_duplicates,
    first_index_with_duplicates,
)


class TestDistinct(unittest.TestCase):
    def check(self, nums, target, expected):
        for search in ALL_SEARCHES:
            with self.subTest(search=search.__name__, nums=nums, target=target):
                self.assertEqual(search(nums, target), expected)

    def test_source_examples(self):
        self.check([4, 5, 6, 7, 0, 1, 2], 0, 4)
        self.check([4, 5, 6, 7, 0, 1, 2], 3, -1)

    def test_empty(self):
        self.check([], 5, -1)

    def test_one_element(self):
        self.check([1], 1, 0)
        self.check([1], 0, -1)
        self.check([1], 2, -1)

    def test_two_elements(self):
        self.check([3, 1], 1, 1)
        self.check([3, 1], 3, 0)
        self.check([3, 1], 2, -1)
        self.check([1, 3], 1, 0)
        self.check([1, 3], 3, 1)

    def test_no_rotation(self):
        self.check([1, 2, 3, 4, 5], 4, 3)
        self.check([1, 2, 3, 4, 5], 1, 0)
        self.check([1, 2, 3, 4, 5], 5, 4)

    def test_pivot_at_either_end(self):
        self.check([5, 1, 2, 3, 4], 5, 0)
        self.check([5, 1, 2, 3, 4], 1, 1)
        self.check([2, 3, 4, 5, 1], 1, 4)
        self.check([2, 3, 4, 5, 1], 5, 3)

    def test_target_outside_the_value_range(self):
        self.check([4, 5, 6, 7, 0, 1, 2], -100, -1)
        self.check([4, 5, 6, 7, 0, 1, 2], 100, -1)

    def test_negative_and_large_values(self):
        nums = [10**18, -(10**18), -7, 0, 3]
        for index, value in enumerate(nums):
            self.check(nums, value, index)
        self.check(nums, -8, -1)

    def test_every_rotation_and_target_up_to_length_9(self):
        for n in range(10):
            base = [2 * i for i in range(n)]
            for k in range(max(n, 1)):
                nums = rotate(base, k)
                for target in range(-1, 2 * n + 1):
                    found = brute_indices(nums, target)
                    self.check(nums, target, found[0] if found else -1)

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(1500):
            n = rng.randint(1, 40)
            nums = rotate(sorted(rng.sample(range(-60, 60), n)), rng.randrange(n))
            target = rng.randint(-62, 62)
            found = brute_indices(nums, target)
            self.check(nums, target, found[0] if found else -1)

    def test_reads_grow_with_log_n(self):
        n = 1 << 16
        base = list(range(0, 2 * n, 2))
        for search in ALL_SEARCHES:
            for k in (0, 1, n // 3, n // 2, n - 1):
                nums = rotate(base, k)
                for target in (nums[0], nums[-1], nums[n // 5], 0, 1, -1, 2 * n):
                    counted = CountingList(nums)
                    search(counted, target)
                    # A few reads per halving step. A linear scan would need far more.
                    self.assertLessEqual(counted.reads, 8 * 18, search.__name__)

    def test_input_is_not_changed(self):
        for search in ALL_SEARCHES:
            nums = [4, 5, 6, 7, 0, 1, 2]
            search(nums, 1)
            self.assertEqual(nums, [4, 5, 6, 7, 0, 1, 2])


class TestDuplicates(unittest.TestCase):
    def check(self, nums, target):
        found = brute_indices(nums, target)
        any_index = search_rotated_with_duplicates(nums, target)
        first = first_index_with_duplicates(nums, target)
        with self.subTest(nums=nums, target=target):
            if found:
                self.assertIn(any_index, found)
                self.assertEqual(first, found[0])
            else:
                self.assertEqual(any_index, -1)
                self.assertEqual(first, -1)

    def test_examples(self):
        self.assertIn(search_rotated_with_duplicates([2, 5, 6, 0, 0, 1, 2], 0), (3, 4))
        self.assertEqual(search_rotated_with_duplicates([2, 5, 6, 0, 0, 1, 2], 3), -1)
        self.assertEqual(search_rotated_with_duplicates([1, 0, 1, 1, 1], 0), 1)
        self.assertEqual(search_rotated_with_duplicates([1, 1, 1, 0, 1], 0), 3)

    def test_first_index_examples(self):
        self.assertEqual(first_index_with_duplicates([1, 1, 3, 1], 1), 0)
        self.assertEqual(first_index_with_duplicates([2, 5, 6, 0, 0, 1, 2], 2), 0)
        self.assertEqual(first_index_with_duplicates([2, 5, 6, 0, 0, 1, 2], 0), 3)
        self.assertEqual(first_index_with_duplicates([3, 1, 1], 1), 1)

    def test_all_equal(self):
        for n in range(1, 8):
            self.check([1] * n, 1)
            self.check([1] * n, 0)
            self.check([1] * n, 2)

    def test_one_low_value_at_every_position(self):
        for n in range(1, 12):
            for i in range(n):
                nums = [1] * n
                nums[i] = 0
                self.check(nums, 0)
                self.check(nums, 1)
                self.check(nums, 2)

    def test_every_small_list(self):
        for n in range(8):
            for base in itertools.combinations_with_replacement((0, 2, 4), n):
                for k in range(max(n, 1)):
                    for target in range(-1, 6):
                        self.check(rotate(list(base), k), target)

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(3000):
            n = rng.randint(1, 30)
            top = rng.choice((1, 3, 10))
            base = sorted(rng.randint(0, top) for _ in range(n))
            self.check(rotate(base, rng.randrange(n)), rng.randint(-1, top + 1))


class TestRotationStart(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_rotation_start([4, 5, 6, 7, 0, 1, 2]), 4)
        self.assertEqual(find_rotation_start([1, 2, 3]), 0)
        self.assertEqual(find_rotation_start([1, 1, 3, 1]), 3)

    def test_no_drop_returns_zero(self):
        for nums in ([], [7], [7, 7], [7, 7, 7, 7], [1, 1, 2, 2]):
            with self.subTest(nums=nums):
                self.assertEqual(find_rotation_start(nums), 0)

    def test_every_small_list(self):
        for n in range(8):
            for base in itertools.combinations_with_replacement((0, 1, 2), n):
                for k in range(max(n, 1)):
                    nums = rotate(list(base), k)
                    with self.subTest(nums=nums):
                        self.assertEqual(find_rotation_start(nums), brute_rotation_start(nums))


class TestAdversarial(unittest.TestCase):
    """Cases added in the adversarial review."""

    def test_no_read_outside_the_list(self):
        # A negative index is legal in Python and would hide a boundary bug.
        for n in range(7):
            for base in itertools.combinations_with_replacement((0, 2), n):
                for k in range(max(n, 1)):
                    nums = CountingList(rotate(list(base), k))
                    find_rotation_start(nums)
                    for target in range(-1, 4):
                        search_rotated_with_duplicates(nums, target)
                        first_index_with_duplicates(nums, target)

    def test_target_run_wraps_around_both_ends(self):
        nums = [1] * 5 + [3] + [1] * 4
        self.assertEqual(first_index_with_duplicates(nums, 1), 0)
        self.assertEqual(find_rotation_start(nums), 6)
        self.assertEqual(search_rotated_with_duplicates(nums, 3), 5)
        self.assertEqual(search_rotated_with_duplicates(nums, 2), -1)

    def test_worst_case_with_duplicates_is_linear(self):
        n = 50_000
        nums = CountingList([1] * n)
        self.assertEqual(search_rotated_with_duplicates(nums, 0), -1)
        self.assertGreaterEqual(nums.reads, n)  # The lower bound in solution.md needs this.
        self.assertLessEqual(nums.reads, 6 * n)
        low = [1] * n
        low[n - 2] = 0
        self.assertEqual(search_rotated_with_duplicates(low, 0), n - 2)
        self.assertEqual(first_index_with_duplicates(low, 0), n - 2)

    def test_distinct_version_can_miss_a_repeated_value(self):
        # This is the pitfall in solution.md that explains why variant 1 exists.
        self.assertEqual(search_rotated([1, 0, 1, 1, 1], 0), -1)


if __name__ == "__main__":
    unittest.main()
