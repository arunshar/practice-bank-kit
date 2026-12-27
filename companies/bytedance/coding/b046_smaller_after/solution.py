"""b046: count the smaller values to the right of each element.

Base problem:  count_smaller_after        Fenwick tree over ranks, O(n log d) after sorting
Same result:   count_smaller_after_merge  bottom-up merge sort, O(n log n)
Variants:      count_inversions, count_at_most_after, count_smaller_within
Follow-up:     RunningSmallerCounter      values arrive one at a time, right to left
Text format:   solve_text                 "n" and then the n values

Here n is the length of the array and d is the number of distinct values.
No function uses recursion, so Python's recursion limit does not matter.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence

ASCII_DIGITS = frozenset("0123456789")


class FenwickTree:
    """Counters at positions 1..size with fast updates and fast prefix sums."""

    def __init__(self, size: int) -> None:
        if size < 0:
            raise ValueError("size must not be negative")
        self.size = size
        # tree[p] stores the sum of the (p & -p) counters that end at p.
        self.tree = [0] * (size + 1)

    def add(self, position: int, amount: int = 1) -> None:
        """Add amount to one counter, in O(log size) time."""
        # Position 0 would loop forever, because 0 & -0 is 0.
        if not 1 <= position <= self.size:
            raise ValueError(f"position {position} is outside 1..{self.size}")
        while position <= self.size:
            self.tree[position] += amount
            position += position & -position

    def prefix_sum(self, position: int) -> int:
        """Return the sum of the counters 1..position. Position 0 gives 0."""
        if not 0 <= position <= self.size:
            raise ValueError(f"position {position} is outside 0..{self.size}")
        total = 0
        while position > 0:
            total += self.tree[position]
            position -= position & -position
        return total


def _ranks(nums: Sequence[int]) -> tuple[list[int], int]:
    """Replace each value by its rank 1..d among the d distinct values."""
    rank_of = {value: rank for rank, value in enumerate(sorted(set(nums)), start=1)}
    return [rank_of[value] for value in nums], len(rank_of)


def count_smaller_after(nums: Sequence[int]) -> list[int]:
    """For each i, count the j > i with nums[j] < nums[i]."""
    ranks, distinct = _ranks(nums)
    seen = FenwickTree(distinct)
    counts = [0] * len(ranks)
    for i in range(len(ranks) - 1, -1, -1):
        # The tree holds exactly the ranks of the elements to the right of i.
        # Stopping at rank - 1 leaves out the equal values.
        counts[i] = seen.prefix_sum(ranks[i] - 1)
        seen.add(ranks[i])
    return counts


def count_smaller_after_merge(nums: Sequence[int]) -> list[int]:
    """Return the same counts with a bottom-up merge sort of the indices."""
    n = len(nums)
    counts = [0] * n
    order = list(range(n))  # each block of `width` indices is sorted by value
    width = 1
    while width < n:
        merged: list[int] = []
        for start in range(0, n, 2 * width):
            middle = min(start + width, n)
            end = min(start + 2 * width, n)
            left, right = start, middle
            while left < middle:
                # A right value goes first only when it is strictly smaller.
                if right < end and nums[order[right]] < nums[order[left]]:
                    merged.append(order[right])
                    right += 1
                else:
                    # The right values already taken are smaller than this one,
                    # and they all stand to its right in the array.
                    counts[order[left]] += right - middle
                    merged.append(order[left])
                    left += 1
            merged.extend(order[right:end])
        order = merged
        width *= 2
    return counts


def count_inversions(nums: Sequence[int]) -> int:
    """Count the pairs i < j with nums[i] > nums[j]."""
    return sum(count_smaller_after(nums))


def count_at_most_after(nums: Sequence[int]) -> list[int]:
    """For each i, count the j > i with nums[j] <= nums[i]."""
    ranks, distinct = _ranks(nums)
    seen = FenwickTree(distinct)
    counts = [0] * len(ranks)
    for i in range(len(ranks) - 1, -1, -1):
        counts[i] = seen.prefix_sum(ranks[i])  # the equal values now count
        seen.add(ranks[i])
    return counts


def count_smaller_within(nums: Sequence[int], k: int) -> list[int]:
    """For each i, count the j with i < j <= i + k and nums[j] < nums[i]."""
    if k < 0:
        raise ValueError("k must not be negative")
    n = len(nums)
    ranks, distinct = _ranks(nums)
    window = FenwickTree(distinct)
    counts = [0] * n
    for i in range(n - 1, -1, -1):
        # The window for i ends at i + k, so index i + k + 1 has just left it.
        if i + k + 1 < n:
            window.add(ranks[i + k + 1], -1)
        counts[i] = window.prefix_sum(ranks[i] - 1)
        window.add(ranks[i])
    return counts


class RunningSmallerCounter:
    """Values arrive one at a time, and all of them lie in low..high.

    Feed an array from right to left to get its counts from last to first.
    The memory depends on the range high - low + 1 and not on the stream length.
    """

    def __init__(self, low: int, high: int) -> None:
        if low > high:
            raise ValueError("low must not be greater than high")
        self.low = low
        self.high = high
        self._seen = FenwickTree(high - low + 1)

    def push(self, value: int) -> int:
        """Return how many earlier values are smaller, and then store value."""
        if not self.low <= value <= self.high:
            raise ValueError(f"value {value} is outside {self.low}..{self.high}")
        rank = value - self.low + 1
        smaller = self._seen.prefix_sum(rank - 1)
        self._seen.add(rank)
        return smaller


def _parse_int(token: str) -> int:
    """Read an optional minus sign followed by ASCII digits."""
    digits = token[1:] if token.startswith("-") else token
    # str.isdigit and int accept other digit characters, so compare directly.
    if not digits or any(ch not in ASCII_DIGITS for ch in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Read n and the n values, and return the counts on one line."""
    values = [_parse_int(token) for token in text.split()]
    if not values:
        raise ValueError("the input is empty")
    n, nums = values[0], values[1:]
    if n < 1:
        raise ValueError("n must be at least 1")
    if len(nums) != n:
        raise ValueError(f"expected {n} values but got {len(nums)}")
    return " ".join(map(str, count_smaller_after(nums)))


if __name__ == "__main__":
    print(solve_text(sys.stdin.read()))
