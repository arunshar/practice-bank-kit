"""p097: deduplicate an unsorted integer array in three stages."""

from __future__ import annotations

from collections.abc import Callable


def dedupe(nums: list[int]) -> list[int]:
    """Return each distinct value of nums once, in any order. Keep nums unchanged."""
    return list(set(nums))


def dedupe_in_order(nums: list[int]) -> list[int]:
    """Return each distinct value once, in the order of first appearance."""
    # A dict keeps the order in which keys were first inserted.
    return list(dict.fromkeys(nums))


def dedupe_without_helpers(nums: list[int]) -> list[int]:
    """Return each distinct value once, in any order.

    Use no extra data structure and no built-in sort. A copy of nums that
    becomes the result is allowed. Keep nums unchanged.
    """
    work = list(nums)  # the output buffer, the same role as clone() in Java
    del work[dedupe_in_place(work):]
    return work


def dedupe_in_place(nums: list[int]) -> int:
    """Move the distinct values to the front of nums and return how many there are.

    The first k entries hold the distinct values in any order. The entries after
    them are unspecified. Use no extra data structure and no built-in sort.
    """
    _heap_sort(nums, len(nums), _value_key)
    write = 0
    for read in range(len(nums)):
        # Equal values are adjacent now, so compare with the last kept one.
        if write == 0 or nums[read] != nums[write - 1]:
            nums[write] = nums[read]
            write += 1
    return write


def dedupe_in_order_without_helpers(nums: list[int]) -> list[int]:
    """Return each distinct value once, in the order of first appearance.

    Use no extra data structure and no built-in sort. A copy of nums that
    becomes the result is allowed. Keep nums unchanged.
    """
    work = list(nums)
    kept = 0
    for read in range(len(work)):
        # work[0:kept] holds the distinct values found so far.
        check = 0
        while check < kept and work[check] != work[read]:
            check += 1
        if check == kept:
            work[kept] = work[read]
            kept += 1
    del work[kept:]
    return work


def dedupe_in_order_without_helpers_large(nums: list[int]) -> list[int]:
    """Return each distinct value once, in the order of first appearance.

    Use no extra data structure and no built-in sort. Entries of the working
    copy may be overwritten with other integers of any size. This function must
    handle large inputs. Keep nums unchanged.
    """
    work = list(nums)
    size = len(work)
    # Pack (value, position) into one integer. Floor division and remainder
    # recover both parts, also for negative values.
    for position in range(size):
        work[position] = work[position] * size + position

    # Order by value, then by position: the first of each value leads its group.
    _heap_sort(work, size, _value_key)
    kept = 0
    for read in range(size):
        if kept == 0 or work[read] // size != work[kept - 1] // size:
            work[kept] = work[read]
            kept += 1

    # Order the survivors by their original position, then drop the positions.
    _heap_sort(work, kept, lambda packed: packed % size)
    for index in range(kept):
        work[index] //= size
    del work[kept:]
    return work


def dedupe_bounded(nums: list[int], limit: int) -> list[int]:
    """Return the distinct values in first-appearance order, all within 0..limit.

    Raise ValueError when limit is negative or a value lies outside 0..limit.
    """
    if limit < 0:
        raise ValueError("limit must not be negative")
    seen = [False] * (limit + 1)
    result: list[int] = []
    for value in nums:
        # A negative index would silently read from the end of the list.
        if not 0 <= value <= limit:
            raise ValueError(f"value {value} is outside 0..{limit}")
        if not seen[value]:
            seen[value] = True
            result.append(value)
    return result


def _value_key(item: int) -> int:
    return item


def _heap_sort(items: list[int], size: int, key: Callable[[int], int]) -> None:
    """Sort items[0:size] in place by key, without recursion."""
    for root in range(size // 2 - 1, -1, -1):
        _sift_down(items, root, size, key)
    for end in range(size - 1, 0, -1):
        items[0], items[end] = items[end], items[0]
        _sift_down(items, 0, end, key)


def _sift_down(items: list[int], root: int, end: int, key: Callable[[int], int]) -> None:
    """Restore the max-heap rooted at root inside items[0:end]."""
    while True:
        child = 2 * root + 1
        if child >= end:
            return
        if child + 1 < end and key(items[child + 1]) > key(items[child]):
            child += 1
        if key(items[child]) <= key(items[root]):
            return
        items[root], items[child] = items[child], items[root]
        root = child
