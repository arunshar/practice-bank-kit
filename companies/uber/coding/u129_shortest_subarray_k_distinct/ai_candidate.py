"""u129: shortest subarray with at least k different values, plus variants.

The array functions use one window whose left edge only moves forward, so they
run in linear expected time. The stream keeps at most k + 1 values in memory.
"""

from typing import Dict, Optional, Sequence, Tuple


def _validate_k(k: object) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"k must be a positive integer, got {k!r}")


def shortest_good_bounds(arr: Sequence[int], k: int) -> Optional[Tuple[int, int]]:
    """Return the inclusive bounds of the leftmost shortest good subarray, or None."""
    _validate_k(k)
    counts: Dict[int, int] = {}
    left = 0
    best: Optional[Tuple[int, int]] = None
    for right, value in enumerate(arr):
        counts[value] = counts.get(value, 0) + 1
        if len(counts) >= k:
            if best is None or right - left < best[1] - best[0]:
                best = (left, right)
            outgoing = arr[left]
            counts[outgoing] -= 1
            if counts[outgoing] == 0:
                del counts[outgoing]
            left += 1
    return best


def shortest_good_subarray(arr: Sequence[int], k: int) -> int:
    """Return how many elements the shortest good subarray has, or -1 without one."""
    bounds = shortest_good_bounds(arr, k)
    if bounds is None:
        return -1
    first, last = bounds
    return last - first + 1


def count_good_subarrays(arr: Sequence[int], k: int) -> int:
    """Return the number of subarrays with at least k different values."""
    _validate_k(k)
    counts: Dict[int, int] = {}
    distinct = 0
    left = 0
    total = 0
    for value in arr:
        if value not in counts:
            counts[value] = 0
            distinct += 1
        counts[value] += 1
        while distinct >= k:
            outgoing = arr[left]
            counts[outgoing] -= 1
            if counts[outgoing] == 0:
                distinct -= 1
            left += 1
        total += left
    return total


def count_exactly_k(arr: Sequence[int], k: int) -> int:
    """Return the number of subarrays with exactly k different values."""
    return count_good_subarrays(arr, k) - count_good_subarrays(arr, k + 1)


class ShortestGoodStream:
    """Track the shortest good length over values that arrive one at a time."""

    def __init__(self, k: int) -> None:
        _validate_k(k)
        self._k = k
        self._last_seen: Dict[int, int] = {}  # value -> index of its latest use
        self._position = 0
        self._best = -1

    def push(self, value: int) -> int:
        """Consume one value and return the shortest good length so far, or -1."""
        self._last_seen[value] = self._position
        self._position += 1
        if len(self._last_seen) > self._k:
            del self._last_seen[next(iter(self._last_seen))]
        if len(self._last_seen) == self._k:
            length = self._position - next(iter(self._last_seen.values()))
            if self._best < 0 or length < self._best:
                self._best = length
        return self._best
