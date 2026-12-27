"""l017: Maximum subarray sum."""

from __future__ import annotations

from typing import Iterable, Iterator, NamedTuple, Optional


def _check_int(value: object, what: str) -> None:
    """Reject anything that is not a plain integer. A bool is a subclass of int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer, got {value!r}")


def _checked(nums: Iterable[int]) -> Iterator[int]:
    """Yield each number after checking it, and reject an empty input."""
    empty = True
    for value in nums:
        _check_int(value, "every entry")
        empty = False
        yield value
    if empty:
        raise ValueError("nums must not be empty")


def max_subarray_sum(nums: Iterable[int]) -> int:
    """Return the largest sum of a nonempty block of neighboring entries.

    Raise ValueError for an empty input or an entry that is not an integer.
    """
    best: Optional[int] = None
    current = 0  # best sum of a block that ends at the previous entry
    for value in _checked(nums):
        # The first entry starts a block. Later entries extend or restart.
        current = value if best is None else max(value, current + value)
        best = current if best is None else max(best, current)
    assert best is not None  # _checked raised if there was no entry
    return best


def max_subarray_range(nums: Iterable[int]) -> tuple[int, int, int]:
    """Return (best_sum, start, end) for a block with the largest sum.

    Both indices are included. Among equal sums, return the smallest start,
    and then the smallest end. Raise ValueError for an empty input or an
    entry that is not an integer.
    """
    best: Optional[tuple[int, int, int]] = None
    current = 0
    current_start = 0
    for index, value in enumerate(_checked(nums)):
        if current >= 0:
            # A zero sum does not hurt, and keeping it gives the smaller start.
            current += value
        else:
            current = value
            current_start = index
        # The strict comparison keeps the smaller end.
        if best is None or current > best[0]:
            best = (current, current_start, index)
    assert best is not None
    return best


def max_circular_subarray_sum(nums: Iterable[int]) -> int:
    """Return the largest block sum when the last entry is next to the first.

    The block is nonempty and uses each entry at most once. Raise ValueError
    for an empty input or an entry that is not an integer.
    """
    total = 0
    high = low = 0  # largest and smallest sum of a block ending here
    best_high: Optional[int] = None
    best_low = 0
    for value in _checked(nums):
        total += value
        if best_high is None:
            high = low = best_high = best_low = value
        else:
            high = max(value, high + value)
            low = min(value, low + value)
            best_high = max(best_high, high)
            best_low = min(best_low, low)
    assert best_high is not None
    if best_high < 0:
        # Every entry is negative. Removing the lowest block would leave nothing.
        return best_high
    # A wrapping block is the whole circle without one middle block.
    return max(best_high, total - best_low)


class _Summary(NamedTuple):
    """Everything that a neighbor needs to know about one block of entries."""

    total: int
    prefix: int  # best sum of a nonempty block that starts at the left edge
    suffix: int  # best sum of a nonempty block that ends at the right edge
    best: int


def _leaf(value: int) -> _Summary:
    return _Summary(value, value, value, value)


def _join(left: _Summary, right: _Summary) -> _Summary:
    """Summarize two neighboring blocks. The order of the arguments matters."""
    return _Summary(
        left.total + right.total,
        max(left.prefix, left.total + right.prefix),
        max(right.suffix, right.total + left.suffix),
        max(left.best, right.best, left.suffix + right.prefix),
    )


def _join_optional(
    left: Optional[_Summary], right: Optional[_Summary]
) -> Optional[_Summary]:
    """Join two summaries, where None stands for no entries."""
    if left is None:
        return right
    if right is None:
        return left
    return _join(left, right)


class RangeBestSum:
    """Answer largest-block-sum questions on a list whose numbers can change."""

    def __init__(self, nums: Iterable[int]) -> None:
        """Copy the numbers. Raise ValueError if empty or not all integers."""
        leaves = [_leaf(value) for value in _checked(nums)]
        self._size = len(leaves)
        # Leaves sit at size .. 2 * size - 1, and node i covers 2i and 2i + 1.
        self._tree = leaves + leaves  # the first half is overwritten below
        for node in range(self._size - 1, 0, -1):
            self._tree[node] = _join(self._tree[2 * node], self._tree[2 * node + 1])

    def _check_index(self, index: int) -> None:
        _check_int(index, "an index")
        if not 0 <= index < self._size:
            raise ValueError(f"index {index} is outside 0..{self._size - 1}")

    def set(self, index: int, value: int) -> None:
        """Replace the number at index. Raise ValueError for a bad argument."""
        self._check_index(index)
        _check_int(value, "the new value")
        node = index + self._size
        self._tree[node] = _leaf(value)
        node //= 2
        while node >= 1:
            self._tree[node] = _join(self._tree[2 * node], self._tree[2 * node + 1])
            node //= 2

    def best(self, start: int, end: int) -> int:
        """Return the largest sum of a nonempty block inside start..end.

        Both ends are included. Raise ValueError for a bad index or for
        start > end.
        """
        self._check_index(start)
        self._check_index(end)
        if start > end:
            raise ValueError("start must not be larger than end")
        left: Optional[_Summary] = None  # grows to the right
        right: Optional[_Summary] = None  # grows to the left
        low, high = start + self._size, end + self._size + 1
        while low < high:
            if low % 2 == 1:
                left = _join_optional(left, self._tree[low])
                low += 1
            if high % 2 == 1:
                high -= 1
                right = _join_optional(self._tree[high], right)
            low //= 2
            high //= 2
        answer = _join_optional(left, right)
        assert answer is not None  # the range holds at least one entry
        return answer.best
