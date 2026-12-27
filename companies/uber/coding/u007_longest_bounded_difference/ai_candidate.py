"""u007: longest window whose spread (max minus min) stays within a limit.

Two monotonic deques of indices track the maximum and the minimum of the
current window. Every index enters and leaves each deque at most once, so each
function runs in O(n) time.
"""
from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple


def _check_limit(limit: int) -> None:
    """Raise ValueError for a negative limit."""
    if limit < 0:
        raise ValueError("limit must not be negative")


def _add_index(nums: Sequence[int], index: int, highs: Deque[int], lows: Deque[int]) -> None:
    """Add an index to both deques. The fronts stay the positions of the max and the min."""
    while highs and nums[highs[-1]] <= nums[index]:
        highs.pop()
    highs.append(index)
    while lows and nums[lows[-1]] >= nums[index]:
        lows.pop()
    lows.append(index)


def _drop_index(index: int, highs: Deque[int], lows: Deque[int]) -> None:
    """Remove an index that leaves the window from the front of either deque."""
    if highs[0] == index:
        highs.popleft()
    if lows[0] == index:
        lows.popleft()


def longest_bounded_window(nums: Sequence[int], limit: int) -> int:
    """Return the length of the longest window whose max minus min is at most limit.

    An empty array gives 0. A negative limit raises ValueError.
    """
    _check_limit(limit)
    highs: Deque[int] = deque()
    lows: Deque[int] = deque()
    left = 0
    for right in range(len(nums)):
        _add_index(nums, right, highs, lows)
        # Only a longer window can improve the answer, so the window grows or slides.
        if nums[highs[0]] - nums[lows[0]] > limit:
            _drop_index(left, highs, lows)
            left += 1
    return len(nums) - left


def running_lengths(nums: Sequence[int], limit: int) -> List[int]:
    """Variant 1: for each index, return the length of the longest valid window ending there.

    An empty array gives []. A negative limit raises ValueError.
    """
    _check_limit(limit)
    highs: Deque[int] = deque()
    lows: Deque[int] = deque()
    left = 0
    lengths: List[int] = []
    for right in range(len(nums)):
        _add_index(nums, right, highs, lows)
        if nums[highs[0]] - nums[lows[0]] > limit:
            _drop_index(left, highs, lows)
            left += 1
        lengths.append(right - left + 1)
    return lengths


def longest_window_bounds(nums: Sequence[int], limit: int) -> Optional[Tuple[int, int]]:
    """Variant 2: return (first, last), the inclusive bounds of the leftmost longest valid window.

    An empty array gives None. A negative limit raises ValueError.
    """
    _check_limit(limit)
    highs: Deque[int] = deque()
    lows: Deque[int] = deque()
    left = 0
    best = 0
    bounds: Optional[Tuple[int, int]] = None
    for right in range(len(nums)):
        _add_index(nums, right, highs, lows)
        while nums[highs[0]] - nums[lows[0]] > limit:
            _drop_index(left, highs, lows)
            left += 1
        length = right - left + 1
        if length >= best:
            best = length
            bounds = (left, right)
    return bounds


class BoundedWindowStream:
    """Variant 3: longest valid window over values that arrive one at a time.

    Each push takes amortized O(1) time. A negative limit raises ValueError.
    """

    def __init__(self, limit: int) -> None:
        _check_limit(limit)
        self._limit = limit
        self._values: List[int] = []
        self._highs: Deque[int] = deque()
        self._lows: Deque[int] = deque()
        self._left = 0
        self._best = 0

    @property
    def best(self) -> int:
        """Return the longest valid length seen so far, or 0 before the first value."""
        return self._best

    def push(self, value: int) -> int:
        """Add one value. Return the length of the longest valid window that ends at it."""
        values, highs, lows = self._values, self._highs, self._lows
        values.append(value)
        position = len(values) - 1
        _add_index(values, position, highs, lows)
        while values[highs[0]] - values[lows[0]] > self._limit:
            _drop_index(self._left, highs, lows)
            self._left += 1
        length = position - self._left + 1
        self._best = max(self._best, length)
        return length
