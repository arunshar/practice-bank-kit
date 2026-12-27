"""s014: count of the maximum value in each queried suffix, with three variants."""
from __future__ import annotations

from bisect import bisect_left
from typing import Iterable, Sequence


def _suffix_counts(nums: Sequence[int]) -> list[int]:
    """counts[i] is how often max(nums[i:]) occurs in nums[i:]."""
    counts = [0] * len(nums)
    best = 0    # Only read when count > 0, so the start value never matters.
    count = 0
    for i in range(len(nums) - 1, -1, -1):
        value = nums[i]
        if count == 0 or value > best:
            best, count = value, 1      # A new maximum appears once so far.
        elif value == best:
            count += 1                  # One more copy of the same maximum.
        counts[i] = count               # A smaller value changes nothing.
    return counts


def count_suffix_max(nums: Sequence[int], query: Sequence[int]) -> list[int]:
    """Return, for each idx in query, how often max(nums[idx:]) occurs in nums[idx:].

    Raise ValueError when an idx is outside 0 <= idx < len(nums).
    """
    return count_suffix_max_with_policy(nums, query, "raise")


def count_suffix_max_with_policy(
    nums: Sequence[int],
    query: Sequence[int],
    on_invalid: str = "raise",
    sentinel: int = -1,
) -> list[int]:
    """Answer the queries as count_suffix_max does, with a rule for invalid positions.

    on_invalid is "raise" (raise ValueError), "skip" (leave the query out of the
    result) or "sentinel" (put sentinel in the result). Any other value raises
    ValueError.
    """
    if on_invalid not in ("raise", "skip", "sentinel"):
        raise ValueError(f"unknown on_invalid: {on_invalid!r}")
    counts = _suffix_counts(nums)
    answers: list[int] = []
    for idx in query:
        if 0 <= idx < len(counts):      # Without this, -1 would read the last entry.
            answers.append(counts[idx])
        elif on_invalid == "raise":
            raise ValueError(f"query index {idx} is outside 0..{len(counts) - 1}")
        elif on_invalid == "sentinel":
            answers.append(sentinel)
    return answers


class GrowingSuffixMax:
    """A list that grows at the end and answers suffix queries at any time."""

    def __init__(self, nums: Iterable[int] = ()) -> None:
        """Start with the values of nums, in order."""
        self._size = 0
        # Positions that no later, larger value hides. Along these positions the
        # values never increase. _negated holds the same values with the sign
        # flipped, so it is sorted in ascending order and bisect works on it.
        self._positions: list[int] = []
        self._negated: list[int] = []
        for value in nums:
            self.append(value)

    def __len__(self) -> int:
        """Return the number of values in the list."""
        return self._size

    def append(self, value: int) -> None:
        """Add value at the end of the list."""
        # Strictly smaller values are hidden from now on. Equal values must stay.
        while self._negated and -self._negated[-1] < value:
            self._negated.pop()
            self._positions.pop()
        self._positions.append(self._size)
        self._negated.append(-value)
        self._size += 1

    def query(self, idx: int) -> int:
        """Return how often the maximum of the part from idx to the end occurs there.

        Raise ValueError when idx is outside 0 <= idx < len(self).
        """
        if not 0 <= idx < self._size:
            raise ValueError(f"index {idx} is outside the list")
        # The first kept position at or after idx holds the maximum of the suffix.
        first = bisect_left(self._positions, idx)
        # Values are integers, so the run of equal values ends where -value + 1 starts.
        end = bisect_left(self._negated, self._negated[first] + 1)
        return end - first


class RangeMaxCounter:
    """A fixed-length list that counts the maximum of any range and allows changes."""

    def __init__(self, nums: Sequence[int]) -> None:
        """Start with the values of nums."""
        self._size = len(nums)
        # Node i covers nodes 2i and 2i + 1. Leaves start at index _size.
        # A node is (maximum, count), and None stands for "no values".
        self._tree: list[tuple[int, int] | None] = [None] * self._size
        self._tree += [(value, 1) for value in nums]
        for node in range(self._size - 1, 0, -1):
            self._tree[node] = self._merge(self._tree[2 * node], self._tree[2 * node + 1])

    @staticmethod
    def _merge(
        a: tuple[int, int] | None, b: tuple[int, int] | None
    ) -> tuple[int, int] | None:
        """Combine the answers of two parts that share no position."""
        if a is None:
            return b
        if b is None:
            return a
        if a[0] != b[0]:
            return a if a[0] > b[0] else b
        return a[0], a[1] + b[1]

    def update(self, idx: int, value: int) -> None:
        """Set the value at idx. Raise ValueError when idx is outside the list."""
        if not 0 <= idx < self._size:
            raise ValueError(f"index {idx} is outside the list")
        node = idx + self._size
        self._tree[node] = (value, 1)
        node //= 2
        while node >= 1:
            self._tree[node] = self._merge(self._tree[2 * node], self._tree[2 * node + 1])
            node //= 2

    def query(self, left: int, right: int) -> int:
        """Return how often the maximum of positions left to right - 1 occurs there.

        Raise ValueError unless 0 <= left < right <= the length of the list.
        """
        if not 0 <= left < right <= self._size:
            raise ValueError(f"range [{left}, {right}) is empty or outside the list")
        result: tuple[int, int] | None = None
        lo, hi = left + self._size, right + self._size
        while lo < hi:
            if lo & 1:
                result = self._merge(result, self._tree[lo])
                lo += 1
            if hi & 1:
                hi -= 1
                result = self._merge(result, self._tree[hi])
            lo //= 2
            hi //= 2
        assert result is not None       # The range holds at least one position.
        return result[1]
