"""m082: position of the first value above k in sorted data."""

from typing import Callable, Optional, Sequence, Union

Number = Union[int, float]


def _check_k(k: Number) -> None:
    """Reject NaN, which is the only number that differs from itself."""
    if k != k:
        raise ValueError("k must not be NaN")


def _first_true(low: int, high: int, test: Callable[[int], bool]) -> int:
    """Return the first index in [low, high) that passes test, or high.

    The test must be False on a prefix of the range and True on the rest.
    """
    while low < high:
        middle = low + (high - low) // 2
        if test(middle):
            high = middle  # middle may be the answer, so keep it as the end
        else:
            low = middle + 1  # middle failed, so the answer is to its right
    return low


def first_index_above(values: Sequence[Number], k: Number) -> Optional[int]:
    """Return the smallest index i with values[i] > k, or None.

    values is in ascending order and may hold repeated values.
    Raise ValueError when k is NaN.
    """
    _check_k(k)
    # Invariant: everything before low is <= k.
    # Everything from high onward is > k.
    low, high = 0, len(values)
    while low < high:
        middle = low + (high - low) // 2
        if values[middle] > k:
            high = middle
        else:
            low = middle + 1
    return low if low < len(values) else None


def first_index_at_least(values: Sequence[Number], k: Number) -> Optional[int]:
    """Return the smallest index i with values[i] >= k, or None.

    values is in ascending order and may hold repeated values.
    Raise ValueError when k is NaN.
    """
    _check_k(k)
    index = _first_true(0, len(values), lambda i: values[i] >= k)
    return index if index < len(values) else None


def last_index_at_most(values: Sequence[Number], k: Number) -> Optional[int]:
    """Return the largest index i with values[i] <= k, or None.

    values is in ascending order and may hold repeated values.
    Raise ValueError when k is NaN.
    """
    _check_k(k)
    # The answer sits just before the first value above k.
    index = _first_true(0, len(values), lambda i: values[i] > k) - 1
    return index if index >= 0 else None


def count_equal(values: Sequence[Number], k: Number) -> int:
    """Return how many entries of values are equal to k.

    values is in ascending order and may hold repeated values.
    Raise ValueError when k is NaN.
    """
    _check_k(k)
    size = len(values)
    start = _first_true(0, size, lambda i: values[i] >= k)
    end = _first_true(start, size, lambda i: values[i] > k)
    return end - start


def first_index_below_descending(
    values: Sequence[Number], k: Number
) -> Optional[int]:
    """Return the smallest index i with values[i] < k, or None.

    values is in descending order and may hold repeated values.
    Raise ValueError when k is NaN.
    """
    _check_k(k)
    index = _first_true(0, len(values), lambda i: values[i] < k)
    return index if index < len(values) else None


def first_index_above_reader(
    read: Callable[[int], Optional[Number]], k: Number
) -> Optional[int]:
    """Return the smallest index i with read(i) > k, or None.

    read(i) returns the value at index i for any i >= 0, or None when i is
    past the end. The values are in ascending order. The data must end or
    hold a value above k.
    Raise ValueError when k is NaN.
    """
    _check_k(k)
    # Probe 0, 1, 3, 7, ... until the value is above k or the data has ended.
    low, high = 0, 0
    high_value = read(high)
    while high_value is not None and high_value <= k:
        low = high + 1
        high = 2 * high + 1
        high_value = read(high)

    # Everything before low is <= k, and high is above k or past the end.
    while low < high:
        middle = low + (high - low) // 2
        value = read(middle)
        if value is None or value > k:
            high, high_value = middle, value
        else:
            low = middle + 1
    return None if high_value is None else high
