"""Sliding window maximum: array, streaming and plain-array versions.

Every function returns one value per full window, ordered from left to right.
All versions except max_sliding_window_brute run in O(n) time.
"""
from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple


def _validate(length: int, k: int) -> None:
    """Raise ValueError when k is not a usable window size for this array."""
    if k < 1:
        raise ValueError("k must be a positive integer")
    if length > 0 and k > length:
        raise ValueError("k must not exceed the length of nums")


def max_sliding_window(nums: Sequence[int], k: int) -> List[int]:
    """Return the maximum of every window of size k using a monotonic deque."""
    _validate(len(nums), k)
    window: Deque[int] = deque()  # indices, with decreasing values
    result: List[int] = []
    for right, value in enumerate(nums):
        left = right - k + 1
        if window and window[0] < left:
            window.popleft()
        while window and nums[window[-1]] <= value:
            window.pop()
        window.append(right)
        if left >= 0:
            result.append(nums[window[0]])
    return result


def max_sliding_window_brute(nums: Sequence[int], k: int) -> List[int]:
    """Return the maximum of every window of size k by scanning each window."""
    _validate(len(nums), k)
    return [max(nums[left:left + k]) for left in range(len(nums) - k + 1)]


def min_sliding_window(nums: Sequence[int], k: int) -> List[int]:
    """Return the minimum of every window of size k by carrying the minimum forward."""
    _validate(len(nums), k)
    if not nums:
        return []
    current = min(nums[:k])
    result: List[int] = [current]
    for right in range(k, len(nums)):
        if nums[right] <= current:
            current = nums[right]
        elif nums[right - k] == current:
            current = min(nums[right - k + 1:right + 1])
        result.append(current)
    return result


class SlidingWindowMax:
    """Track the maximum of the last k values of a stream.

    Each push takes amortized O(1) time, and at most k values are stored.
    """

    def __init__(self, k: int) -> None:
        if k < 1:
            raise ValueError("k must be a positive integer")
        self._k = k
        self._count = 0
        self._candidates: Deque[Tuple[int, int]] = deque()  # (arrival number, value)

    def push(self, value: int) -> Optional[int]:
        """Add a value and return the window maximum, or None until k values have arrived."""
        self._count += 1
        while self._candidates and self._candidates[-1][1] <= value:
            self._candidates.pop()
        self._candidates.append((self._count, value))
        if self._candidates[0][0] < self._count - self._k:
            self._candidates.popleft()
        if self._count < self._k:
            return None
        return self._candidates[0][1]


def max_sliding_window_blocks(nums: Sequence[int], k: int) -> List[int]:
    """Return the maximum of every window of size k using block prefix and suffix maxima.

    The array is cut into blocks of k elements. A window touches at most two blocks, so its
    maximum is the larger of one suffix maximum and one prefix maximum.
    """
    n = len(nums)
    _validate(n, k)
    if n == 0:
        return []
    prefix = list(nums)
    suffix = list(nums)
    for start in range(0, n - k + 1, k):
        end = start + k
        for i in range(start + 1, end):
            prefix[i] = max(prefix[i - 1], nums[i])
        for i in range(end - 2, start - 1, -1):
            suffix[i] = max(suffix[i + 1], nums[i])
    return [max(suffix[left], prefix[left + k - 1]) for left in range(n - k + 1)]
