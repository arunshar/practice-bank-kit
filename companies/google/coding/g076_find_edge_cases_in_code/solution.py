"""g076: find the edge cases a code snippet misses.

The module holds three things:
1. The buggy snippets from question.md, kept verbatim so tests can show each bug.
2. Corrected versions that follow the stated contracts.
3. A differential bug finder that searches small inputs for the first disagreement.
"""

from __future__ import annotations

import bisect
import itertools
import random
from typing import Any, Callable, Iterable, Iterator, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Base problem: weighted pick by prefix sums and binary search
# ---------------------------------------------------------------------------


def buggy_pick(weights: Sequence[int], r: int) -> int:
    """The snippet as handed out. Do not fix this function: tests rely on its bugs."""
    prefix: List[int] = []
    s = 0
    for w in weights:
        s += w
        prefix.append(s)
    lo, hi = 0, len(prefix) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if prefix[mid] < r:  # bug: should be <=, so r == prefix[mid] goes right
            lo = mid + 1
        else:
            hi = mid
    return lo  # bug: returns 0 for an empty list and never validates r


def buggy_pick_random(weights: Sequence[int], rng: random.Random) -> int:
    """The caller as handed out. randint is inclusive, so r can equal total."""
    total = sum(weights)
    return buggy_pick(weights, rng.randint(0, total))


def build_prefix(weights: Sequence[int]) -> List[int]:
    """Validate the weights and return their running sums.

    Raises ValueError on an empty list, a negative weight, or a zero total.
    """
    if len(weights) == 0:
        raise ValueError("weights must be non-empty")
    prefix: List[int] = []
    s = 0
    for w in weights:
        if w < 0:
            raise ValueError("weights must be non-negative")
        s += w
        prefix.append(s)
    if s == 0:
        raise ValueError("total weight must be positive")
    return prefix


def pick_from_prefix(prefix: Sequence[int], r: int) -> int:
    """Return the first index i with prefix[i] > r.

    Zero weight indexes share their prefix value with the index before them,
    so bisect_right always skips past them. That is the key correctness fact.
    """
    total = prefix[-1]
    if not 0 <= r < total:
        raise ValueError(f"r must be in [0, {total}), got {r}")
    return bisect.bisect_right(prefix, r)


def pick(weights: Sequence[int], r: int) -> int:
    """Corrected weighted pick. O(n) to build, O(log n) to search."""
    return pick_from_prefix(build_prefix(weights), r)


class WeightedPicker:
    """Corrected version for repeated picks: build once, pick in O(log n).

    The random source is injected so tests can seed it.
    """

    def __init__(self, weights: Sequence[int], rng: Optional[random.Random] = None) -> None:
        self._prefix = build_prefix(weights)
        self._rng = rng if rng is not None else random.Random()

    @property
    def total(self) -> int:
        return self._prefix[-1]

    def pick_with(self, r: int) -> int:
        """Deterministic pick for a given r in [0, total)."""
        return pick_from_prefix(self._prefix, r)

    def pick_random(self) -> int:
        # randrange excludes its upper bound, which fixes the randint bug.
        return pick_from_prefix(self._prefix, self._rng.randrange(self.total))


def buggy_pick_distribution(weights: Sequence[int]) -> List[float]:
    """Exact distribution of buggy_pick_random, by enumerating every r it can draw."""
    total = sum(weights)
    counts = [0] * len(weights)
    for r in range(total + 1):  # randint(0, total) has total + 1 outcomes
        counts[buggy_pick(weights, r)] += 1
    return [c / (total + 1) for c in counts]


def exact_distribution(weights: Sequence[int]) -> List[float]:
    """Exact distribution of the corrected picker, by enumerating every r."""
    prefix = build_prefix(weights)
    counts = [0] * len(weights)
    for r in range(prefix[-1]):
        counts[pick_from_prefix(prefix, r)] += 1
    return [c / prefix[-1] for c in counts]


# ---------------------------------------------------------------------------
# Variant 1: range sum by prefix sums
# ---------------------------------------------------------------------------


