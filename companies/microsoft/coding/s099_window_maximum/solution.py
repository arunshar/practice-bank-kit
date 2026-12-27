"""s099: maximum of every window of size k, with three practice variants."""
from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple


def _check_window(length: int, k: int) -> None:
    """Raise ValueError for a window size that the assumptions in question.md reject."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if length and k > length:
        raise ValueError("k must not be larger than len(nums)")


def max_sliding_window(nums: Sequence[int], k: int) -> List[int]:
    """Return the maximum of every window of k neighboring elements, left to right.

    Return [] for an empty array. Raise ValueError when k < 1, or when k is larger than
    a non-empty array.
    """
    _check_window(len(nums), k)
    # A deque of indices whose values strictly decrease from front to back. The front is
    # the maximum of the current window. Time O(n), extra space O(k) besides the output.
    candidates: Deque[int] = deque()  # indices, oldest first, values strictly decreasing
    result: List[int] = []
    for i, value in enumerate(nums):
        # An older value that is not larger leaves the window first, so it can never win again.
        while candidates and nums[candidates[-1]] <= value:
            candidates.pop()
        candidates.append(i)
        # The window is [i - k + 1, i]. At most one index expires per step.
        if candidates[0] <= i - k:
            candidates.popleft()
        if i >= k - 1:
            result.append(nums[candidates[0]])
    return result


def max_sliding_window_brute(nums: Sequence[int], k: int) -> List[int]:
    """Return the same list as max_sliding_window, with the most direct method."""
    _check_window(len(nums), k)
    # Scan every window in full. Time O((n - k + 1) * k).
    return [max(nums[start:start + k]) for start in range(len(nums) - k + 1)]


def min_sliding_window(nums: Sequence[int], k: int) -> List[int]:
    """Variant 1: return the minimum of every window, with the same rules for k."""
    # The minimum is the negated maximum of the negated values.
    return [-value for value in max_sliding_window([-value for value in nums], k)]


class SlidingWindowMax:
    """Variant 2: the maximum of the last k values of a stream.

    Raise ValueError when k < 1. The object stores at most k of the values.
    """

    # Each push costs amortized O(1) time.
    def __init__(self, k: int) -> None:
        if k < 1:
            raise ValueError("k must be at least 1")
        self._k = k
        self._seen = 0  # number of values pushed so far
        self._candidates: Deque[Tuple[int, int]] = deque()  # (position, value)

    def push(self, value: int) -> Optional[int]:
        """Add one value. Return the window maximum, or None before k values have arrived."""
        position = self._seen
        self._seen += 1
        # Expire before adding, so that no more than k pairs are ever stored.
        if self._candidates and self._candidates[0][0] <= position - self._k:
            self._candidates.popleft()
        while self._candidates and self._candidates[-1][1] <= value:
            self._candidates.pop()
        self._candidates.append((position, value))
        return self._candidates[0][1] if self._seen >= self._k else None


def max_sliding_window_arrays(nums: Sequence[int], k: int) -> List[int]:
    """Variant 3: return the same list as max_sliding_window, using only plain lists."""
    # Cut the array into blocks of k elements. A window of k elements touches at most two
    # blocks, so its maximum is the larger of a block suffix maximum and a block prefix
    # maximum. Time O(n), extra space O(n).
    n = len(nums)
    _check_window(n, k)
    if n == 0:
        return []
    prefix = list(nums)  # prefix[i]: maximum from the start of i's block through i
    for i in range(1, n):
        if i % k != 0:
            prefix[i] = max(prefix[i - 1], nums[i])
    suffix = list(nums)  # suffix[i]: maximum from i through the end of i's block
    for i in range(n - 2, -1, -1):
        if (i + 1) % k != 0:
            suffix[i] = max(suffix[i + 1], nums[i])
    return [max(suffix[i], prefix[i + k - 1]) for i in range(n - k + 1)]
