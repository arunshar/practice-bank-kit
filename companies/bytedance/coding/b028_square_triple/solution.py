"""b028: does an integer array contain a Pythagorean triple?

Three different positions must hold a, b and c with a*a + b*b == c*c.

has_square_triple           sort the squares, then two pointers, O(n^2)
find_square_triple          the same search, but it returns the three positions
has_square_triple_by_value  works on distinct values and keeps the counts
has_square_triple_bounded   for |value| <= limit, O(n + limit log limit)
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from math import gcd, isqrt


def _check_ints(nums: Sequence[int]) -> None:
    """Reject floats, strings and booleans, because the test needs exact integers."""
    for value in nums:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"expected an integer, got {value!r}")


def has_square_triple(nums: Sequence[int]) -> bool:
    """Return True when three different positions form a^2 + b^2 = c^2."""
    _check_ints(nums)
    squares = sorted(value * value for value in nums)  # a copy, so nums is unchanged

    # c^2 is a largest square of the triple, so c can be the last of the three positions.
    for c in range(2, len(squares)):
        target = squares[c]
        lo, hi = 0, c - 1
        while lo < hi:  # strict, because a and b need two different positions
            total = squares[lo] + squares[hi]
            if total == target:
                return True
            if total < target:
                lo += 1  # squares[lo] is too small even with the largest partner left
            else:
                hi -= 1  # squares[hi] is too large even with the smallest partner left
    return False


def find_square_triple(nums: Sequence[int]) -> tuple[int, int, int] | None:
    """Return original positions (i, j, k) with nums[i]^2 + nums[j]^2 = nums[k]^2.

    Any valid triple may be returned. The result is None when there is no triple.
    """
    _check_ints(nums)
    order = sorted(range(len(nums)), key=lambda i: abs(nums[i]))
    squares = [nums[i] * nums[i] for i in order]
    for c in range(2, len(squares)):
        lo, hi = 0, c - 1
        while lo < hi:
            total = squares[lo] + squares[hi]
            if total == squares[c]:
                return order[lo], order[hi], order[c]
            if total < squares[c]:
                lo += 1
            else:
                hi -= 1
    return None


def _has_triple_with_zero(counts: Counter[int]) -> bool:
    """Handle triples with a zero in them. The keys of counts are absolute values.

    If a leg is 0, the other leg and c have equal absolute values.
    If c is 0, both legs are 0 as well.
    """
    if counts[0] == 0:
        return False
    if counts[0] >= 3:
        return True
    return any(value > 0 and count >= 2 for value, count in counts.items())


def has_square_triple_by_value(nums: Sequence[int]) -> bool:
    """Same answer, in O(n + d log d + d^2) expected time for d distinct absolute values."""
    _check_ints(nums)
    counts = Counter(abs(value) for value in nums)
    if _has_triple_with_zero(counts):
        return True

    # With no zero, a, b and c have three different absolute values:
    # c is larger than both legs, and a = b would need c^2 = 2a^2, which no
    # positive integers satisfy. One copy of each value is therefore enough.
    squares = sorted(value * value for value in counts if value > 0)
    present = set(squares)
    for j, larger in enumerate(squares):
        for i in range(j):
            total = squares[i] + larger
            if total > squares[-1]:
                break
            if total in present:
                return True
    return False


def has_square_triple_bounded(nums: Sequence[int], limit: int) -> bool:
    """Same answer when every |value| <= limit, in O(n + limit log limit) time.

    It lists every positive triple up to the largest value with Euclid's formula
    and looks each one up. ValueError is raised when a value breaks the limit.
    """
    _check_ints(nums)
    _check_ints([limit])
    if limit < 0:
        raise ValueError("limit must not be negative")
    counts = Counter(abs(value) for value in nums)
    largest = max(counts, default=0)
    if largest > limit:
        raise ValueError(f"a value has size {largest}, which is above the limit {limit}")
    if _has_triple_with_zero(counts):
        return True

    present = bytearray(largest + 1)
    for value in counts:
        present[value] = 1

    # Each primitive triple is (m^2 - n^2, 2mn, m^2 + n^2) for exactly one pair
    # m > n >= 1 with gcd 1 and opposite parity. Every triple is a multiple of one.
    for m in range(2, isqrt(largest) + 1):
        for n in range(1 + m % 2, m, 2):
            c = m * m + n * n
            if c > largest:
                break
            if gcd(m, n) != 1:
                continue
            a, b = m * m - n * n, 2 * m * n
            for k in range(1, largest // c + 1):
                if present[k * c] and present[k * a] and present[k * b]:
                    return True
    return False
