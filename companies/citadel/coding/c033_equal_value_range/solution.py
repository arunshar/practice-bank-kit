"""c033: find the range of positions that hold a given value in a sorted array.

Every range is half-open: (left, right) covers left, left + 1, ..., right - 1.
Inputs called "values" must already be in ascending order. This is not checked.
"""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Any, Callable, Optional, Sequence, Tuple, TypeVar

T = TypeVar("T")
Range = Tuple[int, int]


def _reject_nan(key: Any) -> None:
    if isinstance(key, float) and math.isnan(key):
        raise ValueError("NaN has no position in a sorted order")


def _checked(position: int, length: int) -> int:
    """Pass a search result through, or fail before it is used as an index."""
    if not 0 <= position <= length:
        raise ValueError(f"search returned {position}, outside 0..{length}")
    return position


# --------------------------------------------------------------------------
# Baseline
# --------------------------------------------------------------------------


def equal_range(values: Sequence[T], key: T) -> Range:
    """Return (left, right) covering exactly the elements equal to key.

    When key is missing, both ends are the position where it could be inserted.
    Raise ValueError for a NaN key.
    """
    return _first_at_least(values, key), _first_greater(values, key)


def _first_at_least(values: Sequence[T], key: T) -> int:
    """Return the first position whose element is not less than key.

    Return len(values) when there is none. Raise ValueError for a NaN key.
    """
    _reject_nan(key)
    return count_leading(len(values), lambda i: values[i] < key)


def _first_greater(values: Sequence[T], key: T) -> int:
    """Return the first position whose element is greater than key.

    Return len(values) when there is none. Raise ValueError for a NaN key.
    """
    _reject_nan(key)
    return count_leading(len(values), lambda i: not key < values[i])


# --------------------------------------------------------------------------
# Variant 2: only search(v), integer elements, no element reads
# --------------------------------------------------------------------------


def equal_range_integers(
    length: int,
    search: Callable[[int], int],
    key: int,
    max_value: Optional[int] = None,
) -> Range:
    """Return the range of key in a hidden sorted integer array.

    search(v) gives the first position whose element is at least v, or length.
    max_value is the largest integer the element type can hold, or None when
    there is no limit. No value above max_value is ever passed to search.
    Raise ValueError when length is negative, key is not an int (a bool is not
    accepted), key is above max_value, or the search results are not valid.
    """
    if isinstance(key, bool) or not isinstance(key, int):
        raise ValueError("key must be an int")
    if max_value is not None and key > max_value:
        raise ValueError("key is above max_value")

    def next_integer(value: int) -> Optional[int]:
        return None if value == max_value else value + 1

    return equal_range_with_next(length, search, key, next_integer)


# --------------------------------------------------------------------------
# Variant 3: other element types
# --------------------------------------------------------------------------


def next_float(key: float) -> Optional[float]:
    """Return the smallest float greater than key, or None when none exists.

    Raise ValueError for NaN.
    """
    _reject_nan(key)
    if key == math.inf:
        return None
    return math.nextafter(key, math.inf)


def next_string(key: str) -> str:
    """Return the smallest string greater than key in Python's string order."""
    # A larger string either extends key or differs from it earlier. The
    # shortest extension with the smallest character comes before all of them.
    return key + "\0"


def equal_range_with_next(
    length: int,
    search: Callable[[T], int],
    key: T,
    next_value: Callable[[T], Optional[T]],
) -> Range:
    """Return the range of key in a hidden sorted array.

    search(v) gives the first position whose element is at least v, or length.
    next_value(v) gives the smallest value greater than v, or None when v is
    the largest value of its type. Raise ValueError when length is negative,
    key is NaN, or the search results are not valid.
    """
    if length < 0:
        raise ValueError("length must not be negative")
    _reject_nan(key)
    left = _checked(search(key), length)
    following = next_value(key)
    # Nothing can be larger than the largest value, so its copies end the array.
    right = length if following is None else _checked(search(following), length)
    if right < left:
        raise ValueError("search results are not in order")
    return left, right


def equal_range_by_order(
    values: Sequence[T], key: T, comes_before: Callable[[T, T], bool]
) -> Range:
    """Return the range of elements that tie with key under comes_before.

    comes_before(a, b) says whether a is strictly earlier than b. Two items tie
    when neither comes before the other. values is sorted by the same order.
    """
    size = len(values)
    left = count_leading(size, lambda i: comes_before(values[i], key))
    right = count_leading(size, lambda i: not comes_before(key, values[i]))
    return left, right


# --------------------------------------------------------------------------
# Variant 4: a single search call plus element reads
# --------------------------------------------------------------------------


def equal_range_one_search(
    values: Sequence[T], search: Callable[[T], int], key: T
) -> Range:
    """Return the range of key while calling search exactly once.

    search(v) gives the first position whose element is at least v, or the
    array length. Elements of values may be read by position. Raise ValueError
    for a NaN key or when the search result is not valid.
    """
    _reject_nan(key)
    size = len(values)
    left = _checked(search(key), size)
    if left == size or key < values[left]:
        return left, left
    if values[left] < key:
        raise ValueError("search returned a position before the key")

    # values[left] equals key. Double the step until it passes the last copy.
    step = 1
    while left + step < size and not key < values[left + step]:
        step *= 2
    # left + step // 2 is a known copy, and left + step is past the copies.
    low = left + step // 2 + 1
    high = min(left + step, size)
    right = low + count_leading(high - low, lambda i: not key < values[low + i])
    return left, right


# --------------------------------------------------------------------------
# Variant 5: one tool that works on positions. The code above uses it too.
# --------------------------------------------------------------------------


def count_leading(length: int, holds: Callable[[int], bool]) -> int:
    """Return how many leading positions of 0..length-1 satisfy holds.

    The caller guarantees that holds is true for some leading positions and
    false for all later ones. The result is length when it is true everywhere.
    Raise ValueError when length is negative.
    """
    if length < 0:
        raise ValueError("length must not be negative")
    low, high = 0, length
    # Invariant: holds is true before low, and false from high onward.
    while low < high:
        middle = low + (high - low) // 2
        if holds(middle):
            low = middle + 1
        else:
            high = middle
    return low


# --------------------------------------------------------------------------
# Variant 6: what search(v) alone can express
# --------------------------------------------------------------------------


def same_answers_pair(
    key: Fraction, probes: Sequence[Fraction]
) -> Tuple[list[Fraction], list[Fraction]]:
    """Return two sorted arrays of equal length with different ranges of key.

    For every v in probes, the first position whose element is at least v is
    the same in both arrays.
    """
    larger = [probe for probe in probes if probe > key]
    if larger:
        hidden = (key + min(larger)) / 2  # strictly between key and all probes
    else:
        hidden = key + 1
    return [key, key], [key, hidden]
