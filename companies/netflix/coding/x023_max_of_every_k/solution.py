"""x023: maximum of every k neighbors."""
from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple


def _check_block(length: int, k: int) -> None:
    """Raise ValueError for a block size that the assumptions in question.md reject."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if length and k > length:
        raise ValueError("k must not be larger than len(nums)")


def max_of_every_k(nums: Sequence[int], k: int) -> List[int]:
    """Return the maximum of every block of k neighboring elements, left to right.

    An empty list gives []. Raise ValueError when k < 1, or when nums is not empty and
    k > len(nums).
    """
    # Time O(n), extra space O(k) besides the output.
    _check_block(len(nums), k)
    candidates: Deque[int] = deque()  # indices, oldest first, values strictly decreasing
    result: List[int] = []
    for i, value in enumerate(nums):
        # An older value that is not larger leaves the window first, so the new value covers it.
        while candidates and nums[candidates[-1]] <= value:
            candidates.pop()
        candidates.append(i)
        # The window is [i - k + 1, i]. At most one index expires per step.
        if candidates[0] <= i - k:
            candidates.popleft()
        if i >= k - 1:
            result.append(nums[candidates[0]])
    return result


def max_of_every_k_direct(nums: Sequence[int], k: int) -> List[int]:
    """Return the same result as max_of_every_k in the shortest obvious way. It may be slow."""
    # Time O((n - k + 1) * k).
    _check_block(len(nums), k)
    return [max(nums[start:start + k]) for start in range(len(nums) - k + 1)]


def min_of_every_k(nums: Sequence[int], k: int) -> List[int]:
    """Return the minimum of every block of k neighboring elements, left to right.

    The rules for an empty list and for a bad k are the same as in max_of_every_k.
    """
    # The minimum is the negated maximum of the negated values.
    return [-value for value in max_of_every_k([-value for value in nums], k)]


def max_positions_of_every_k(nums: Sequence[int], k: int) -> List[int]:
    """Return the index in nums of the maximum of every block of k neighbors, left to right.

    When the maximum occurs more than once in a block, return its smallest index. The rules for
    an empty list and for a bad k are the same as in max_of_every_k.
    """
    _check_block(len(nums), k)
    candidates: Deque[int] = deque()  # indices, oldest first, values never increasing
    result: List[int] = []
    for i, value in enumerate(nums):
        # The strict comparison keeps an older equal value, so the front is the earliest maximum.
        while candidates and nums[candidates[-1]] < value:
            candidates.pop()
        candidates.append(i)
        if candidates[0] <= i - k:
            candidates.popleft()
        if i >= k - 1:
            result.append(candidates[0])
    return result


class LastKMax:
    """Report the maximum of the last k values of a stream.

    Raise ValueError when k < 1. The object stores at most k of the values.
    """

    def __init__(self, k: int) -> None:
        if k < 1:
            raise ValueError("k must be at least 1")
        self._k = k
        self._seen = 0  # number of values pushed so far
        self._candidates: Deque[Tuple[int, int]] = deque()  # (position, value)

    def push(self, value: int) -> Optional[int]:
        """Add one value. Return the maximum of the last k values, or None before k values arrive."""
        position = self._seen
        self._seen += 1
        while self._candidates and self._candidates[-1][1] <= value:
            self._candidates.pop()
        # Expire before appending, so that the object never holds more than k values.
        if self._candidates and self._candidates[0][0] <= position - self._k:
            self._candidates.popleft()
        self._candidates.append((position, value))
        return self._candidates[0][1] if self._seen >= self._k else None


def max_of_every_k_lists_only(nums: Sequence[int], k: int) -> List[int]:
    """Return the same result as max_of_every_k with only lists and plain variables.

    It must stay fast when k is large.
    """
    # Cut the list into chunks of k elements. A window of k elements touches at most two chunks,
    # so its maximum is the larger of one chunk suffix maximum and one chunk prefix maximum.
    n = len(nums)
    _check_block(n, k)
    if n == 0:
        return []
    prefix = list(nums)  # prefix[i]: maximum from the start of i's chunk through i
    for i in range(1, n):
        if i % k != 0:
            prefix[i] = max(prefix[i - 1], nums[i])
    suffix = list(nums)  # suffix[i]: maximum from i through the end of i's chunk
    for i in range(n - 2, -1, -1):
        if (i + 1) % k != 0:
            suffix[i] = max(suffix[i + 1], nums[i])
    return [max(suffix[i], prefix[i + k - 1]) for i in range(n - k + 1)]
