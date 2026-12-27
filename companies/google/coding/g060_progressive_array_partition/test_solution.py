"""Tests for g060. Run with: practicebank test g060 --target solution"""

from __future__ import annotations

import random
import unittest
from collections import Counter
from functools import lru_cache
from itertools import combinations
from typing import List, Tuple

from solution import (
    can_split_equal_straights_any_length,
    can_split_into_straights,
    can_split_min_length,
    has_unique_group_sizes,
    min_deletions_for_unique_sizes,
    split_into_straights,
)


# ---------------------------------------------------------------------------
# Brute forces, written independently of solution.py.
# ---------------------------------------------------------------------------
def brute_unique(nums: List[int]) -> bool:
    sizes = [nums.count(v) for v in set(nums)]
    return len(sizes) == len(set(sizes))


def _key(c: Counter) -> Tuple[Tuple[int, int], ...]:
    return tuple(sorted((v, n) for v, n in c.items() if n > 0))


def brute_straights(nums: List[int], k: int) -> bool:
    """Try every straight that could contain the smallest value, recursively."""

    @lru_cache(maxsize=None)
    def go(state: Tuple[Tuple[int, int], ...]) -> bool:
        if not state:
            return True
        c = Counter(dict(state))
        lo = min(c)
        # Any straight covering lo must start at lo (nothing smaller is left),
        # but we still try every start s with s <= lo <= s+k-1 to stay naive.
        for s in range(lo - k + 1, lo + 1):
            run = range(s, s + k)
            if all(c[v] > 0 for v in run):
                d = c.copy()
                for v in run:
                    d[v] -= 1
                if go(_key(d)):
                    return True
        return False

    return go(_key(Counter(nums)))


def brute_any_length(nums: List[int]) -> bool:
    n = len(nums)
    if n == 0:
        return True
    return any(n % L == 0 and brute_straights(nums, L) for L in range(2, n + 1))


def brute_min_length(nums: List[int], m: int) -> bool:
    """Try every straight [lo, lo+len) with len >= m starting at the smallest value."""

    @lru_cache(maxsize=None)
    def go(state: Tuple[Tuple[int, int], ...]) -> bool:
        if not state:
            return True
        c = Counter(dict(state))
        lo = min(c)
        length = 0
        d = c.copy()
        while d[lo + length] > 0:
            d[lo + length] -= 1
            length += 1
            if length >= m and go(_key(d)):
                return True
        return False

    return go(_key(Counter(nums)))


def brute_min_deletions(nums: List[int]) -> int:
    sizes = list(Counter(nums).values())
    best = sum(sizes)

    def rec(i: int, used: frozenset, cost: int) -> None:
        nonlocal best
        if cost >= best:
            return
        if i == len(sizes):
            best = cost
            return
        for keep in range(sizes[i], -1, -1):
            if keep == 0 or keep not in used:
                rec(i + 1, used | ({keep} if keep else set()), cost + sizes[i] - keep)

    rec(0, frozenset(), 0)
    return best


def is_valid_split(nums: List[int], groups: List[List[int]], k: int) -> bool:
    if Counter(v for g in groups for v in g) != Counter(nums):
        return False
    return all(len(g) == k and all(g[i + 1] == g[i] + 1 for i in range(k - 1)) for g in groups)


# ---------------------------------------------------------------------------
# Stage 1
# ---------------------------------------------------------------------------
class TestStage1(unittest.TestCase):
    def test_reported_examples(self) -> None:
        self.assertTrue(has_unique_group_sizes([1, 2, 3, 4, 2, 3, 3, 4, 4, 4]))
        self.assertFalse(has_unique_group_sizes([1, 2, 3]))

    def test_edges(self) -> None:
        self.assertTrue(has_unique_group_sizes([]))
        self.assertTrue(has_unique_group_sizes([7]))
        self.assertTrue(has_unique_group_sizes([5, 5, 5, 5]))
        self.assertFalse(has_unique_group_sizes([1, 1, 2, 2]))  # tie
        self.assertTrue(has_unique_group_sizes([10**18, -10**18, -10**18]))

    def test_order_does_not_matter(self) -> None:
        self.assertTrue(has_unique_group_sizes([4, 4, 3, 4, 3, 2, 4, 3, 2, 1]))

    def test_min_deletions(self) -> None:
        self.assertEqual(min_deletions_for_unique_sizes([]), 0)
        self.assertEqual(min_deletions_for_unique_sizes([1, 2, 3]), 2)
        self.assertEqual(min_deletions_for_unique_sizes([1, 2, 3, 4, 2, 3, 3, 4, 4, 4]), 0)
        self.assertEqual(min_deletions_for_unique_sizes([1, 1, 2, 2, 3, 3]), 3)

    def test_random_vs_brute(self) -> None:
        rng = random.Random(60)
        for _ in range(400):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
            self.assertEqual(has_unique_group_sizes(nums), brute_unique(nums), nums)
            self.assertEqual(min_deletions_for_unique_sizes(nums), brute_min_deletions(nums), nums)


