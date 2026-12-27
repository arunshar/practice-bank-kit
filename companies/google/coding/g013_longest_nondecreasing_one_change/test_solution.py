"""Tests for g013. Run with: practicebank test g013 --target solution"""

import random
import unittest
from fractions import Fraction
from itertools import product

from solution import (
    longest_increasing_no_change,
    longest_nondecreasing_no_change,
    longest_strict_one_change_int,
    longest_strict_one_change_real,
    longest_with_k_changes,
    longest_with_one_change,
    longest_with_one_change_bounds,
    longest_with_one_change_o1,
)


# ---------------------------------------------------------------------------
# Brute-force references, written independently of solution.py
# ---------------------------------------------------------------------------

def _ok(block, strict):
    if strict:
        return all(block[j] < block[j + 1] for j in range(len(block) - 1))
    return all(block[j] <= block[j + 1] for j in range(len(block) - 1))


def _candidate_values(block, i, real):
    """Values worth trying at position i of a block: neighbors and offsets."""
    vals = {block[i]}
    for j in (i - 1, i + 1):
        if 0 <= j < len(block):
            for d in (-1, 0, 1):
                vals.add(block[j] + d)
    if real and 0 < i < len(block) - 1:
        vals.add(Fraction(block[i - 1] + block[i + 1], 2))
    return vals


def brute_one_change(nums, strict=False, real=False):
    """Try every block and every single edit with useful candidate values."""
    n = len(nums)
    best = 0
    for s in range(n):
        for e in range(s + 1, n + 1):
            block = list(nums[s:e])
            good = _ok(block, strict)
            if not good:
                for i in range(len(block)):
                    for v in _candidate_values(block, i, real):
                        trial = block[:]
                        trial[i] = v
                        if _ok(trial, strict):
                            good = True
                            break
                    if good:
                        break
            if good:
                best = max(best, e - s)
    return best


def brute_no_change(nums, strict):
    n = len(nums)
    best = 0
    for s in range(n):
        for e in range(s + 1, n + 1):
            if _ok(nums[s:e], strict):
                best = max(best, e - s)
    return best


def brute_k_changes(nums, k):
    """Non-decreasing with up to k edits, by trying every set of edit positions.

    For a fixed set of positions, set each edited element greedily to the
    previous value (or a very small number at the block start) and check.
    """
    n = len(nums)
    best = 0
    for s in range(n):
        for e in range(s + 1, n + 1):
            block = nums[s:e]
            m = len(block)
            found = False
            for mask in product((0, 1), repeat=m):
                if sum(mask) > k:
                    continue
                prev = None
                ok = True
                for j in range(m):
                    if mask[j]:
                        prev = -10**9 if prev is None else prev
                    else:
                        if prev is not None and prev > block[j]:
                            ok = False
                            break
                        prev = block[j]
                if ok:
                    found = True
                    break
            if found:
                best = max(best, m)
    return best


BASE_FUNCS = (longest_with_one_change, longest_with_one_change_o1)


class TestExamples(unittest.TestCase):
    def test_reported_example(self):
        for f in BASE_FUNCS:
            self.assertEqual(f([1, 0, 3, 4, 5, 2, 3]), 5)

    def test_question_examples(self):
        cases = [
            ([], 0),
            ([7], 1),
            ([5, 4], 2),
            ([1, 2, 3], 3),
            ([1, 5, 2, 3], 4),
            ([3, 1, 2, 0], 3),
        ]
        for f in BASE_FUNCS:
            for nums, want in cases:
                with self.subTest(f=f.__name__, nums=nums):
                    self.assertEqual(f(nums), want)


class TestEdgeCases(unittest.TestCase):
    def test_all_equal(self):
        for f in BASE_FUNCS:
            self.assertEqual(f([4, 4, 4, 4]), 4)

    def test_strictly_decreasing(self):
        for f in BASE_FUNCS:
            self.assertEqual(f([5, 4, 3, 2, 1]), 2)

    def test_edit_at_ends(self):
        for f in BASE_FUNCS:
            self.assertEqual(f([9, 1, 2, 3]), 4)
            self.assertEqual(f([1, 2, 3, 0]), 4)

    def test_bridge_blocked(self):
        # No middle edit can join [3, 4] and [1, 2], so the best is 3.
        for f in BASE_FUNCS:
            self.assertEqual(f([3, 4, 1, 2]), 3)
        # Editing the left neighbor 5 to 0 still extends [0, 3, 4] to length 4.
        for f in BASE_FUNCS:
            self.assertEqual(f([1, 5, 0, 3, 4]), 4)

    def test_large_values(self):
        big = 10**18
        for f in BASE_FUNCS:
            self.assertEqual(f([big, -big, big, -big]), 3)
            self.assertEqual(f([-big, big, -big, big]), 4)
            self.assertEqual(f([big, big - 1, big]), 3)

    def test_two_dips_need_two_edits(self):
        for f in BASE_FUNCS:
            self.assertEqual(f([1, 3, 2, 4, 3, 5]), 4)

    def test_bounds(self):
        self.assertEqual(longest_with_one_change_bounds([]), (0, 0))
        s, e = longest_with_one_change_bounds([1, 0, 3, 4, 5, 2, 3])
        self.assertEqual((s, e), (0, 5))
        nums = [3, 1, 2, 0]
        s, e = longest_with_one_change_bounds(nums)
        self.assertEqual(e - s, 3)


