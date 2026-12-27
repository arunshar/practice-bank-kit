"""Reference solution for a121: merge two sorted arrays in place."""

from __future__ import annotations

from typing import Any


def merge_in_place(first: list[Any], first_count: int, second: list[Any]) -> None:
    """Merge two ascending arrays into `first` and return None.

    The first `first_count` items of `first` are its real values, and the slots
    after them are spare. After the call, the first `first_count + len(second)`
    slots of `first` hold all the values in ascending order. Equal values from
    `first` come before equal values from `second`. Any further slot of `first`
    keeps its content, and `second` does not change.

    Raise ValueError, and change nothing, when `first_count` is negative, when
    `first` is too short, or when both arguments are the same list. The order of
    the inputs is not checked. Unsorted inputs lose no value, but the result may
    be unsorted.
    """
    _check_arguments(first, first_count, second)
    i = first_count - 1  # last unread value of first
    j = len(second) - 1  # last unread value of second
    write = first_count + len(second) - 1

    # Invariant: write == i + j + 1, so write > i while second has unread values.
    # A write therefore never lands on an unread value of first.
    while j >= 0:
        # The strict test sends a tied value of second to the later slot.
        if i >= 0 and first[i] > second[j]:
            first[write] = first[i]
            i -= 1
        else:
            first[write] = second[j]
            j -= 1
        write -= 1
    # When second runs out, write == i and the rest of first is in its place.


def merge_in_place_directed(
    first: list[Any],
    first_count: int,
    second: list[Any],
    first_descending: bool = False,
    second_descending: bool = False,
    output_descending: bool = False,
) -> None:
    """Merge two sorted arrays into `first`, with a stated direction for each one.

    Each flag says whether that array is descending (True) or ascending (False).
    `output_descending` sets the direction of the result. The spare slots, the
    ValueError cases and the None return value are the same as in
    `merge_in_place`. Equal values from `first` come before equal values from
    `second`. `second` does not change.
    """
    _check_arguments(first, first_count, second)
    if first_descending != output_descending:
        _reverse_prefix(first, first_count)

    # Read second from the end that holds the value for the last output slot.
    if second_descending == output_descending:
        j, step = len(second) - 1, -1
    else:
        j, step = 0, 1

    i = first_count - 1
    unread = len(second)
    while unread > 0:
        write = i + unread
        if i >= 0 and _goes_after(first[i], second[j], output_descending):
            first[write] = first[i]
            i -= 1
        else:
            first[write] = second[j]
            j += step
            unread -= 1


def merge_unsorted_in_place(
    first: list[Any], first_count: int, second: list[Any]
) -> None:
    """Combine two arrays of any order into `first`, in ascending order.

    The spare slots, the ValueError cases and the None return value are the same
    as in `merge_in_place`. The relative order of equal values is not specified.
    `second` does not change.
    """
    _check_arguments(first, first_count, second)
    for offset in range(len(second)):
        first[first_count + offset] = second[offset]
    _heapsort_prefix(first, first_count + len(second))


def is_ascending(values: list[Any], count: int) -> bool:
    """Return True when the first `count` items never decrease.

    Zero items and one item count as ascending. Raise ValueError when `count` is
    negative or larger than the list.
    """
    if count < 0 or count > len(values):
        raise ValueError("count must be between 0 and len(values)")
    for index in range(1, count):
        if values[index - 1] > values[index]:
            return False
    return True


def _check_arguments(first: list[Any], first_count: int, second: list[Any]) -> None:
    """Reject bad arguments before anything is written."""
    if first is second:
        raise ValueError("first and second must be different lists")
    if first_count < 0:
        raise ValueError("first_count must not be negative")
    if first_count + len(second) > len(first):
        raise ValueError("first has too few slots for all the values")


def _goes_after(a: Any, b: Any, descending: bool) -> bool:
    """Tell whether a belongs strictly after b in the output order."""
    return a < b if descending else a > b


def _reverse_prefix(values: list[Any], count: int) -> None:
    """Reverse the first count items with swaps."""
    left, right = 0, count - 1
    while left < right:
        values[left], values[right] = values[right], values[left]
        left += 1
        right -= 1


def _heapsort_prefix(values: list[Any], count: int) -> None:
    """Sort the first count items ascending with a max-heap in the same slots."""
    for root in range(count // 2 - 1, -1, -1):
        _sift_down(values, root, count)
    for end in range(count - 1, 0, -1):
        values[0], values[end] = values[end], values[0]
        _sift_down(values, 0, end)


def _sift_down(values: list[Any], root: int, size: int) -> None:
    """Restore the max-heap below root, looking only at slots under size."""
    while True:
        child = 2 * root + 1
        if child >= size:
            return
        if child + 1 < size and values[child + 1] > values[child]:
            child += 1
        if values[root] >= values[child]:
            return
        values[root], values[child] = values[child], values[root]
        root = child
