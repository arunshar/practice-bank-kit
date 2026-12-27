"""Tests for s102. Run: practicebank test s102 --target solution"""

import random
import unittest

from solution import (
    BalancedCounter,
    count_balanced_distinct,
    count_balanced_subarrays,
    count_from_chunks,
    count_more_odd_than_even,
    count_with_difference,
    list_balanced_subarrays,
    longest_balanced_subarray,
)

MIXED = [2, 4, 1, 3, 6]


def brute_runs(nums):
    """List (start, end, odd - even) for every subarray, from the definition."""
    runs = []
    for end in range(len(nums)):
        for start in range(end + 1):
            part = nums[start : end + 1]
            odd = sum(1 for v in part if abs(v) % 2 == 1)
            runs.append((start, end, odd - (len(part) - odd)))
    return runs


def brute_distinct(nums):
    total = 0
    for start, end, _ in brute_runs(nums):
        values = set(nums[start : end + 1])
        odd = sum(1 for v in values if abs(v) % 2 == 1)
        total += 2 * odd == len(values)
    return total


def stream_total(nums):
    counter = BalancedCounter()
    for value in nums:
        counter.add(value)
    return counter.total


class Examples(unittest.TestCase):
    def test_base_examples(self):
        cases = [
            ([1, 2, 3, 4], 4),
            (MIXED, 4),
            ([5, 5, 2, 2], 2),
            ([-3, 0], 1),
            ([2, 4, 6], 0),
            ([7], 0),
            ([], 0),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(count_balanced_subarrays(nums), expected)

    def test_variant_examples(self):
        self.assertEqual(longest_balanced_subarray(MIXED), 4)
        self.assertEqual(
            list_balanced_subarrays(MIXED), [(1, 2), (0, 3), (1, 4), (3, 4)]
        )
        self.assertEqual(count_with_difference(MIXED, 1), 4)
        self.assertEqual(count_more_odd_than_even(MIXED), 5)
        self.assertEqual(count_balanced_distinct([2, 2, 3]), 2)
        self.assertEqual(count_balanced_subarrays([2, 2, 3]), 1)

    def test_stream(self):
        counter = BalancedCounter()
        self.assertEqual(counter.total, 0)
        self.assertEqual([counter.add(v) for v in MIXED], [0, 0, 1, 1, 2])
        self.assertEqual(counter.total, 4)

    def test_chunks(self):
        self.assertEqual(count_from_chunks([[2, 4], [], [1], [3, 6]]), 4)
        self.assertEqual(count_from_chunks([]), 0)
        self.assertEqual(count_from_chunks([[], []]), 0)


class EdgeCases(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(longest_balanced_subarray([]), 0)
        self.assertEqual(list_balanced_subarrays([]), [])
        self.assertEqual(count_with_difference([], 0), 0)
        self.assertEqual(count_more_odd_than_even([]), 0)
        self.assertEqual(count_balanced_distinct([]), 0)

    def test_one_parity_only(self):
        for nums, more_odd in (([1, 3, 5], 6), ([0, 2, 4], 0)):
            self.assertEqual(count_balanced_subarrays(nums), 0)
            self.assertEqual(longest_balanced_subarray(nums), 0)
            self.assertEqual(list_balanced_subarrays(nums), [])
            self.assertEqual(count_more_odd_than_even(nums), more_odd)

    def test_difference_is_odd_minus_even(self):
        self.assertEqual(count_with_difference([1, 3], 2), 1)
        self.assertEqual(count_with_difference([1, 3], -2), 0)
        self.assertEqual(count_with_difference([2, 4], -2), 1)
        self.assertEqual(count_with_difference([2, 4], 99), 0)

    def test_negative_and_huge_values(self):
        self.assertEqual(count_balanced_subarrays([-1, -2, -3]), 2)
        self.assertEqual(count_balanced_subarrays([10**30, 10**30 + 1]), 1)

    def test_extreme_prefix_balances(self):
        # The running balance reaches +n or -n at the last element.
        for value, sign in ((1, 1), (2, -1)):
            for n in (1, 2, 5):
                with self.subTest(value=value, n=n):
                    nums = [value] * n
                    self.assertEqual(count_balanced_subarrays(nums), 0)
                    self.assertEqual(count_with_difference(nums, sign * n), 1)
                    self.assertEqual(
                        count_more_odd_than_even(nums), n * (n + 1) // 2 * (sign > 0)
                    )

    def test_zeros_with_negative_odd_values(self):
        nums = [0, 0, -1, -1, 0]
        self.assertEqual(
            list_balanced_subarrays(nums), [(1, 2), (0, 3), (1, 4), (3, 4)]
        )
        self.assertEqual(count_balanced_subarrays(nums), 4)
        # All 15 subarrays count, except 4 with only zeros and 3 with only -1.
        self.assertEqual(count_balanced_distinct(nums), 8)

    def test_chunk_borders_do_not_matter(self):
        nums = [2, 2, 1, 1, 1, 2]
        want = count_balanced_subarrays(nums)
        self.assertEqual(count_from_chunks([[v] for v in nums]), want)
        self.assertEqual(count_from_chunks([[], nums, []]), want)

    def test_bad_types(self):
        calls = [
            count_balanced_subarrays,
            longest_balanced_subarray,
            list_balanced_subarrays,
            count_more_odd_than_even,
            count_balanced_distinct,
            stream_total,
            lambda nums: count_with_difference(nums, 0),
            lambda nums: count_from_chunks([nums]),
        ]
        for call in calls:
            for bad in (1.0, "1", None, True):
                with self.subTest(bad=bad), self.assertRaises(TypeError):
                    call([2, bad])
        for bad in (0.0, "0", False):
            with self.assertRaises(TypeError):
                count_with_difference([1, 2], bad)

    def test_input_is_unchanged(self):
        nums = list(MIXED)
        count_balanced_subarrays(nums)
        list_balanced_subarrays(nums)
        count_balanced_distinct(nums)
        self.assertEqual(nums, MIXED)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(102)
        for _ in range(500):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 14))]
            runs = brute_runs(nums)
            pairs = [(s, e) for s, e, d in runs if d == 0]
            with self.subTest(nums=nums):
                self.assertEqual(count_balanced_subarrays(nums), len(pairs))
                self.assertEqual(list_balanced_subarrays(nums), pairs)
                self.assertEqual(
                    longest_balanced_subarray(nums),
                    max((e - s + 1 for s, e in pairs), default=0),
                )
                self.assertEqual(
                    count_more_odd_than_even(nums), sum(d > 0 for _, _, d in runs)
                )
                for k in range(-4, 5):
                    self.assertEqual(
                        count_with_difference(nums, k), sum(d == k for _, _, d in runs)
                    )
                self.assertEqual(count_balanced_distinct(nums), brute_distinct(nums))
                self.assertEqual(stream_total(nums), len(pairs))
                a, b = sorted(rng.randint(0, len(nums)) for _ in range(2))
                self.assertEqual(
                    count_from_chunks([nums[:a], nums[a:b], nums[b:]]), len(pairs)
                )

    def test_large_inputs(self):
        n = 200_000
        # In an alternating list, a subarray is balanced when its length is even.
        self.assertEqual(count_balanced_subarrays(list(range(n))), n * n // 4)
        self.assertEqual(count_balanced_subarrays([2] * n), 0)
        self.assertEqual(count_more_odd_than_even([1] * n), n * (n + 1) // 2)
        half = [1] * (n // 2) + [2] * (n // 2)
        self.assertEqual(count_balanced_subarrays(half), n // 2)
        self.assertEqual(longest_balanced_subarray(half), n)


if __name__ == "__main__":
    unittest.main()
