"""Count non-decreasing arrays whose elements have required digit sums."""

from __future__ import annotations

from bisect import bisect_left
from itertools import accumulate
from typing import Dict, List, Optional, Sequence

MODULUS = 1_000_000_007
MAX_VALUE = 5000


def count_arrays(required_sum: Sequence[int], max_value: int = MAX_VALUE) -> int:
    """Return the number of valid arrays, modulo MODULUS.

    A valid array is non-decreasing, has the same length as required_sum, uses
    values from 1 to max_value, and has digit sum required_sum[i] at index i.
    Raise ValueError when required_sum is empty, when an entry is not a
    positive integer, or when max_value is not a positive integer.
    """
    _validate(required_sum, max_value)
    return _count_by_groups(required_sum, 1, max_value, strict=False)


def count_arrays_basic(required_sum: Sequence[int], max_value: int = MAX_VALUE) -> int:
    """Return the same result as count_arrays, under the same input rules.

    This is the first version to write in the assessment.
    """
    _validate(required_sum, max_value)
    sums = [_digit_sum(v) for v in range(max_value + 1)]
    # Index v holds the number of valid prefixes whose last value is v.
    # Index 0 is never a legal value, so it stays at zero.
    ways = [0] + [1 if sums[v] == required_sum[0] else 0
                  for v in range(1, max_value + 1)]
    for target in required_sum[1:]:
        running = 0
        next_ways = [0] * (max_value + 1)
        for v in range(1, max_value + 1):
            running += ways[v]  # Now it covers every previous value <= v.
            if sums[v] == target:
                next_ways[v] = running % MODULUS
        ways = next_ways
    return sum(ways) % MODULUS


def count_strictly_increasing(
    required_sum: Sequence[int], max_value: int = MAX_VALUE
) -> int:
    """Return the count, modulo MODULUS, when every element must be larger
    than the one before it. The other rules are those of count_arrays.
    """
    _validate(required_sum, max_value)
    return _count_by_groups(required_sum, 1, max_value, strict=True)


def count_arrays_in_range(required_sum: Sequence[int], low: int, high: int) -> int:
    """Return the count, modulo MODULUS, when values run from low to high,
    both included. The other rules are those of count_arrays.

    Raise ValueError unless low and high are integers with 1 <= low <= high.
    """
    _validate(required_sum, high)
    if not _is_int(low) or not 1 <= low <= high:
        raise ValueError("the range must satisfy 1 <= low <= high")
    return _count_by_groups(required_sum, low, high, strict=False)


def smallest_array(
    required_sum: Sequence[int], max_value: int = MAX_VALUE
) -> Optional[List[int]]:
    """Return the lexicographically smallest valid array, or None when no
    valid array exists. The input rules are those of count_arrays.
    """
    _validate(required_sum, max_value)
    groups = _group_by_digit_sum(1, max_value)
    result: List[int] = []
    previous = 1
    for target in required_sum:
        group = groups.get(target, [])
        index = bisect_left(group, previous)  # The first value >= previous.
        if index == len(group):
            return None
        previous = group[index]
        result.append(previous)
    return result


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(required_sum: Sequence[int], max_value: int) -> None:
    if not _is_int(max_value) or max_value < 1:
        raise ValueError("the largest value must be a positive integer")
    if len(required_sum) == 0:
        raise ValueError("required_sum must not be empty")
    for target in required_sum:
        if not _is_int(target) or target < 1:
            raise ValueError("every required digit sum must be a positive integer")


def _digit_sum(value: int) -> int:
    """Return the sum of the decimal digits of a non-negative integer."""
    total = 0
    while value:
        value, digit = divmod(value, 10)
        total += digit
    return total


def _group_by_digit_sum(low: int, high: int) -> Dict[int, List[int]]:
    """Map each digit sum to its values in increasing order."""
    groups: Dict[int, List[int]] = {}
    for value in range(low, high + 1):
        groups.setdefault(_digit_sum(value), []).append(value)
    return groups


def _count_by_groups(
    required_sum: Sequence[int], low: int, high: int, strict: bool
) -> int:
    groups = _group_by_digit_sum(low, high)
    values = groups.get(required_sum[0], [])
    ways = [1] * len(values)  # ways[j] counts prefixes that end at values[j].
    for target in required_sum[1:]:
        next_values = groups.get(target, [])
        # prefix[j] is the sum of the first j entries of ways.
        prefix = list(accumulate(ways, initial=0))
        next_ways: List[int] = []
        j = 0  # The number of previous values that may come before v.
        for v in next_values:
            while j < len(values) and (
                values[j] < v or (not strict and values[j] == v)
            ):
                j += 1
            next_ways.append(prefix[j] % MODULUS)
        values, ways = next_values, next_ways
    return sum(ways) % MODULUS
