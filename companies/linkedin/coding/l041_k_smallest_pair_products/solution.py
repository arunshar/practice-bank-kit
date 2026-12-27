"""l041: K smallest products from two sorted arrays."""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right
from collections.abc import Sequence


def _check_k(k: int, minimum: int) -> None:
    """Raise ValueError unless k is an integer that is at least minimum."""
    if isinstance(k, bool) or not isinstance(k, int) or k < minimum:
        raise ValueError(f"k must be an integer that is at least {minimum}")


def k_smallest_products_simple(
    first: Sequence[int], second: Sequence[int], k: int
) -> list[int]:
    """Return the k smallest products in ascending order, one per index pair.

    This is the first version for the interview, so only correctness matters.
    The values may be negative. Return every product when k is larger than
    len(first) * len(second). Raise ValueError when k is not an integer that
    is at least 0.
    """
    _check_k(k, 0)
    return sorted(a * b for a in first for b in second)[:k]


def k_smallest_products(
    first: Sequence[int], second: Sequence[int], k: int
) -> list[int]:
    """Return the k smallest products in ascending order, one per index pair.

    Both inputs are sorted from small to large, and the caller guarantees
    this. No value may be negative. Return every product when k is larger
    than len(first) * len(second). Raise ValueError when a value is negative
    or when k is not an integer that is at least 0.
    """
    _check_k(k, 0)
    # The inputs are sorted, so the first value shows whether any is negative.
    if (first and first[0] < 0) or (second and second[0] < 0):
        raise ValueError("values must not be negative")
    if not first or not second:
        return []

    # The heap holds at most one entry per row, so use the shorter array.
    rows, cols = (first, second) if len(first) <= len(second) else (second, first)
    result: list[int] = []
    heap = [(rows[0] * cols[0], 0, 0)]  # (product, row index, column index)
    while heap and len(result) < k:
        product, i, j = heapq.heappop(heap)
        result.append(product)
        if j + 1 < len(cols):
            heapq.heappush(heap, (rows[i] * cols[j + 1], i, j + 1))
        # Row i + 1 cannot start with a smaller product than row i, so it
        # joins only after the first entry of row i has left the heap.
        if j == 0 and i + 1 < len(rows):
            heapq.heappush(heap, (rows[i + 1] * cols[0], i + 1, 0))
    return result


def k_smallest_products_signed(
    first: Sequence[int], second: Sequence[int], k: int
) -> list[int]:
    """Return the k smallest products in ascending order, one per index pair.

    Both inputs are sorted from small to large, and the caller guarantees
    this. The values may be negative, zero or positive. Return every product
    when k is larger than len(first) * len(second). Raise ValueError when k is
    not an integer that is at least 0.
    """
    _check_k(k, 0)
    if k == 0 or not first or not second:
        return []

    rows, cols = (first, second) if len(first) <= len(second) else (second, first)
    last = len(cols) - 1
    # A negative factor reverses the order, so its row is read from the end.
    heap = []
    for i, a in enumerate(rows):
        j = 0 if a >= 0 else last
        heap.append((a * cols[j], i, j))
    heapq.heapify(heap)

    result: list[int] = []
    while heap and len(result) < k:
        product, i, j = heap[0]
        result.append(product)
        next_j = j + 1 if rows[i] >= 0 else j - 1
        # Check both ends, because index -1 would silently wrap around.
        if 0 <= next_j <= last:
            heapq.heapreplace(heap, (rows[i] * cols[next_j], i, next_j))
        else:
            heapq.heappop(heap)
    return result


def _count_at_most(rows: Sequence[int], cols: Sequence[int], limit: int) -> int:
    """Return the number of index pairs whose product is at most limit."""
    count = 0
    for a in rows:
        if a > 0:  # a * b <= limit means b <= floor(limit / a)
            count += bisect_right(cols, limit // a)
        elif a < 0:  # a * b <= limit means b >= ceil(limit / a)
            count += len(cols) - bisect_left(cols, -(limit // -a))
        elif limit >= 0:  # each product in this row is 0
            count += len(cols)
    return count


def kth_smallest_product(first: Sequence[int], second: Sequence[int], k: int) -> int:
    """Return the product at position k, from 1, in ascending order.

    Each index pair counts once. Both inputs are sorted from small to large,
    and the caller guarantees this. The values are integers and may be
    negative. Raise ValueError when k is not an integer from 1 to
    len(first) * len(second).
    """
    _check_k(k, 1)
    if k > len(first) * len(second):
        raise ValueError("k must not be larger than the number of index pairs")

    rows, cols = (first, second) if len(first) <= len(second) else (second, first)
    # The smallest and the largest product both use end values of the arrays.
    corners = [a * b for a in (rows[0], rows[-1]) for b in (cols[0], cols[-1])]
    low, high = min(corners), max(corners)
    # Find the smallest limit that at least k products do not exceed.
    while low < high:
        mid = (low + high) // 2  # floor division, also below zero
        if _count_at_most(rows, cols, mid) >= k:
            high = mid
        else:
            low = mid + 1
    return low
