"""u129: shortest block that holds k or more different values, plus variants."""

from collections import OrderedDict
from typing import Dict, Optional, Sequence, Tuple


def _check_k(k: object) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"k must be an integer of at least 1, got {k!r}")


def _remove(counts: Dict[int, int], value: int) -> None:
    """Take one copy of value out of the window counts."""
    counts[value] -= 1
    if counts[value] == 0:
        del counts[value]  # len(counts) must equal the number of different values.


def shortest_good_bounds(arr: Sequence[int], k: int) -> Optional[Tuple[int, int]]:
    """Variant 1: return (first, last), the inclusive 0-based bounds of a shortest good subarray.

    A subarray is good when it holds at least k different values. Return the leftmost
    one on a tie and None when there is none. Raise ValueError when k is below 1.
    """
    _check_k(k)
    counts: Dict[int, int] = {}
    left = 0
    best: Optional[Tuple[int, int]] = None
    for right, value in enumerate(arr):
        counts[value] = counts.get(value, 0) + 1
        while len(counts) >= k:
            # Record first, because removing arr[left] can make the window bad.
            if best is None or right - left < best[1] - best[0]:
                best = (left, right)
            _remove(counts, arr[left])
            left += 1
    return best


def shortest_good_subarray(arr: Sequence[int], k: int) -> int:
    """Return how many elements the shortest good subarray has, or -1 without one.

    A subarray is good when it holds at least k different values. Raise ValueError when k is below 1.
    """
    bounds = shortest_good_bounds(arr, k)
    return -1 if bounds is None else bounds[1] - bounds[0] + 1


def count_good_subarrays(arr: Sequence[int], k: int) -> int:
    """Variant 2: return the number of subarrays with at least k different values.

    Raise ValueError when k is below 1.
    """
    _check_k(k)
    counts: Dict[int, int] = {}
    left = 0
    total = 0
    for value in arr:
        counts[value] = counts.get(value, 0) + 1
        while len(counts) >= k:
            _remove(counts, arr[left])
            left += 1
        # The starts 0..left - 1 are good for this right end, and no later start is.
        total += left
    return total


def count_exactly_k(arr: Sequence[int], k: int) -> int:
    """Variant 3: return the number of subarrays with exactly k different values.

    Raise ValueError when k is below 1.
    """
    return count_good_subarrays(arr, k) - count_good_subarrays(arr, k + 1)


class ShortestGoodStream:
    """Variant 4: shortest good length over values that arrive one at a time.

    The memory may depend on k, and it may not grow with the number of values.
    Raise ValueError when k is below 1.
    """

    def __init__(self, k: int) -> None:
        _check_k(k)
        self._k = k
        # Value -> index of its latest use, ordered from the oldest use to the newest.
        self._last_seen: "OrderedDict[int, int]" = OrderedDict()
        self._index = -1
        self._best = -1

    def push(self, value: int) -> int:
        """Add one value. Return the shortest good length so far, or -1 if there is none."""
        # The map holds at most k + 1 values at any moment.
        self._index += 1
        self._last_seen[value] = self._index
        self._last_seen.move_to_end(value)
        if len(self._last_seen) > self._k:
            self._last_seen.popitem(last=False)
        if len(self._last_seen) == self._k:
            # The shortest good subarray that ends here starts at the oldest of the
            # k latest uses.
            start = next(iter(self._last_seen.values()))
            length = self._index - start + 1
            if self._best == -1 or length < self._best:
                self._best = length
        return self._best
