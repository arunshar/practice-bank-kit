"""Balanced block deletion.

Remove k neighboring elements so that the even-index sum of the remaining array
equals its odd-index sum. Every function works on the alternating balance, which
is the even-index sum minus the odd-index sum. An array is balanced when this
number is zero.

Removing nums[l:l + k] leaves the prefix in place and moves the suffix left by k.
An even k keeps the parity of every suffix index, and an odd k swaps it, so the
balance of the suffix keeps its sign or changes it.
"""

from collections import deque
from typing import Deque, Dict, Iterator, List, Optional, Sequence, Tuple

NOT_FOUND = -1


def _validate_block_size(k: int, n: Optional[int] = None) -> None:
    """Raise ValueError unless k is an integer from 1 to n (no upper limit if n is None)."""
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError(f"k must be an integer, got {k!r}")
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")
    if n is not None and k > n:
        raise ValueError(f"k must be at most {n}, got {k}")


def _sign(index: int) -> int:
    """Return +1 for an even index and -1 for an odd index."""
    return -1 if index % 2 else 1


def alternating_prefix(nums: Sequence[int]) -> List[int]:
    """Return the len(nums) + 1 prefix balances, starting with 0."""
    prefix = [0]
    for i, value in enumerate(nums):
        prefix.append(prefix[-1] + _sign(i) * value)
    return prefix


def _iter_balanced_starts(nums: Sequence[int], k: int, stop: int) -> Iterator[int]:
    """Yield the balanced starts in range(stop) from left to right."""
    prefix = alternating_prefix(nums)
    total = prefix[-1]
    shift = _sign(k)
    for start in range(stop):
        if prefix[start] + shift * (total - prefix[start + k]) == 0:
            yield start


def balanced_block_starts(nums: Sequence[int], k: int) -> List[int]:
    """Return every balanced start in increasing order. O(n) time and space."""
    n = len(nums)
    _validate_block_size(k, n)
    return list(_iter_balanced_starts(nums, k, n - k + 1))


def smallest_balanced_block(
    nums: Sequence[int], k: int, allow_full_deletion: bool = True
) -> int:
    """Return the smallest balanced start, or -1 when there is none.

    Deleting the whole array leaves an empty, balanced remainder. Pass
    allow_full_deletion=False to reject that case. O(n) time and space.
    """
    n = len(nums)
    _validate_block_size(k, n)
    stop = n - k + 1 if allow_full_deletion else n - k
    return next(_iter_balanced_starts(nums, k, stop), NOT_FOUND)


def smallest_balanced_block_constant_space(nums: Sequence[int], k: int) -> int:
    """Return the smallest balanced start, or -1, with O(1) extra space.

    The function keeps the balance on each side of the block and updates both
    numbers as the block slides right. O(n - k + 1) time.
    """
    n = len(nums)
    _validate_block_size(k, n)
    shift = _sign(k)

    left = 0
    right = 0
    for i in range(k, n):
        right += _sign(i) * nums[i]

    for start in range(n - k + 1):
        if left + shift * right == 0:
            return start
        if start + k < n:
            sign = _sign(start)
            left += sign * nums[start]
            right -= sign * nums[start + k]
    return NOT_FOUND


def count_balanced_blocks(nums: Sequence[int], k: int = 1) -> int:
    """Return the number of balanced starts. The default k is a single deletion."""
    return len(balanced_block_starts(nums, k))


def shortest_balanced_block(nums: Sequence[int]) -> Optional[Tuple[int, int]]:
    """Return (start, length) of the shortest balanced block for a free k.

    The smallest start wins among blocks of equal length. The whole array may be
    deleted, so only an empty array returns None. Expected O(n) time, O(n) space.
    """
    n = len(nums)
    prefix = alternating_prefix(nums)
    total = prefix[n]
    # Nearest block end to the right for each prefix balance, split by end parity.
    nearest_end: List[Dict[int, int]] = [{}, {}]
    best: Optional[Tuple[int, int]] = None

    for start in reversed(range(n)):
        nearest_end[(start + 1) % 2][prefix[start + 1]] = start + 1
        same, other = nearest_end[start % 2], nearest_end[(start + 1) % 2]
        even_end = same.get(total + prefix[start])
        odd_end = other.get(total - prefix[start])
        for end in (even_end, odd_end):
            if end is not None and (best is None or end - start < best[1]):
                best = (start, end - start)
    return best


class BalancedBlockStream:
    """Report the smallest balanced start while values arrive one at a time.

    The test for a block is prefix[l] - shift * prefix[l + k] == -shift * total.
    The left side never changes once the block has arrived, so the first start
    for each left side is kept in a dictionary. append and answer both take
    expected O(1) time.
    """

    def __init__(self, k: int) -> None:
        _validate_block_size(k)
        self._k = k
        self._shift = _sign(k)
        self._size = 0
        self._total = 0
        self._recent: Deque[int] = deque([0], maxlen=k + 1)
        self._first_start: Dict[int, int] = {}

    def append(self, value: int) -> None:
        """Add the next value of the stream."""
        self._total += _sign(self._size) * value
        self._size += 1
        self._recent.append(self._total)
        if self._size >= self._k:
            key = self._recent[0] - self._shift * self._total
            self._first_start.setdefault(key, self._size - self._k)

    def answer(self) -> int:
        """Return the smallest balanced start so far, or -1 when there is none."""
        if self._size < self._k:
            raise ValueError(f"need at least {self._k} values, got {self._size}")
        return self._first_start.get(-self._shift * self._total, NOT_FOUND)