def buggy_range_sum(nums: Sequence[int], left: int, right: int) -> int:
    """The range sum snippet as handed out (length-n prefix array)."""
    prefix: List[int] = []
    s = 0
    for x in nums:
        s += x
        prefix.append(s)
    # bug: left == 0 reads prefix[-1], which Python wraps to the total
    return prefix[right] - prefix[left - 1]


def range_sum(nums: Sequence[int], left: int, right: int) -> int:
    """Corrected inclusive range sum using a length n + 1 prefix array.

    prefix[k] is the sum of nums[0:k], so the answer is prefix[right + 1] - prefix[left].
    """
    n = len(nums)
    if not 0 <= left <= right < n:
        raise ValueError(f"need 0 <= left <= right < {n}, got {left}, {right}")
    prefix = [0] * (n + 1)
    for i, x in enumerate(nums):
        prefix[i + 1] = prefix[i] + x
    return prefix[right + 1] - prefix[left]


class RangeSum:
    """Corrected range sum for many queries: O(n) build, O(1) per query."""

    def __init__(self, nums: Sequence[int]) -> None:
        self._n = len(nums)
        self._prefix = [0] * (self._n + 1)
        for i, x in enumerate(nums):
            self._prefix[i + 1] = self._prefix[i] + x

    def query(self, left: int, right: int) -> int:
        if not 0 <= left <= right < self._n:
            raise ValueError(f"need 0 <= left <= right < {self._n}, got {left}, {right}")
        return self._prefix[right + 1] - self._prefix[left]


# ---------------------------------------------------------------------------
# Variant 3: differential bug finder
# ---------------------------------------------------------------------------

Outcome = Tuple[str, Any]


def outcome(fn: Callable[..., Any], args: Tuple[Any, ...]) -> Outcome:
    """Run fn and record either its return value or the exception class it raised."""
    try:
        return ("ok", fn(*args))
    except Exception as exc:  # any exception is an observable outcome
        return ("raise", type(exc).__name__)


def first_disagreement(
    candidate: Callable[..., Any],
    reference: Callable[..., Any],
    inputs: Iterable[Tuple[Any, ...]],
) -> Optional[Tuple[Tuple[Any, ...], Outcome, Outcome]]:
    """Return the first input where the two functions differ, or None.

    Feed inputs in order of increasing size, and the first hit is a smallest
    counterexample. Two raised exceptions of any kind count as agreement only
    when their class names match.
    """
    for args in inputs:
        got = outcome(candidate, args)
        want = outcome(reference, args)
        if got != want:
            return args, got, want
    return None


def all_disagreements(
    candidate: Callable[..., Any],
    reference: Callable[..., Any],
    inputs: Iterable[Tuple[Any, ...]],
) -> List[Tuple[Tuple[Any, ...], Outcome, Outcome]]:
    """Return every disagreeing input, in input order."""
    hits = []
    for args in inputs:
        got = outcome(candidate, args)
        want = outcome(reference, args)
        if got != want:
            hits.append((args, got, want))
    return hits


def small_pick_inputs(
    max_len: int = 3, min_w: int = -1, max_w: int = 3
) -> Iterator[Tuple[List[int], int]]:
    """Enumerate (weights, r) by length, then by total, including invalid r.

    For each weight list, r ranges over [-1, total], so the out-of-range values
    -1 and total are always tried.
    """
    for length in range(max_len + 1):
        lists = [list(t) for t in itertools.product(range(min_w, max_w + 1), repeat=length)]
        lists.sort(key=lambda ws: (sum(abs(w) for w in ws), ws))
        for ws in lists:
            total = sum(ws)
            for r in range(-1, max(total, 0) + 1):
                yield ws, r


def small_range_inputs(
    max_len: int = 3, values: Sequence[int] = (-1, 0, 2)
) -> Iterator[Tuple[List[int], int, int]]:
    """Enumerate (nums, left, right) including out-of-range and reversed bounds."""
    for length in range(max_len + 1):
        for t in itertools.product(values, repeat=length):
            nums = list(t)
            for left in range(-1, length + 1):
                for right in range(-1, length + 1):
                    yield nums, left, right
