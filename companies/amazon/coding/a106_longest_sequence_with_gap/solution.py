"""Longest sequence of values whose neighbors differ by at most k."""

from bisect import bisect_left, bisect_right
from typing import Dict, List, Sequence, Set


def _check_gap(k: int) -> None:
    if k < 0:
        raise ValueError("k must not be negative")


def _longest_run(ordered: Sequence[int], k: int) -> int:
    """Longest stretch of a sorted sequence with every step at most k."""
    best = 0
    current = 0
    for i, value in enumerate(ordered):
        if i > 0 and value - ordered[i - 1] <= k:
            current += 1
        else:
            current = 1  # the first value, or a step that is too large
        best = max(best, current)
    return best


def longest_sequence(nums: Sequence[int], k: int) -> int:
    """Return the size of the longest row of distinct values from nums.

    Neighbors in the row differ by at most k, and positions in nums do not
    matter. Return 0 for an empty list. Raise ValueError if k is negative.
    """
    _check_gap(k)
    return _longest_run(sorted(set(nums)), k)


def longest_sequence_with_repeats(nums: Sequence[int], k: int) -> int:
    """Return the size of the longest row when every copy of a value counts.

    Return 0 for an empty list. Raise ValueError if k is negative.
    """
    _check_gap(k)
    return _longest_run(sorted(nums), k)


def longest_sequence_values(nums: Sequence[int], k: int) -> List[int]:
    """Return the distinct values of the longest row in increasing order.

    If several rows tie, return the one with the smallest first value.
    Return [] for an empty list. Raise ValueError if k is negative.
    """
    _check_gap(k)
    ordered = sorted(set(nums))
    best_start = best_end = 0  # half-open range [best_start, best_end)
    start = 0
    for i, value in enumerate(ordered):
        if i > 0 and value - ordered[i - 1] > k:
            start = i
        # The strict comparison keeps the earlier row on a tie.
        if i + 1 - start > best_end - best_start:
            best_start, best_end = start, i + 1
    return ordered[best_start:best_end]


def longest_ordered_subsequence(nums: Sequence[int], k: int) -> int:
    """Return the size of the longest pick that keeps the order of nums.

    The pick is made by position, so equal values at different positions all
    count. Neighbors in the pick differ by at most k. Return 0 for an empty
    list. Raise ValueError if k is negative.
    """
    _check_gap(k)
    ordered = sorted(set(nums))
    size = len(ordered)
    # Segment tree: leaf r holds the best pick that ends with ordered[r].
    tree = [0] * (2 * size)

    def range_max(left: int, right: int) -> int:
        """Maximum over the leaves in the half-open range [left, right)."""
        result = 0
        left += size
        right += size
        while left < right:
            if left & 1:
                result = max(result, tree[left])
                left += 1
            if right & 1:
                right -= 1
                result = max(result, tree[right])
            left //= 2
            right //= 2
        return result

    best = 0
    for value in nums:
        low = bisect_left(ordered, value - k)
        high = bisect_right(ordered, value + k)
        length = 1 + range_max(low, high)
        best = max(best, length)
        node = bisect_left(ordered, value) + size
        while node >= 1 and tree[node] < length:
            tree[node] = length
            node //= 2
    return best


def longest_sequence_faster(nums: Sequence[int], k: int) -> int:
    """Return the same number as longest_sequence.

    Follow-up 5 in question.md states the target running time. Raise
    ValueError if k is negative.
    """
    _check_gap(k)
    width = k + 1
    # Any two integers in one bucket differ by at most width - 1 = k.
    low: Dict[int, int] = {}
    high: Dict[int, int] = {}
    count: Dict[int, int] = {}
    for value in set(nums):
        b = value // width  # floor division, so negative values work too
        if b in count:
            low[b] = min(low[b], value)
            high[b] = max(high[b], value)
            count[b] += 1
        else:
            low[b] = high[b] = value
            count[b] = 1

    def joins_next(b: int) -> bool:
        return b in count and b + 1 in count and low[b + 1] - high[b] <= k

    best = 0
    for b in count:
        if joins_next(b - 1):
            continue  # b is not the first bucket of its chain
        total = count[b]
        while joins_next(b):
            b += 1
            total += count[b]
        best = max(best, total)
    return best


def longest_for_each_k(nums: Sequence[int], ks: Sequence[int]) -> List[int]:
    """Return [longest_sequence(nums, k) for each k in ks], in the order of ks.

    Raise ValueError if any k is negative.
    """
    for k in ks:
        _check_gap(k)
    ordered = sorted(set(nums))
    size = len(ordered)
    # A run is stored only at its two ends: other_end[i] is the opposite end.
    other_end = list(range(size))
    # Each step (i, i + 1) opens once k reaches its difference.
    steps = sorted(range(size - 1), key=lambda i: ordered[i + 1] - ordered[i])
    best = 1 if size else 0
    answers = [0] * len(ks)
    used = 0
    for q in sorted(range(len(ks)), key=lambda index: ks[index]):
        while used < len(steps):
            i = steps[used]
            if ordered[i + 1] - ordered[i] > ks[q]:
                break
            # i ends the left run and i + 1 starts the right run.
            left, right = other_end[i], other_end[i + 1]
            other_end[left], other_end[right] = right, left
            best = max(best, right - left + 1)
            used += 1
        answers[q] = best
    return answers


class SequenceTracker:
    """Track the longest row of distinct values while values arrive.

    Neighbors in the row differ by at most k. Raise ValueError if k is
    negative.
    """

    def __init__(self, k: int) -> None:
        _check_gap(k)
        self._k = k
        self._seen: Set[int] = set()
        self._low: Dict[int, int] = {}
        self._high: Dict[int, int] = {}
        self._parent: Dict[int, int] = {}  # union-find over buckets
        self._count: Dict[int, int] = {}  # correct only at a root
        self._best = 0

    def add(self, value: int) -> int:
        """Add one value and return the size of the longest row so far."""
        if value in self._seen:
            return self._best
        self._seen.add(value)
        b = value // (self._k + 1)
        if b not in self._parent:
            self._parent[b] = b
            self._count[b] = 0
            self._low[b] = self._high[b] = value
        self._low[b] = min(self._low[b], value)
        self._high[b] = max(self._high[b], value)
        self._count[self._find(b)] += 1
        for left in (b - 1, b):
            right = left + 1
            if left in self._parent and right in self._parent:
                if self._low[right] - self._high[left] <= self._k:
                    self._union(left, right)
        self._best = max(self._best, self._count[self._find(b)])
        return self._best

    def _find(self, b: int) -> int:
        while self._parent[b] != b:
            self._parent[b] = self._parent[self._parent[b]]  # path halving
            b = self._parent[b]
        return b

    def _union(self, a: int, b: int) -> None:
        a, b = self._find(a), self._find(b)
        if a == b:
            return
        if self._count[a] < self._count[b]:
            a, b = b, a
        self._parent[b] = a
        self._count[a] += self._count[b]


if __name__ == "__main__":
    print(longest_sequence([10, 4, 20, 1, 3, 12], 2))  # 3
