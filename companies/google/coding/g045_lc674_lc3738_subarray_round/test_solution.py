"""Tests for g045. Run: practicebank test g045 --target solution"""

import random
import unittest
from fractions import Fraction
from typing import List, Sequence

from solution import (
    longest_increasing_one_change_int,
    longest_increasing_one_change_real,
    longest_increasing_run,
    longest_non_decreasing_one_change,
    longest_non_decreasing_one_change_dp,
    longest_non_decreasing_run,
    longest_run_indices,
)


# ---------- brute force references ----------

def brute_run(nums: Sequence, strict: bool) -> int:
    """Check every subarray directly. O(n^3)."""
    n, best = len(nums), 0
    for i in range(n):
        for j in range(i, n):
            seg = nums[i : j + 1]
            if all((seg[k] < seg[k + 1]) if strict else (seg[k] <= seg[k + 1])
                   for k in range(len(seg) - 1)):
                best = max(best, j - i + 1)
    return best


def candidates(nums: Sequence[int], real: bool) -> List:
    """Replacement values that cover every useful choice."""
    vals = set()
    for v in nums:
        vals.update({v - 1, v, v + 1})
    vals.update({min(nums) - 100, max(nums) + 100})
    if real:
        for a in nums:
            for b in nums:
                vals.add(Fraction(a + b, 2))
    return list(vals)


def brute_one_change(nums: Sequence[int], strict: bool, real: bool = False) -> int:
    if not nums:
        return 0
    best = brute_run(nums, strict)
    cands = candidates(nums, real)
    for i in range(len(nums)):
        for v in cands:
            arr = list(nums)
            arr[i] = v
            best = max(best, brute_run(arr, strict))
    return best


class TestBase(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_increasing_run([1, 3, 5, 4, 7]), 3)
        self.assertEqual(longest_increasing_run([2, 2, 2, 2, 2]), 1)
        self.assertEqual(longest_increasing_run([1, 0, 3, 4, 5, 2, 3]), 4)

    def test_edges(self):
        self.assertEqual(longest_increasing_run([]), 0)
        self.assertEqual(longest_increasing_run([7]), 1)
        self.assertEqual(longest_increasing_run([5, 4, 3, 2, 1]), 1)
        self.assertEqual(longest_increasing_run(list(range(10_000))), 10_000)
        self.assertEqual(longest_increasing_run([-10**18, 0, 10**18]), 3)

    def test_non_decreasing_run(self):
        self.assertEqual(longest_non_decreasing_run([2, 2, 2, 2, 2]), 5)
        self.assertEqual(longest_non_decreasing_run([1, 3, 5, 4, 7]), 3)
        self.assertEqual(longest_non_decreasing_run([]), 0)

    def test_indices(self):
        self.assertEqual(longest_run_indices([1, 3, 5, 4, 7]), (0, 2))
        self.assertEqual(longest_run_indices([]), (-1, -1))
        self.assertEqual(longest_run_indices([3]), (0, 0))
        # Tie: two runs of length 2. The first one wins.
        self.assertEqual(longest_run_indices([1, 2, 0, 5]), (0, 1))
        self.assertEqual(longest_run_indices([5, 1, 2, 3]), (1, 3))


class TestOneChange(unittest.TestCase):
    def test_record_example(self):
        # From the related g013 record: change 0 to 1.
        nums = [1, 0, 3, 4, 5, 2, 3]
        self.assertEqual(longest_non_decreasing_one_change(nums), 5)
        self.assertEqual(longest_non_decreasing_one_change_dp(nums), 5)

    def test_bank_examples(self):
        self.assertEqual(longest_non_decreasing_one_change([1, 2, 3, 1, 2]), 4)
        self.assertEqual(longest_non_decreasing_one_change([2, 2, 2, 2, 2]), 5)
        self.assertEqual(longest_non_decreasing_one_change([1, 3, 5, 4, 7]), 5)
        # Strict, integer: 3 and 4 leave no integer gap, so no bridge.
        self.assertEqual(longest_increasing_one_change_int([1, 2, 3, 3, 4, 5]), 4)
        # Strict, real: 3.5 fits between 3 and 4.
        self.assertEqual(longest_increasing_one_change_real([1, 2, 3, 3, 4, 5]), 6)
        # Strict, integer bridge works when the gap is at least 2.
        self.assertEqual(longest_increasing_one_change_int([1, 2, 9, 4, 5]), 5)

    def test_edges(self):
        for f in (longest_non_decreasing_one_change, longest_non_decreasing_one_change_dp,
                  longest_increasing_one_change_int, longest_increasing_one_change_real):
            self.assertEqual(f([]), 0)
            self.assertEqual(f([4]), 1)
            self.assertEqual(f([9, 1]), 2)
            self.assertEqual(f([3, 2, 1]), 2)
        self.assertEqual(longest_increasing_one_change_int([5, 5, 5, 5]), 2)
        self.assertEqual(longest_non_decreasing_one_change([10**18, -10**18, 10**18]), 3)
        big = list(range(5000)) + [0] + list(range(5001, 10_000))
        self.assertEqual(longest_increasing_one_change_int(big), 10_000)

    def test_randomized_against_brute(self):
        rng = random.Random(45)
        for _ in range(400):
            n = rng.randint(0, 7)
            nums = [rng.randint(-3, 3) for _ in range(n)]
            self.assertEqual(longest_increasing_run(nums), brute_run(nums, True), nums)
            self.assertEqual(longest_non_decreasing_run(nums), brute_run(nums, False), nums)
            exp_nd = brute_one_change(nums, strict=False)
            self.assertEqual(longest_non_decreasing_one_change(nums), exp_nd, nums)
            self.assertEqual(longest_non_decreasing_one_change_dp(nums), exp_nd, nums)
            self.assertEqual(longest_increasing_one_change_int(nums),
                             brute_one_change(nums, strict=True), nums)
            self.assertEqual(longest_increasing_one_change_real(nums),
                             brute_one_change(nums, strict=True, real=True), nums)
            if nums:
                s, e = longest_run_indices(nums)
                self.assertEqual(e - s + 1, brute_run(nums, True))
                self.assertTrue(all(nums[k] < nums[k + 1] for k in range(s, e)))


class TestAdversarialReview(unittest.TestCase):
    def test_dp_matches_arrays_on_long_inputs(self):
        rng = random.Random(4545)
        for _ in range(300):
            n = rng.randint(0, 60)
            nums = [rng.randint(-2, 2) for _ in range(n)]
            self.assertEqual(longest_non_decreasing_one_change_dp(nums),
                             longest_non_decreasing_one_change(nums), nums)

    def test_dp_against_brute_longer(self):
        rng = random.Random(7)
        for _ in range(150):
            n = rng.randint(3, 9)
            nums = [rng.randint(-4, 4) for _ in range(n)]
            self.assertEqual(longest_non_decreasing_one_change_dp(nums),
                             brute_one_change(nums, strict=False), nums)

    def test_ties_and_decreasing(self):
        self.assertEqual(longest_run_indices([1, 2, 0, 3, 0, 6]), (0, 1))
        dec = list(range(10 ** 5, 0, -1))
        self.assertEqual(longest_increasing_run(dec), 1)
        self.assertEqual(longest_non_decreasing_one_change(dec), 2)
        self.assertEqual(longest_non_decreasing_one_change_dp(dec), 2)


if __name__ == "__main__":
    unittest.main()
