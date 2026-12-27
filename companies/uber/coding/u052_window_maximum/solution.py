"""u052: maximum of every window of size k, plus the variants from question.md."""
from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple


def _check_window(length: int, k: int) -> None:
    """Raise ValueError for a window size that the assumptions in question.md reject."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if length and k > length:
        raise ValueError("k must not be larger than len(nums)")


def max_sliding_window(nums: Sequence[int], k: int) -> List[int]:
    """Return the maximum of every window of k neighbouring elements, left to right.

    Return [] for an empty array. Raise ValueError when k < 1, or when k is larger
    than a non-empty array.
    """
    # The front index holds the window maximum. Time O(n), extra space O(k) besides the output.
    _check_window(len(nums), k)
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
    """Return the same list as max_sliding_window, with the same errors.

    This is the simple reference version, and it does not need to be fast.
    """
    _check_window(len(nums), k)
    # Time O((n - k + 1) * k).
    return [max(nums[start:start + k]) for start in range(len(nums) - k + 1)]


def min_sliding_window(nums: Sequence[int], k: int) -> List[int]:
    """Return the minimum of every window of k neighbouring elements, left to right.

    The edge cases and errors match max_sliding_window.
    """
    # The minimum is the negated maximum of the negated values.
    return [-value for value in max_sliding_window([-value for value in nums], k)]


class SlidingWindowMax:
    """Report the maximum of the last k values of a stream.

    Raise ValueError when k < 1.
    """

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
        while self._candidates and self._candidates[-1][1] <= value:
            self._candidates.pop()
        self._candidates.append((position, value))
        if self._candidates[0][0] <= position - self._k:
            self._candidates.popleft()
        return self._candidates[0][1] if self._seen >= self._k else None


class TimeWindowMax:
    """Report the maximum of the events in the last `duration` time units.

    The window at time t covers timestamps greater than t - duration and at most t.
    Raise ValueError when duration <= 0.
    """

    def __init__(self, duration: int) -> None:
        if duration <= 0:
            raise ValueError("duration must be positive")
        self._duration = duration
        self._clock: Optional[int] = None  # the latest time seen in any call
        self._candidates: Deque[Tuple[int, int]] = deque()  # (timestamp, value)

    def _advance(self, now: int) -> None:
        """Move the clock to now and drop every candidate that has left the window."""
        if self._clock is not None and now < self._clock:
            raise ValueError("time must not go backwards")
        self._clock = now
        # Several events can expire at once, so this is a loop.
        while self._candidates and self._candidates[0][0] <= now - self._duration:
            self._candidates.popleft()

    def push(self, timestamp: int, value: int) -> int:
        """Record one event and return the maximum of the window that ends at timestamp.

        Raise ValueError, and change nothing, when timestamp is earlier than a time
        that was already used in push or current.
        """
        self._advance(timestamp)
        while self._candidates and self._candidates[-1][1] <= value:
            self._candidates.pop()
        self._candidates.append((timestamp, value))
        return self._candidates[0][1]

    def current(self, now: int) -> Optional[int]:
        """Return the maximum of the window that ends at now, or None when it is empty.

        Raise ValueError, and change nothing, when now is earlier than a time that was
        already used in push or current.
        """
        self._advance(now)
        return self._candidates[0][1] if self._candidates else None


def max_sliding_window_plain(nums: Sequence[int], k: int) -> List[int]:
    """Return the same list as max_sliding_window, with the same errors.

    Use only ordinary lists and index access.
    """
    # Cut the array into blocks of k elements. A window of k elements touches at most two
    # blocks, so its maximum is the larger of a block suffix maximum and a block prefix maximum.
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
