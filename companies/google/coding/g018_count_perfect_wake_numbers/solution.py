"""g018: Count Perfect Wake Numbers up to N (digit DP).

A Perfect Wake Number has distinct digits, no zero digit, and no strict valley
(no interior digit strictly smaller than both neighbors).

The module exposes:
  is_perfect_wake(n, rule)          Part 1 checker.
  count_perfect_wake(n, rule)       Part 2 digit DP, counts values in [1, n].
  count_perfect_wake_range(lo, hi)  Count in [lo, hi].
  count_exactly_k_digits(k, rule)   Variant: count with exactly k digits.
  count_exactly_k_digits_closed(k)  Closed form C(9, k) * 2^(k-1) for the base rule.
  generate_perfect_wake(limit)      Backtracking generator, sorted output.

Two rules are supported:
  RULE_NO_VALLEY (default): no interior digit is below both neighbors.
  RULE_PEAKS_ONLY (minority wording): no interior digit has a higher neighbor,
    so every interior digit must be above both neighbors.
"""

from __future__ import annotations

from functools import lru_cache
from math import comb
from typing import Callable, List

RULE_NO_VALLEY = "no_valley"
RULE_PEAKS_ONLY = "peaks_only"

# A triple check receives three consecutive digits (a, b, c) and says whether
# the middle digit b is allowed. Digits are already distinct and nonzero.
TripleCheck = Callable[[int, int, int], bool]


def _triple_check(rule: str) -> TripleCheck:
    if rule == RULE_NO_VALLEY:
        return lambda a, b, c: not (b < a and b < c)
    if rule == RULE_PEAKS_ONLY:
        return lambda a, b, c: b > a and b > c
    raise ValueError(f"unknown rule: {rule!r}")


def is_perfect_wake(n: int, rule: str = RULE_NO_VALLEY) -> bool:
    """Part 1. O(d) time for d digits, O(1) extra space (d <= 9 when valid)."""
    if n <= 0:
        return False
    ok = _triple_check(rule)
    s = str(n)
    seen = 0  # bitmask of digits already used
    for ch in s:
        d = ord(ch) - 48
        if d == 0 or (seen >> d) & 1:
            return False
        seen |= 1 << d
    for i in range(1, len(s) - 1):
        if not ok(int(s[i - 1]), int(s[i]), int(s[i + 1])):
            return False
    return True


def count_perfect_wake(n: int, rule: str = RULE_NO_VALLEY) -> int:
    """Part 2. Count Perfect Wake Numbers in [1, n] with a digit DP.

    State: (pos, used-digit mask, second-to-last digit, last digit, tight, started).
    The last two digits are enough to check the neighbor rule when the next
    digit arrives, because the rule only looks at three consecutive digits.
    """
    if n <= 0:
        return 0
    ok = _triple_check(rule)
    digits: List[int] = [int(c) for c in str(n)]
    length = len(digits)

    @lru_cache(maxsize=None)
    def dfs(pos: int, mask: int, p2: int, p1: int, tight: bool, started: bool) -> int:
        # p1 is the last placed digit and p2 the one before it. 0 means "none".
        if pos == length:
            return 1 if started else 0
        total = 0
        if not started:
            # Leave this position empty, which makes the number shorter, so it
            # is automatically below n and no longer tight.
            total += dfs(pos + 1, 0, 0, 0, False, False)
        limit = digits[pos] if tight else 9
        for d in range(1, limit + 1):
            if (mask >> d) & 1:
                continue  # digit already used
            if p2 and not ok(p2, p1, d):
                continue  # p1 would break the neighbor rule
            total += dfs(pos + 1, mask | (1 << d), p1, d, tight and d == limit, True)
        return total

    return dfs(0, 0, 0, 0, True, False)


def count_perfect_wake_range(lo: int, hi: int, rule: str = RULE_NO_VALLEY) -> int:
    """Count Perfect Wake Numbers in [lo, hi] by prefix difference."""
    if hi < lo:
        return 0
    return count_perfect_wake(hi, rule) - count_perfect_wake(max(lo, 1) - 1, rule)


def count_exactly_k_digits(k: int, rule: str = RULE_NO_VALLEY) -> int:
    """Variant: count Perfect Wake Numbers with exactly k digits."""
    if k <= 0:
        return 0
    if k > 9:
        return 0  # more than nine distinct nonzero digits is impossible
    return count_perfect_wake(10**k - 1, rule) - count_perfect_wake(10 ** (k - 1) - 1, rule)


def count_exactly_k_digits_closed(k: int) -> int:
    """Closed form for the no-valley rule.

    With distinct digits, "no strict valley" means the digits rise to a single
    peak and then fall. Choose the k digits (C(9, k) ways). The largest one is
    the peak, and each of the other k - 1 digits goes left (rising part) or
    right (falling part), which fixes the order. That gives 2^(k-1).
    """
    if k <= 0 or k > 9:
        return 0
    return comb(9, k) * (1 << (k - 1))


def generate_perfect_wake(limit: int, rule: str = RULE_NO_VALLEY) -> List[int]:
    """Backtracking generator of all Perfect Wake Numbers <= limit, sorted."""
    ok = _triple_check(rule)
    out: List[int] = []

    def extend(value: int, mask: int, p2: int, p1: int) -> None:
        for d in range(1, 10):
            if (mask >> d) & 1:
                continue
            if p2 and not ok(p2, p1, d):
                continue
            nv = value * 10 + d
            if nv > limit:
                continue
            out.append(nv)
            extend(nv, mask | (1 << d), p1, d)

    extend(0, 0, 0, 0)
    out.sort()
    return out


TOTAL_NO_VALLEY = (3**9 - 1) // 2  # 9841, sum of C(9,k) * 2^(k-1) for k = 1..9
