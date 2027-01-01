"""g150: best subarray score, with the two ends added and the inside subtracted."""

from __future__ import annotations

from collections import deque
from typing import Deque, List, NamedTuple, Sequence, Tuple

# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------


def _best(nums: Sequence[int]) -> Tuple[int, int, int]:
    """Return (score, L, R) for an array with at least two elements."""
    # open_value is the best value of nums[L] minus everything after L, over
    # every L before the current R. open_left is the smallest L that reaches it.
    open_value, open_left = nums[0], 0
    score, left, right = nums[0] + nums[1], 0, 1
    for r in range(1, len(nums)):
        value = nums[r]
        if open_value + value > score:  # strict: the first best pair stays
            score, left, right = open_value + value, open_left, r
        # Only now may r become a left end. It also becomes an inside element
        # for every older left end.
        open_value -= value
        if value > open_value:  # strict: the smallest L stays
            open_value, open_left = value, r
    return score, left, right


def max_end_score(nums: Sequence[int]) -> int:
    """Return the largest score, or 0 when nums has fewer than two elements."""
    return _best(nums)[0] if len(nums) >= 2 else 0


def best_end_indices(nums: Sequence[int]) -> List[int]:
    """Return [L, R] of a best subarray, or [] when nums has fewer than two elements.

    Ties go to the smallest L and then to the smallest R.
    """
    if len(nums) < 2:
        return []
    _, left, right = _best(nums)
    return [left, right]


# ---------------------------------------------------------------------------
# Variant 1: at most k elements
# ---------------------------------------------------------------------------


def best_end_indices_max_length(nums: Sequence[int], k: int) -> List[int]:
    """Return [L, R] of a best subarray with 2 to k elements, or [] when none exists.

    Ties go to the smallest L and then to the smallest R.
    Raise ValueError when k is below 2.
    """
    if k < 2:
        raise ValueError("k must be at least 2")
    # left_term[L] = 2 * nums[L] + (sum before L), and
    # right_term[R] = nums[R] - (sum before R).
    window: Deque[Tuple[int, int]] = deque()  # (left term, L), terms never rise
    answer: List[int] = []
    score = 0
    before = 0
    for r, value in enumerate(nums):
        if window and window[0][1] < r - k + 1:
            window.popleft()
        if window:
            candidate = window[0][0] + value - before
            if not answer or candidate > score:
                score, answer = candidate, [window[0][1], r]
        left_term = 2 * value + before
        while window and window[-1][0] < left_term:  # strict: an equal older L stays
            window.pop()
        window.append((left_term, r))
        before += value
    return answer


# ---------------------------------------------------------------------------
# Variant 2: values that arrive one at a time
# ---------------------------------------------------------------------------


class EndScoreStream:
    """Best score of all values that were added so far."""

    def __init__(self) -> None:
        self._count = 0
        self._open_value = 0
        self._open_left = 0
        self._score = 0
        self._indices: List[int] = []

    def add(self, value: int) -> None:
        """Add the next value."""
        r = self._count
        self._count += 1
        if r == 0:
            self._open_value = value
            return
        candidate = self._open_value + value
        if not self._indices or candidate > self._score:
            self._score, self._indices = candidate, [self._open_left, r]
        self._open_value -= value
        if value > self._open_value:
            self._open_value, self._open_left = value, r

    def best_score(self) -> int:
        """Return the largest score so far, or 0 before two values have arrived."""
        return self._score

    def best_indices(self) -> List[int]:
        """Return [L, R] of a best subarray so far, or [] before two values have arrived."""
        return list(self._indices)


# ---------------------------------------------------------------------------
# Follow-up 3: updates and range queries
# ---------------------------------------------------------------------------


class _Part(NamedTuple):
    total: int  # sum of the block
    left: int  # best nums[L] minus the elements after L in the block
    right: int  # best nums[R] minus the elements before R in the block
    best: float  # best score inside the block, -infinity for one element


def _leaf(value: int) -> _Part:
    return _Part(value, value, value, float("-inf"))


def _join(a: _Part, b: _Part) -> _Part:
    """Combine two neighboring blocks, with a directly before b."""
    return _Part(
        a.total + b.total,
        max(a.left - b.total, b.left),
        max(a.right, b.right - a.total),
        max(a.best, b.best, a.left + b.right),
    )


class RangeEndScore:
    """Array that supports value changes and best-score questions on a range."""

    def __init__(self, nums: Sequence[int]) -> None:
        self._n = len(nums)
        self._size = 1
        while self._size < self._n:
            self._size *= 2
        # The padding leaves are never read by query, because b < n.
        padded = list(nums) + [0] * (self._size - self._n)
        self._parts = [_leaf(0)] * self._size + [_leaf(v) for v in padded]
        for i in range(self._size - 1, 0, -1):
            self._parts[i] = _join(self._parts[2 * i], self._parts[2 * i + 1])

    def update(self, index: int, value: int) -> None:
        """Set nums[index] to value. Raise IndexError for an index outside the array."""
        if not 0 <= index < self._n:
            raise IndexError("index is outside the array")
        i = self._size + index
        self._parts[i] = _leaf(value)
        i //= 2
        while i:
            self._parts[i] = _join(self._parts[2 * i], self._parts[2 * i + 1])
            i //= 2

    def query(self, a: int, b: int) -> int:
        """Return the largest score inside nums[a..b], or 0 when a == b.

        Raise IndexError unless 0 <= a <= b < the length of nums.
        """
        if not 0 <= a <= b < self._n:
            raise IndexError("the range is outside the array")
        if a == b:
            return 0
        # Blocks taken from the left end and from the right end stay in array order.
        front: List[_Part] = []
        back: List[_Part] = []
        lo, hi = self._size + a, self._size + b + 1
        while lo < hi:
            if lo % 2 == 1:
                front.append(self._parts[lo])
                lo += 1
            if hi % 2 == 1:
                hi -= 1
                back.append(self._parts[hi])
            lo //= 2
            hi //= 2
        blocks = front + back[::-1]
        joined = blocks[0]
        for part in blocks[1:]:
            joined = _join(joined, part)
        return int(joined.best)
