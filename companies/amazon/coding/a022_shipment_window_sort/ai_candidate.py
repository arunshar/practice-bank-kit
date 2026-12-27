"""Shipment queue optimizer.

Sort exactly one window of neighboring positions so that the resulting list is as
large (or as small) as possible in lexicographic order. The two extreme lists are
found by comparing a constant number of candidate windows, so only one window is
ever sorted. Each function runs in O(n + k log k) time for window size k.
"""

from typing import Sequence


def _validate_window(n: int, window_size: int) -> None:
    """Raise ValueError unless 1 <= window_size <= n."""
    if n == 0:
        raise ValueError("the list must not be empty")
    if type(window_size) is not int or not 1 <= window_size <= n:
        raise ValueError("window_size must be an integer from 1 to n")


def _validate_permutation(order: Sequence[int]) -> None:
    """Raise ValueError unless order is a permutation of 1..n."""
    n = len(order)
    if any(type(label) is not int or not 1 <= label <= n for label in order):
        raise ValueError("labels must be integers from 1 to n")
    if len(set(order)) != n:
        raise ValueError("labels must be distinct")


def _apply_window(values: Sequence[int], start: int, size: int) -> list[int]:
    """Return a new list with the window at the 0-based start sorted."""
    end = start + size
    return [*values[:start], *sorted(values[start:end]), *values[end:]]


def _next_smaller_index(values: Sequence[int]) -> list[int]:
    """Return, for each index, the next index that holds a smaller value (or n)."""
    n = len(values)
    result = [n] * n
    stack: list[int] = []
    for i, value in enumerate(values):
        while stack and values[stack[-1]] > value:
            result[stack.pop()] = i
        stack.append(i)
    return result


def _least_damage_start(values: Sequence[int], size: int) -> int:
    """Return the best 0-based start when no window is already sorted.

    The last window preserves the longest prefix. The only rival starts at the
    beginning of the ascending run that ends just before the last window.
    """
    last = len(values) - size
    if last == 0:
        return 0
    run = last - 1
    while run > 0 and values[run - 1] <= values[run]:
        run -= 1
    if min(values[last:]) >= values[last - 1]:
        return run
    return last


def _best_start(order: Sequence[int], size: int) -> int:
    """Return the smallest 0-based start that gives the largest list."""
    run_length = 0
    for i, label in enumerate(order):
        run_length = run_length + 1 if i > 0 and order[i - 1] < label else 1
        if run_length == size:
            return i - size + 1
    return _least_damage_start(order, size)


def maximize_shipment_order(shipment_order: Sequence[int], window_size: int) -> list[int]:
    """Return the lexicographically largest list after sorting exactly one window."""
    _validate_window(len(shipment_order), window_size)
    _validate_permutation(shipment_order)
    start = _best_start(shipment_order, window_size)
    return _apply_window(shipment_order, start, window_size)


def best_window_start(shipment_order: Sequence[int], window_size: int) -> int:
    """Return the smallest 1-based start of a window that gives the largest list."""
    _validate_window(len(shipment_order), window_size)
    _validate_permutation(shipment_order)
    return _best_start(shipment_order, window_size) + 1


def minimize_shipment_order(shipment_order: Sequence[int], window_size: int) -> list[int]:
    """Return the lexicographically smallest list after sorting exactly one window."""
    n = len(shipment_order)
    _validate_window(n, window_size)
    _validate_permutation(shipment_order)
    next_smaller = _next_smaller_index(shipment_order)
    for position in range(n):
        smaller = next_smaller[position]
        if smaller < n and smaller - position <= window_size:
            start = min(position, n - window_size)
            return _apply_window(shipment_order, start, window_size)
    return list(shipment_order)


def maximize_order_with_repeats(values: Sequence[int], window_size: int) -> list[int]:
    """Return the largest list for arbitrary integers, where equal values are allowed."""
    n = len(values)
    _validate_window(n, window_size)
    if any(type(value) is not int for value in values):
        raise ValueError("every value must be an integer")
    for start in range(n - window_size + 1):
        window = values[start:start + window_size]
        if all(a <= b for a, b in zip(window, window[1:])):
            return list(values)
    return _apply_window(values, _least_damage_start(values, window_size), window_size)


def best_window_starts_for_all_sizes(shipment_order: Sequence[int]) -> list[int]:
    """Return a list whose entry k - 1 is the smallest best 1-based start for size k."""
    n = len(shipment_order)
    _validate_window(n, 1)
    _validate_permutation(shipment_order)

    run_start = list(range(n))
    for i in range(1, n):
        if shipment_order[i - 1] < shipment_order[i]:
            run_start[i] = run_start[i - 1]
    next_smaller = _next_smaller_index(shipment_order)

    starts: list[int] = []
    for i in range(n):
        if i - run_start[i] + 1 > len(starts):
            starts.append(run_start[i] + 1)
    for size in range(len(starts) + 1, n + 1):
        last = n - size
        best = last
        if last > 0:
            run = run_start[last - 1]
            if next_smaller[last - 1] >= run + size:
                best = run
        starts.append(best + 1)
    return starts
