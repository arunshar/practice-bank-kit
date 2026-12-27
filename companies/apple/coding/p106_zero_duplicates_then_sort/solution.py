"""p106: zero out repeated values, then order the list without a built-in sort."""

from typing import List, Sequence


def _sift_down(items: List[int], root: int, end: int) -> None:
    """Restore the max-heap below root, looking only at items[:end]."""
    while True:
        child = 2 * root + 1
        if child >= end:
            return
        if child + 1 < end and items[child + 1] > items[child]:
            child += 1
        if items[child] <= items[root]:
            return
        items[root], items[child] = items[child], items[root]
        root = child


def _heap_sort(items: List[int]) -> None:
    """Order items ascending in place."""
    size = len(items)
    for root in range(size // 2 - 1, -1, -1):
        _sift_down(items, root, size)
    for end in range(size - 1, 0, -1):
        items[0], items[end] = items[end], items[0]
        _sift_down(items, 0, end)


def zero_repeats(values: Sequence[int]) -> List[int]:
    """Return a new list in the original order.

    The first copy of each value is kept and every later copy becomes 0.
    The input is not changed.
    """
    seen = set()
    result = []
    for value in values:
        result.append(0 if value in seen else value)
        seen.add(value)
    return result


def zero_repeats_and_sort(values: Sequence[int]) -> List[int]:
    """Return a new ascending list made from values.

    Before ordering, the first copy of each value is kept and every later copy
    becomes 0. Values can be any integers. The input is not changed.
    No built-in sort is used.
    """
    result = zero_repeats(values)
    _heap_sort(result)
    return result


def zero_all_repeated_and_sort(values: Sequence[int]) -> List[int]:
    """Return a new ascending list made from values.

    Before ordering, every copy of a value that appears more than once becomes
    0. Values that appear exactly once are kept. The input is not changed.
    No built-in sort is used.
    """
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    result = [value if counts[value] == 1 else 0 for value in values]
    _heap_sort(result)
    return result


def zero_repeats_and_sort_bounded(values: Sequence[int], max_value: int) -> List[int]:
    """Return the same list as zero_repeats_and_sort for a known value range.

    Every value must satisfy 0 <= value <= max_value. Raise ValueError when
    max_value is negative or when a value is outside the range.
    """
    if max_value < 0:
        raise ValueError("max_value must not be negative")
    present = [False] * (max_value + 1)
    for value in values:
        # A negative index would silently read from the end of the table.
        if not 0 <= value <= max_value:
            raise ValueError(f"value {value} is outside 0..{max_value}")
        present[value] = True
    kept = [value for value in range(1, max_value + 1) if present[value]]
    return [0] * (len(values) - len(kept)) + kept


def zero_repeats_and_sort_small(values: Sequence[int]) -> List[int]:
    """Return the same list as zero_repeats_and_sort, for a very short input.

    Use this when short, simple code matters more than speed on long lists.
    """
    result = zero_repeats(values)
    for index in range(1, len(result)):
        value = result[index]
        slot = index - 1
        while slot >= 0 and result[slot] > value:
            result[slot + 1] = result[slot]
            slot -= 1
        result[slot + 1] = value
    return result


def zero_repeats_and_sort_in_place(values: List[int]) -> None:
    """Change values itself to what zero_repeats_and_sort would return.

    Return None. Only a fixed number of extra variables may be used.
    """
    _heap_sort(values)
    # Keep one copy of each value at the front, still in order. A kept 0 is
    # harmless because it travels with the non-negative block.
    kept = 0
    negatives = 0
    previous = None
    for index in range(len(values)):
        value = values[index]
        if value != previous:
            values[kept] = value
            kept += 1
            if value < 0:
                negatives += 1
        previous = value
    # Move the non-negative block to the far end, then zero the gap.
    target = len(values) - 1
    for source in range(kept - 1, negatives - 1, -1):
        values[target] = values[source]
        target -= 1
    for index in range(negatives, target + 1):
        values[index] = 0
