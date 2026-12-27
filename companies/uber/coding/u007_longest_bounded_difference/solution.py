"""u007: longest window whose spread stays within a limit."""
# Two monotonic deques of indices give the maximum and the minimum of the current window.
# Time O(n), extra space O(w), where w is the longest valid window plus the newest element.
from collections import deque
from typing import Deque, Iterator, List, Optional, Sequence, Tuple


def _check_limit(limit: int) -> None:
    """Raise ValueError for a limit that the assumptions in question.md reject."""
    if limit < 0:
        raise ValueError("limit must not be negative")


def longest_bounded_window(nums: Sequence[int], limit: int) -> int:
    """Return the length of the longest window whose max minus min is at most limit.

    An empty array gives 0. A negative limit raises ValueError.
    """
    _check_limit(limit)
    highs: Deque[int] = deque()  # indices, values strictly decreasing, front is the maximum
    lows: Deque[int] = deque()  # indices, values strictly increasing, front is the minimum
    left = 0
    best = 0
    for right, value in enumerate(nums):
        # An older value that does not beat the new one can never be an extreme again.
        while highs and nums[highs[-1]] <= value:
            highs.pop()
        highs.append(right)
        while lows and nums[lows[-1]] >= value:
            lows.pop()
        lows.append(right)
        # A window that holds both fronts is invalid, so start just past the older front.
        # The newer front is at most `right`, so neither deque becomes empty here.
        while nums[highs[0]] - nums[lows[0]] > limit:
            older = highs if highs[0] < lows[0] else lows
            left = older.popleft() + 1
        best = max(best, right - left + 1)
    return best


def _lengths(nums: Sequence[int], limit: int) -> Iterator[int]:
    """Yield the longest valid length that ends at each index."""
    stream = BoundedWindowStream(limit)
    for value in nums:
        yield stream.push(value)


def running_lengths(nums: Sequence[int], limit: int) -> List[int]:
    """Variant 1: for each index, return the length of the longest valid window ending there.

    An empty array gives []. A negative limit raises ValueError.
    """
    return list(_lengths(nums, limit))


def longest_window_bounds(nums: Sequence[int], limit: int) -> Optional[Tuple[int, int]]:
    """Variant 2: return (first, last), the inclusive bounds of the leftmost longest valid window.

    An empty array gives None. A negative limit raises ValueError.
    """
    _check_limit(limit)
    best = 0
    bounds: Optional[Tuple[int, int]] = None
    for right, length in enumerate(_lengths(nums, limit)):
        if length > best:  # a strict test keeps the leftmost window on a tie
            best = length
            bounds = (right - length + 1, right)
    return bounds


class BoundedWindowStream:
    """Longest valid window over values that arrive one at a time.

    A window is valid when its max minus its min is at most limit.
    A negative limit raises ValueError.
    """

    def __init__(self, limit: int) -> None:
        _check_limit(limit)
        self._limit = limit
        self._seen = 0  # number of values pushed so far
        self._left = 0  # position where the current window starts
        self._best = 0
        self._highs: Deque[Tuple[int, int]] = deque()  # (position, value), values decrease
        self._lows: Deque[Tuple[int, int]] = deque()  # (position, value), values increase

    @property
    def best(self) -> int:
        """Return the longest valid length seen so far, or 0 before the first value."""
        return self._best

    def push(self, value: int) -> int:
        """Add one value. Return the length of the longest valid window that ends at it."""
        highs, lows = self._highs, self._lows
        position = self._seen
        self._seen += 1
        while highs and highs[-1][1] <= value:
            highs.pop()
        highs.append((position, value))
        while lows and lows[-1][1] >= value:
            lows.pop()
        lows.append((position, value))
        while highs[0][1] - lows[0][1] > self._limit:
            older = highs if highs[0][0] < lows[0][0] else lows
            self._left = older.popleft()[0] + 1
        length = position - self._left + 1
        self._best = max(self._best, length)
        return length
