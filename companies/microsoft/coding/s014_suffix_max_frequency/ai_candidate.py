"""s014: how often the maximum of each queried suffix occurs, with three variants.

The base problem uses one right-to-left scan and constant-time lookups. The growing
list keeps a monotonic stack, and the updatable list uses an iterative segment tree.
"""
from __future__ import annotations

from bisect import bisect_left
from typing import Iterable, Sequence


def _suffix_counts(nums: Sequence[int]) -> list[int]:
    """Return a table whose entry i is the count of max(nums[i:]) in nums[i:]."""
    counts = [0] * len(nums)
    best: int | None = None
    count = 0
    for i in reversed(range(len(nums))):
        if best is None or nums[i] > best:
            best, count = nums[i], 1
        elif nums[i] == best:
            count += 1
        counts[i] = count
    return counts


def count_suffix_max(nums: Sequence[int], query: Sequence[int]) -> list[int]:
    """Return one count per query position, and raise ValueError for an invalid one."""
    return count_suffix_max_with_policy(nums, query, "raise")


def count_suffix_max_with_policy(
    nums: Sequence[int],
    query: Sequence[int],
    on_invalid: str = "raise",
    sentinel: int = -1,
) -> list[int]:
    """Answer the queries, and treat invalid positions as on_invalid says.

    "raise" raises ValueError, "skip" leaves the position out of the result, and
    "sentinel" reports the sentinel value for it.
    """
    counts = _suffix_counts(nums)
    answers: list[int] = []
    for idx in query:
        if 0 <= idx < len(nums):
            answers.append(counts[idx])
        elif on_invalid == "skip":
            continue
        elif on_invalid == "sentinel":
            answers.append(sentinel)
        elif on_invalid == "raise":
            raise ValueError(f"query position {idx} is out of range")
        else:
            raise ValueError(f"unknown on_invalid policy: {on_invalid!r}")
    return answers


class GrowingSuffixMax:
    """An append-only list that answers suffix queries between appends."""

    def __init__(self, nums: Iterable[int] = ()) -> None:
        self._length = 0
        # Positions on a non-increasing stack, with their negated values alongside.
        # The negated values ascend, so both lists support binary search.
        self._positions: list[int] = []
        self._negated: list[int] = []
        for value in nums:
            self.append(value)

    def __len__(self) -> int:
        return self._length

    def append(self, value: int) -> None:
        """Add value at the end, in amortized constant time."""
        while self._negated and self._negated[-1] > -value:
            self._negated.pop()
            self._positions.pop()
        self._positions.append(self._length)
        self._negated.append(-value)
        self._length += 1

    def query(self, idx: int) -> int:
        """Count the maximum of the suffix that starts at idx, in logarithmic time."""
        if not 0 <= idx < self._length:
            raise ValueError(f"position {idx} is out of range")
        first = bisect_left(self._positions, idx)
        # The run of equal values ends before the first entry above -maximum.
        end = bisect_left(self._negated, self._negated[first] + 0.5)
        return end - first


class RangeMaxCounter:
    """A fixed-length list with point updates and half-open range queries."""

    def __init__(self, nums: Sequence[int]) -> None:
        self._size = len(nums)
        # Leaves occupy _size to 2 * _size - 1. Each node holds (maximum, count).
        self._tree: list[tuple[int, int]] = [(0, 0)] * self._size
        self._tree += [(value, 1) for value in nums]
        for node in range(self._size - 1, 0, -1):
            self._tree[node] = self._merge(self._tree[2 * node], self._tree[2 * node + 1])

    @staticmethod
    def _merge(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
        """Combine the summaries of two disjoint parts."""
        if a[0] == b[0]:
            return a[0], a[1] + b[1]
        return max(a, b)

    def update(self, idx: int, value: int) -> None:
        """Replace the value at idx and refresh the summaries above it."""
        if not 0 <= idx < self._size:
            raise ValueError(f"position {idx} is out of range")
        node = idx + self._size
        self._tree[node] = (value, 1)
        node //= 2
        while node >= 1:
            merged = self._merge(self._tree[2 * node], self._tree[2 * node + 1])
            if merged[0] == self._tree[node][0]:
                break  # The ancestors are already up to date.
            self._tree[node] = merged
            node //= 2

    def query(self, left: int, right: int) -> int:
        """Count the maximum of the values at positions left to right - 1."""
        if not 0 <= left < right <= self._size:
            raise ValueError(f"range [{left}, {right}) is empty or out of range")
        best: tuple[int, int] | None = None
        lo, hi = left + self._size, right + self._size
        while lo < hi:
            if lo % 2 == 1:
                best = self._tree[lo] if best is None else self._merge(best, self._tree[lo])
                lo += 1
            if hi % 2 == 1:
                hi -= 1
                best = self._tree[hi] if best is None else self._merge(best, self._tree[hi])
            lo //= 2
            hi //= 2
        assert best is not None
        return best[1]
