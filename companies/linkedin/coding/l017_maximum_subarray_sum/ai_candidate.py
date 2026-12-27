"""Maximum subarray sum, with range, circular and updatable variants.

The three functions use Kadane's algorithm in one pass with constant extra
space. RangeBestSum is an iterative segment tree with O(log n) updates and
queries.
"""

from __future__ import annotations

from typing import Iterable, Iterator, NamedTuple


def _require_int(value: object, name: str) -> None:
    """Raise ValueError unless value is a plain int (bool is rejected)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _validated(nums: Iterable[int]) -> Iterator[int]:
    """Yield the numbers one by one, raising ValueError on bad input."""
    count = 0
    for value in nums:
        _require_int(value, "every entry")
        count += 1
        yield value
    if count == 0:
        raise ValueError("nums must not be empty")


def max_subarray_sum(nums: Iterable[int]) -> int:
    """Return the largest sum of a nonempty contiguous block."""
    stream = _validated(nums)
    best = current = next(stream)
    for value in stream:
        current = max(value, current + value)
        best = max(best, current)
    return best


def max_subarray_range(nums: Iterable[int]) -> tuple[int, int, int]:
    """Return (best_sum, start, end) with both indices included.

    Ties go to the smallest start, and then to the smallest end.
    """
    stream = _validated(nums)
    best_sum = current = next(stream)
    best_start = best_end = current_start = 0
    for index, value in enumerate(stream, start=1):
        if current > 0:
            current += value
        else:
            current = value
            current_start = index
        if current > best_sum:
            best_sum = current
            best_start, best_end = current_start, index
    return best_sum, best_start, best_end


def max_circular_subarray_sum(nums: Iterable[int]) -> int:
    """Return the largest block sum when the list is treated as a circle.

    A block either lies inside the list, or wraps around the end. A wrapping
    block is the whole list minus one inner block, so its best sum is the
    total minus the smallest block sum.
    """
    stream = _validated(nums)
    first = next(stream)
    total = first
    current_max = best_max = first
    current_min = best_min = first
    for value in stream:
        total += value
        current_max = max(value, current_max + value)
        best_max = max(best_max, current_max)
        current_min = min(value, current_min + value)
        best_min = min(best_min, current_min)
    # With only negative numbers, the wrapping block would be empty.
    if total < 0:
        return best_max
    return max(best_max, total - best_min)


class _Node(NamedTuple):
    """Summary of one contiguous stretch of the list."""

    total: int
    prefix: int
    suffix: int
    best: int


_NEG_INF = -(10**18)
_EMPTY = _Node(0, _NEG_INF, _NEG_INF, _NEG_INF)


def _merge(left: _Node, right: _Node) -> _Node:
    """Combine the summaries of two adjacent stretches, left before right."""
    return _Node(
        total=left.total + right.total,
        prefix=max(left.prefix, left.total + right.prefix),
        suffix=max(right.suffix, right.total + left.suffix),
        best=max(left.best, right.best, left.suffix + right.prefix),
    )


class RangeBestSum:
    """Largest block sum over any index range, with point updates."""

    def __init__(self, nums: Iterable[int]) -> None:
        """Build the tree in O(n) from a copy of the numbers."""
        leaves = [_Node(value, value, value, value) for value in _validated(nums)]
        self._size = len(leaves)
        self._tree = [_EMPTY] * self._size + leaves
        for node in range(self._size - 1, 0, -1):
            self._pull(node)

    def _pull(self, node: int) -> None:
        """Recompute one inner node from its two children."""
        self._tree[node] = _merge(self._tree[2 * node], self._tree[2 * node + 1])

    def _require_index(self, index: int) -> None:
        _require_int(index, "index")
        if not 0 <= index < self._size:
            raise ValueError(f"index {index} is out of range")

    def set(self, index: int, value: int) -> None:
        """Replace the number at index in O(log n)."""
        self._require_index(index)
        _require_int(value, "value")
        node = index + self._size
        self._tree[node] = _Node(value, value, value, value)
        node //= 2
        while node >= 1:
            self._pull(node)
            node //= 2

    def best(self, start: int, end: int) -> int:
        """Return the largest block sum inside start..end, both included."""
        self._require_index(start)
        self._require_index(end)
        if start > end:
            raise ValueError("start must not be larger than end")
        left, right = _EMPTY, _EMPTY
        low, high = start + self._size, end + self._size + 1
        while low < high:
            if low % 2 == 1:
                left = _merge(left, self._tree[low])
                low += 1
            if high % 2 == 1:
                high -= 1
                right = _merge(self._tree[high], right)
            low //= 2
            high //= 2
        return _merge(left, right).best
