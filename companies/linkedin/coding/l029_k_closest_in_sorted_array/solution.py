"""l029: K closest elements in a sorted array."""

from __future__ import annotations

import heapq
from bisect import bisect_left
from collections.abc import Callable, Iterable, Sequence


def _check_k_type(k: int) -> None:
    """Raise ValueError unless k is a positive integer."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer that is at least 1")


def _check_k(k: int, size: int) -> None:
    """Raise ValueError unless k is an integer from 1 to size."""
    _check_k_type(k)
    if k > size:
        raise ValueError("k must not be larger than the number of values")


def k_closest(values: Sequence[int], target: int, k: int) -> list[int]:
    """Return a new list with the k values closest to target, in sorted order.

    The input is sorted from small to large, and the caller guarantees this.
    When two values are equally close, the smaller value is preferred.
    Raise ValueError when k is not an integer from 1 to len(values).
    """
    _check_k(k, len(values))
    # The answer is a contiguous window. Search for its start index.
    low, high = 0, len(values) - k
    while low < high:
        mid = (low + high) // 2
        # Compare the window that starts at mid with the one that starts at
        # mid + 1. They differ only in values[mid] and values[mid + k].
        # The differences are signed on purpose. See Pitfalls in solution.md.
        if target - values[mid] > values[mid + k] - target:
            low = mid + 1  # values[mid] is strictly worse, so drop it
        else:
            high = mid  # a tie lands here and keeps the smaller value
    return list(values[low : low + k])


def k_closest_second_method(
    values: Sequence[int], target: int, k: int
) -> list[int]:
    """Return the same result as k_closest, computed in a different way.

    The input rules, the tie rule and the errors are the same.
    """
    _check_k(k, len(values))
    right = bisect_left(values, target)  # first index with a value >= target
    left = right - 1
    for _ in range(k):
        # The chosen values are values[left + 1 : right].
        if left < 0:
            right += 1
        elif right == len(values):
            left -= 1
        elif target - values[left] <= values[right] - target:
            left -= 1  # a tie takes the smaller value
        else:
            right += 1
    return list(values[left + 1 : right])


def k_closest_unsorted(values: Iterable[int], target: int, k: int) -> list[int]:
    """Return the k values closest to target, in sorted order.

    The input may be in any order, and it may be an iterator that can be read
    only once. When two values are equally close, the smaller one is preferred.
    Raise ValueError when k is not a positive integer, or when the input holds
    fewer than k values.
    """
    _check_k_type(k)
    # heapq keeps the smallest entry at the root. Negating both parts of the
    # key puts the worst candidate there: farthest first, then largest value.
    heap: list[tuple[int, int]] = []
    for value in values:
        entry = (-abs(value - target), -value)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    if len(heap) < k:
        raise ValueError("k must not be larger than the number of values")
    return sorted(-negated_value for _, negated_value in heap)


def k_closest_from_blocks(
    index: Sequence[tuple[int, int, int]],
    read_block: Callable[[int], Sequence[int]],
    target: int,
    k: int,
) -> list[int]:
    """Return the k values closest to target from sorted data kept in blocks.

    index[b] is (first value, last value, number of values) for block b.
    read_block(b) returns the sorted values of block b, and it is expensive.
    The blocks in order form one sorted array. Read a block at most once, and
    only when at least one of its values belongs to the result.
    When two values are equally close, the smaller one is preferred.
    Raise ValueError for a bad k, for an index entry that is empty or out of
    order, and for a block that does not match its index entry.
    """
    previous_last = None
    for first, last, count in index:
        if count < 1 or first > last:
            raise ValueError("an index entry is empty or reversed")
        if previous_last is not None and first < previous_last:
            raise ValueError("the index entries are out of order")
        previous_last = last
    _check_k(k, sum(count for _, _, count in index))

    def load(block_id: int) -> Sequence[int]:
        block = read_block(block_id)
        if len(block) != index[block_id][2] or (
            (block[0], block[-1]) != index[block_id][:2]
        ):
            raise ValueError("a block does not match its index entry")
        return block

    # The left side holds values < target, and the right side holds the rest.
    split = bisect_left([last for _, last, _ in index], target)
    left_block: Sequence[int] = ()
    right_block: Sequence[int] = ()
    left_at, right_at = -1, 0
    next_left, next_right = split - 1, split
    if split < len(index) and index[split][0] < target:
        # The target falls inside this block, so both sides start in it.
        left_block = right_block = load(split)
        right_at = bisect_left(left_block, target)
        left_at = right_at - 1
        next_right = split + 1

    taken_left: list[int] = []  # collected from large to small
    taken_right: list[int] = []  # collected from small to large
    for _ in range(k):
        # The index alone gives the next candidate on a block border.
        left_value = right_value = None
        if left_at >= 0:
            left_value = left_block[left_at]
        elif next_left >= 0:
            left_value = index[next_left][1]
        if right_at < len(right_block):
            right_value = right_block[right_at]
        elif next_right < len(index):
            right_value = index[next_right][0]

        if right_value is None or (
            left_value is not None
            and target - left_value <= right_value - target
        ):
            if left_at < 0:  # the chosen value is in a block not read yet
                left_block = load(next_left)
                left_at = len(left_block) - 1
                next_left -= 1
            taken_left.append(left_block[left_at])
            left_at -= 1
        else:
            if right_at == len(right_block):
                right_block = load(next_right)
                right_at = 0
                next_right += 1
            taken_right.append(right_block[right_at])
            right_at += 1
    taken_left.reverse()
    return taken_left + taken_right