# ---------------------------------------------------------------------------
# Stage 2
# ---------------------------------------------------------------------------
class TestStage2GivenK(unittest.TestCase):
    POS = [1, 2, 2, 3, 3, 4, 4, 5, 5, 6]
    NEG = [4, 5, 6, 7, 7, 8, 9]

    def test_reported_examples(self) -> None:
        for k in (2, 5):
            self.assertTrue(can_split_into_straights(self.POS, k))
            self.assertFalse(can_split_into_straights(self.NEG, k))

    def test_edges(self) -> None:
        self.assertTrue(can_split_into_straights([], 3))
        self.assertTrue(can_split_into_straights([9], 1))
        self.assertFalse(can_split_into_straights([9], 2))
        self.assertTrue(can_split_into_straights(self.NEG, 1))  # k = 1 accepts anything
        self.assertFalse(can_split_into_straights([1, 1, 2, 2, 3], 3))
        self.assertTrue(can_split_into_straights([1, 2, 4, 5], 2))
        self.assertFalse(can_split_into_straights([1, 3], 2))
        big = 10**12
        self.assertTrue(can_split_into_straights([big, big + 1, -big, -big + 1], 2))
        with self.assertRaises(ValueError):
            can_split_into_straights([1], 0)

    def test_groups_returned(self) -> None:
        groups = split_into_straights(self.POS, 5)
        self.assertEqual(groups, [[1, 2, 3, 4, 5], [2, 3, 4, 5, 6]])
        self.assertEqual(split_into_straights(self.NEG, 2), [])
        self.assertEqual(split_into_straights([], 2), [])

    def test_random_vs_brute(self) -> None:
        rng = random.Random(2026)
        for _ in range(500):
            nums = [rng.randint(0, 6) for _ in range(rng.randint(0, 10))]
            k = rng.randint(1, 4)
            expected = brute_straights(nums, k)
            self.assertEqual(can_split_into_straights(nums, k), expected, (nums, k))
            groups = split_into_straights(nums, k)
            if expected and nums:
                self.assertTrue(is_valid_split(nums, groups, k), (nums, k, groups))
            else:
                self.assertEqual(groups, [])

    def test_large_input_fast(self) -> None:
        nums = [v for start in range(0, 200000, 4) for v in range(start, start + 4)] * 3
        self.assertTrue(can_split_into_straights(nums, 4))


class TestStage2AnyLength(unittest.TestCase):
    def test_reported_examples(self) -> None:
        self.assertTrue(can_split_equal_straights_any_length([1, 2, 2, 3, 3, 4, 4, 5, 5, 6]))
        self.assertFalse(can_split_equal_straights_any_length([4, 5, 6, 7, 7, 8, 9]))

    def test_edges(self) -> None:
        self.assertTrue(can_split_equal_straights_any_length([]))
        self.assertFalse(can_split_equal_straights_any_length([3]))
        self.assertFalse(can_split_equal_straights_any_length([3, 3]))
        self.assertTrue(can_split_equal_straights_any_length([3, 4]))

    def test_random_vs_brute(self) -> None:
        rng = random.Random(7)
        for _ in range(300):
            nums = [rng.randint(0, 5) for _ in range(rng.randint(0, 9))]
            self.assertEqual(can_split_equal_straights_any_length(nums), brute_any_length(nums), nums)


class TestStage2MinLength(unittest.TestCase):
    def test_negative_example_is_true_under_this_rule(self) -> None:
        # [4,5,6,7] and [7,8,9] both have length >= 3, so this reading says true.
        self.assertTrue(can_split_min_length([4, 5, 6, 7, 7, 8, 9], 3))
        self.assertTrue(can_split_min_length([1, 2, 2, 3, 3, 4, 4, 5, 5, 6], 3))

    def test_edges(self) -> None:
        self.assertTrue(can_split_min_length([], 3))
        self.assertFalse(can_split_min_length([1, 2], 3))
        self.assertTrue(can_split_min_length([1, 2, 3, 3, 4, 5], 3))
        self.assertFalse(can_split_min_length([1, 2, 3, 4, 4, 5], 3))
        self.assertTrue(can_split_min_length([5], 1))

    def test_random_vs_brute(self) -> None:
        rng = random.Random(99)
        for _ in range(500):
            nums = [rng.randint(0, 6) for _ in range(rng.randint(0, 11))]
            m = rng.randint(1, 4)
            self.assertEqual(can_split_min_length(nums, m), brute_min_length(nums, m), (nums, m))


class TestAdversarialReview(unittest.TestCase):
    def test_greedy_must_use_whole_count(self) -> None:
        # Two copies of 1 force two straights from 1; one copy of 3 cannot serve both.
        self.assertFalse(can_split_into_straights([1, 1, 2, 2, 3, 4], 3))
        self.assertTrue(can_split_into_straights([1, 1, 2, 2, 3, 3], 3))
        self.assertEqual(split_into_straights([1, 1, 2, 2, 3, 3], 3), [[1, 2, 3], [1, 2, 3]])

    def test_negative_and_huge_values(self) -> None:
        big = 10**12
        nums = [-big - 1, -big, big, big + 1]
        self.assertTrue(can_split_into_straights(nums, 2))
        self.assertTrue(can_split_equal_straights_any_length(nums))
        self.assertFalse(can_split_into_straights(nums, 4))
        self.assertTrue(has_unique_group_sizes([-5, -5, 7]))

    def test_stage1_tied_counts_large(self) -> None:
        nums = [v for v in range(1000) for _ in range(v + 1)]  # sizes 1..1000 all differ
        self.assertTrue(has_unique_group_sizes(nums))
        self.assertFalse(has_unique_group_sizes(nums + [5000]))  # a second group of size 1
        self.assertEqual(min_deletions_for_unique_sizes([1, 1, 2, 2, 3, 3]), 3)

    def test_any_length_many_divisors_large(self) -> None:
        # 720 copies each of 1..10 split into straights of length 10, and n = 7200 has many divisors.
        nums = [v for v in range(1, 11) for _ in range(720)]
        self.assertTrue(can_split_equal_straights_any_length(nums))
        self.assertFalse(can_split_equal_straights_any_length(nums + [12] * 7200))

    def test_min_length_two_vs_three(self) -> None:
        self.assertTrue(can_split_min_length([1, 2, 2, 3], 2))
        self.assertFalse(can_split_min_length([1, 2, 2, 3], 3))


if __name__ == "__main__":
    unittest.main()
