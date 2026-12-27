"""Every window's longest non-decreasing subsequence, for small arrays."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _lnds(arr):
    best = 0

    def walk(start, last, length):
        nonlocal best
        if length > best:
            best = length
        for i in range(start, len(arr)):
            if last is None or arr[i] >= last:
                walk(i + 1, arr[i], length + 1)

    walk(0, None, 0)
    return best


def oracle_k(nums, k):
    n = len(nums)
    if n == 0:
        return 0
    best = 0
    for i in range(n):
        for j in range(i, n):
            block = nums[i:j + 1]
            if len(block) - _lnds(block) <= k:
                best = max(best, len(block))
    return best


def oracle_plain(nums):
    best = run = 0
    prev = None
    for x in nums:
        if prev is not None and x < prev:
            run = 1
        else:
            run = run + 1 if prev is not None else 1
        prev = x
        best = max(best, run)
    return best


class SubarrayDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        while checked < 500:
            nums = [rng.randint(-3, 6) for _ in range(rng.randint(0, 8))]
            if solution.longest_nondecreasing_no_change(nums) != oracle_plain(nums):
                self.fail(f"plain seed {SEED} {nums}")
            if solution.longest_with_one_change(nums) != oracle_k(nums, 1):
                self.fail(f"one change seed {SEED} {nums}")
            if solution.longest_with_one_change_o1(nums) != oracle_k(nums, 1):
                self.fail(f"o1 seed {SEED} {nums}")
            k = rng.randint(0, 2)
            if solution.longest_with_k_changes(nums, k) != oracle_k(nums, k):
                self.fail(f"k changes seed {SEED} {(nums, k)}")
            checked += 4


if __name__ == "__main__":
    unittest.main()