class TestAdversarial(unittest.TestCase):
    def test_ties_around_dip(self):
        # Equal neighbors allow a bridge in the non-strict case only.
        for f in BASE_FUNCS:
            self.assertEqual(f([2, 2, 1, 2, 2]), 5)
        # Strict: edit index 1 to 0 to get [0, 1, 2], length 3.
        self.assertEqual(longest_strict_one_change_int([2, 2, 1, 2, 2]), 3)
        # The bridge over 0 between 3 and 3 fails, but editing the first 3
        # to -1 gives [-1, 0, 3, 4], length 4.
        self.assertEqual(longest_strict_one_change_real([1, 3, 0, 3, 4]), 4)

    def test_dip_at_both_ends(self):
        # Only one end can be fixed, so the best keeps the other end out.
        for f in BASE_FUNCS:
            self.assertEqual(f([9, 1, 2, 3, 0]), 4)

    def test_large_sorted_and_reversed(self):
        n = 100_000
        up = list(range(n))
        down = list(range(n, 0, -1))
        for f in BASE_FUNCS:
            self.assertEqual(f(up), n)
            self.assertEqual(f(down), 2)
        # One deep dip in the middle of a long sorted array is bridged.
        dip = up[:]
        dip[n // 2] = -10**9
        for f in BASE_FUNCS:
            self.assertEqual(f(dip), n)
        self.assertEqual(longest_with_one_change_bounds(dip), (0, n))


class TestVariants(unittest.TestCase):
    def test_no_change(self):
        self.assertEqual(longest_nondecreasing_no_change([]), 0)
        self.assertEqual(longest_nondecreasing_no_change([1, 1, 2, 0, 5]), 3)
        self.assertEqual(longest_increasing_no_change([1, 1, 2, 0, 5]), 2)
        self.assertEqual(longest_increasing_no_change([1, 2, 3, 4]), 4)

    def test_strict_int(self):
        # [1, 2, 2, 3]: index 1 needs an integer in (1, 2) and index 2 needs
        # one in (2, 3). Neither exists, so no full bridge is possible.
        self.assertEqual(longest_strict_one_change_int([1, 2, 2, 3]), 3)
        # Neighbors 1 and 3 leave room for 2.
        self.assertEqual(longest_strict_one_change_int([1, 9, 3, 4]), 4)
        # Neighbors 1 and 2 leave no integer room.
        self.assertEqual(longest_strict_one_change_int([1, 9, 2, 3]), 3)
        self.assertEqual(longest_strict_one_change_int([]), 0)

    def test_strict_real(self):
        # A real value such as 1.5 fits between 1 and 2.
        self.assertEqual(longest_strict_one_change_real([1, 9, 2, 3]), 4)
        # A real value such as 1.5 at index 1 gives [1, 1.5, 2, 3].
        self.assertEqual(longest_strict_one_change_real([1, 2, 2, 3]), 4)

    def test_k_changes(self):
        self.assertEqual(longest_with_k_changes([1, 3, 2, 4, 3, 5], 2), 6)
        self.assertEqual(longest_with_k_changes([5, 4, 3, 2, 1], 0), 1)
        self.assertEqual(longest_with_k_changes([], 3), 0)
        with self.assertRaises(ValueError):
            longest_with_k_changes([1], -1)


class TestRandomized(unittest.TestCase):
    def test_base_against_brute(self):
        rng = random.Random(13)
        for _ in range(600):
            n = rng.randint(0, 9)
            nums = [rng.randint(-4, 4) for _ in range(n)]
            want = brute_one_change(nums)
            for f in BASE_FUNCS:
                self.assertEqual(f(nums), want, (f.__name__, nums))
            s, e = longest_with_one_change_bounds(nums)
            self.assertEqual(e - s, want)
            self.assertEqual(longest_with_k_changes(nums, 1), want, nums)

    def test_variants_against_brute(self):
        rng = random.Random(2026)
        for _ in range(400):
            n = rng.randint(0, 8)
            nums = [rng.randint(-3, 3) for _ in range(n)]
            self.assertEqual(longest_nondecreasing_no_change(nums), brute_no_change(nums, False))
            self.assertEqual(longest_increasing_no_change(nums), brute_no_change(nums, True))
            self.assertEqual(
                longest_strict_one_change_int(nums), brute_one_change(nums, strict=True), nums
            )
            self.assertEqual(
                longest_strict_one_change_real(nums),
                brute_one_change(nums, strict=True, real=True),
                nums,
            )

    def test_k_changes_against_brute(self):
        rng = random.Random(7)
        for _ in range(150):
            n = rng.randint(0, 7)
            nums = [rng.randint(-3, 3) for _ in range(n)]
            k = rng.randint(0, 3)
            self.assertEqual(longest_with_k_changes(nums, k), brute_k_changes(nums, k), (nums, k))

    def test_large_input_runs_fast(self):
        rng = random.Random(1)
        nums = [rng.randint(-10**9, 10**9) for _ in range(100_000)]
        self.assertEqual(longest_with_one_change(nums), longest_with_one_change_o1(nums))


if __name__ == "__main__":
    unittest.main()
