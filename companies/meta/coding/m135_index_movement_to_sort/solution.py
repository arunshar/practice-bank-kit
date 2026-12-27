"""Smallest total index movement when an array is sorted (bank entry m135)."""

from __future__ import annotations

_DIGITS = frozenset("0123456789")
_MAX_N = 10**5
_MAX_ABS_VALUE = 10**9


def destinations(a: list[int]) -> list[int]:
    """Return the new position of every element in one cheapest pairing.

    Item i of the result is the position that a[i] takes after sorting a in
    ascending order. Equal values keep their old relative order. Positions
    start at 0. The input list is not changed.
    """
    # Python's sort is stable, so equal values stay in their original order.
    order = sorted(range(len(a)), key=a.__getitem__)
    result = [0] * len(a)
    for new_index, old_index in enumerate(order):
        result[old_index] = new_index
    return result


def min_total_movement(a: list[int]) -> int:
    """Return the smallest sum of |old position - new position| after sorting.

    Every element is paired with one element of the same value in the sorted
    array. An empty list gives 0. The input list is not changed.
    """
    order = sorted(range(len(a)), key=a.__getitem__)
    return sum(abs(old - new) for new, old in enumerate(order))


def min_total_movement_in_range(a: list[int], low: int, high: int) -> int:
    """Return the same cost as min_total_movement for values in [low, high].

    Raise ValueError if low > high or if any value lies outside the range.
    """
    if low > high:
        raise ValueError("low must not exceed high")
    # Count each value. A negative list index would wrap, so check bounds first.
    next_slot = [0] * (high - low + 1)
    for value in a:
        if not low <= value <= high:
            raise ValueError(f"value {value} is outside [{low}, {high}]")
        next_slot[value - low] += 1
    # Turn counts into the first sorted position of each value.
    start = 0
    for key, count in enumerate(next_slot):
        next_slot[key] = start
        start += count
    # Hand out the positions of each value from left to right.
    total = 0
    for old_index, value in enumerate(a):
        total += abs(old_index - next_slot[value - low])
        next_slot[value - low] += 1
    return total


def min_adjacent_swaps(a: list[int]) -> int:
    """Return the fewest swaps of neighboring elements that sort a ascending.

    The input list is not changed.
    """
    # Count pairs that are out of order with a bottom-up merge sort.
    # It is iterative, so there is no recursion limit to worry about.
    current = list(a)
    n = len(current)
    swaps = 0
    width = 1
    while width < n:
        merged: list[int] = []
        for left in range(0, n, 2 * width):
            mid = min(left + width, n)
            right = min(left + 2 * width, n)
            i, j = left, mid
            while i < mid and j < right:
                # Take the left item on a tie: equal values never need a swap.
                if current[i] <= current[j]:
                    merged.append(current[i])
                    i += 1
                else:
                    merged.append(current[j])
                    j += 1
                    swaps += mid - i  # it jumps over every item left in the run
            merged.extend(current[i:mid])
            merged.extend(current[j:right])
        current = merged
        width *= 2
    return swaps


def _parse_int(token: str) -> int:
    body = token[1:] if token.startswith("-") else token
    if not body or any(ch not in _DIGITS for ch in body):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Read n and then n integers from text and return the cost as a string.

    Raise ValueError if a token is not an integer, if n is outside 1..100000,
    if the number of values differs from n, or if a value is outside
    -1000000000..1000000000.
    """
    tokens = text.split()
    if not tokens:
        raise ValueError("empty input")
    n = _parse_int(tokens[0])
    if not 1 <= n <= _MAX_N:
        raise ValueError("n is out of range")
    if len(tokens) - 1 != n:
        raise ValueError("the number of values differs from n")
    values = [_parse_int(token) for token in tokens[1:]]
    if any(abs(value) > _MAX_ABS_VALUE for value in values):
        raise ValueError("a value is out of range")
    return str(min_total_movement(values))
