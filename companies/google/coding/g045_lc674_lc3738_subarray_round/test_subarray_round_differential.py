"""Check every subarray, and try every replaced index with one value of each order type."""
from __future__ import annotations

import random
import unittest
from fractions import Fraction

SEED = 20261211


def _valid(seg, strict):
    """Return True when every adjacent pair of seg is in order."""
    for k in range(len(seg) - 1):
        if strict and not seg[k] < seg[k + 1]:
            return False
        if not strict and not seg[k] <= seg[k + 1]:
            return False
    return True


def oracle_run(nums, strict):
    """Longest subarray in order, found by testing every (start, end) pair."""
    n = len(nums)
    best = 0
    for i in range(n):
        for j in range(i, n):
            if _valid(nums[i:j + 1], strict):
                best = max(best, j - i + 1)
    return best


def oracle_indices(nums):
    """The longest strictly increasing subarray with the smallest start, or (-1, -1)."""
    found = [(-(j - i + 1), i, j)
             for i in range(len(nums)) for j in range(i, len(nums))
             if _valid(nums[i:j + 1], True)]
    if not found:
        return (-1, -1)
    _, i, j = min(found)
    return (i, j)


def replacement_values(nums, real):
    """One value for each place a new value can sit relative to the array's values.

    A new value only meets the old values through < and <=, so these
    representatives cover every replacement. The values below the minimum and
    above the maximum are always allowed. A value strictly between two adjacent
    distinct values exists for reals always and for integers only when the gap
    is at least 2.
    """
    distinct = sorted(set(nums))
    vals = list(distinct)
    vals.append(distinct[0] - 1)
    vals.append(distinct[-1] + 1)
    for a, b in zip(distinct, distinct[1:]):
        if real:
            vals.append(Fraction(a + b, 2))
        elif b - a >= 2:
            vals.append(a + 1)
    return vals


def oracle_one_change(nums, strict, real=False):
    """Best run over no change and every (index, representative value) replacement."""
    nums = list(nums)
    if not nums:
        return 0
    best = oracle_run(nums, strict)
    for i in range(len(nums)):
        for v in replacement_values(nums, real):
            arr = list(nums)
            arr[i] = v
            best = max(best, oracle_run(arr, strict))
    return best


def all_checks(nums):
    """Pairs of (function name, expected value) for one input."""
    return [
        ("longest_increasing_run", oracle_run(nums, True)),
        ("longest_non_decreasing_run", oracle_run(nums, False)),
        ("longest_run_indices", oracle_indices(nums)),
        ("longest_non_decreasing_one_change", oracle_one_change(nums, False)),
        ("longest_non_decreasing_one_change_dp", oracle_one_change(nums, False)),
        ("longest_increasing_one_change_int", oracle_one_change(nums, True)),
        ("longest_increasing_one_change_real", oracle_one_change(nums, True, real=True)),
    ]


class SubarrayRoundDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def compare(nums):
            nonlocal checked
            for name, expected in all_checks(nums):
                got = getattr(solution, name)(list(nums))
                if got != expected:
                    self.fail(f"{name} gave {got!r}, expected {expected!r}, seed {SEED} {nums!r}")
                checked += 1

        big = 10 ** 18
        samples = [
            [],
            [7],
            [-4],
            [9, 1],
            [1, 9],
            [5, 5],
            [3, 2, 1],
            [5, 5, 5, 5],
            [2, 2, 2, 2, 2],
            [1, 3, 5, 4, 7],
            [1, 0, 3, 4, 5, 2, 3],
            [1, 2, 3, 1, 2],
            [1, 2, 3, 3, 4, 5],
            [1, 2, 9, 4, 5],
            [1, 2, 0, 5],
            [5, 1, 2, 3],
            [1, 2, 0, 3, 0, 6],
            [-3, -2, -2, -1, -5],
            [3, 4, 3, 4, 3],
            [1, 3, 2, 4],
            [1, 2, 2, 3],
            [big, -big, big],
            [-big, 0, big],
            [big, big - 1, big - 2, big],
            [-big, -big + 1, -big + 3, -big + 2],
        ]
        for nums in samples:
            compare(nums)

        while checked < 3500:
            n = rng.randint(0, 7)
            lo = rng.choice([-3, -1, 0])
            hi = lo + rng.choice([1, 3, 6])
            nums = [rng.randint(lo, hi) for _ in range(n)]
            compare(nums)


if __name__ == "__main__":
    unittest.main()
