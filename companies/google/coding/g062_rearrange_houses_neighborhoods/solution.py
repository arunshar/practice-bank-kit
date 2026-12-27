"""g062: Rearrange houses in neighborhoods.

Base problem: redistribute all numbers so each row keeps its length, has no
duplicate, and is strictly increasing. Return a copy of the input if that is
impossible.

Core idea: this is a bipartite degree-sequence problem. Value v must go into
count[v] different rows, and row i must receive exactly len(row i) values.
Placing each value into the rows with the most free slots left is safe for any
processing order (the constructive Gale-Ryser argument). Processing values in
ascending order means every row is already sorted when we finish.
"""

from __future__ import annotations

import heapq
from collections import Counter
from typing import Hashable, List, Sequence


def _copy(houses: Sequence[Sequence[int]]) -> List[List[int]]:
    """Return a fresh copy so the caller's lists are never mutated."""
    return [list(row) for row in houses]


def rearrange(houses: Sequence[Sequence[int]]) -> List[List[int]]:
    """Return a valid rearrangement, or a copy of the input if none exists.

    Time O(N log R + D log D) and space O(N), where N is the number of houses,
    R the number of rows, and D the number of distinct house numbers.
    """
    rows = len(houses)
    counts = Counter(x for row in houses for x in row)
    result: List[List[int]] = [[] for _ in range(rows)]

    # Max-heap of (-free_slots, row_index). Rows with zero slots never enter.
    heap = [(-len(row), i) for i, row in enumerate(houses) if len(row) > 0]
    heapq.heapify(heap)

    for value in sorted(counts):
        need = counts[value]
        if need > len(heap):
            # Fewer rows have space than copies of this value, so a duplicate
            # is forced. The greedy is exact, so this means "impossible".
            return _copy(houses)
        taken = [heapq.heappop(heap) for _ in range(need)]
        for neg_free, i in taken:
            result[i].append(value)  # ascending order keeps rows sorted
            if neg_free + 1 < 0:
                heapq.heappush(heap, (neg_free + 1, i))

    # Total values equals total slots, so every row is now exactly full.
    return result


def is_feasible(houses: Sequence[Sequence[int]]) -> bool:
    """Gale-Ryser test: a valid arrangement exists iff, for every k, the k
    largest counts sum to at most sum_i min(len_i, k).

    Time O(N + D log D) with the per-k sums built incrementally.
    """
    lengths = [len(row) for row in houses]
    counts = sorted(Counter(x for row in houses for x in row).values(), reverse=True)
    if not counts:
        return True
    max_len = max(lengths)
    # rows_at_least[j] = number of rows with length >= j.
    hist = [0] * (max_len + 2)
    for length in lengths:
        hist[length] += 1
    rows_at_least = [0] * (max_len + 2)
    for j in range(max_len, -1, -1):
        rows_at_least[j] = rows_at_least[j + 1] + hist[j]

    prefix = 0
    capacity = 0  # sum_i min(len_i, k)
    for k, c in enumerate(counts, start=1):
        prefix += c
        capacity += rows_at_least[k] if k <= max_len else 0
        if prefix > capacity:
            return False
    return True


def is_feasible_equal_rows(houses: Sequence[Sequence[int]]) -> bool:
    """Variant: all rows share one length. Then the max count <= rows test is
    exact, because sum_i min(L, k) = R * min(L, k) and the Gale-Ryser condition
    reduces to that single check."""
    if not houses:
        return True
    counts = Counter(x for row in houses for x in row)
    return max(counts.values(), default=0) <= len(houses)


def rearrange_non_strict(houses: Sequence[Sequence[int]]) -> List[List[int]]:
    """Variant: duplicates allowed, rows only need to be non-decreasing.
    Any split works, so sort everything and cut it into the original lengths.
    Time O(N log N)."""
    flat = sorted(x for row in houses for x in row)
    out: List[List[int]] = []
    pos = 0
    for row in houses:
        out.append(flat[pos : pos + len(row)])
        pos += len(row)
    return out


def min_neighborhoods(values: Sequence[Hashable]) -> int:
    """Variant: row lengths are free. The answer is the largest frequency,
    because each copy of the most common value needs its own row, and that
    many rows always suffice (put copy j of every value into row j)."""
    return max(Counter(values).values(), default=0)
