"""Largest order after sorting one window (a022)."""

from typing import Sequence


def _check_size(n: int, window_size: int) -> None:
    """Reject an empty list and a window that does not fit."""
    if n == 0:
        raise ValueError("the list must not be empty")
    if type(window_size) is not int or not 1 <= window_size <= n:
        raise ValueError("window_size must be an integer from 1 to n")


def _check_permutation(order: Sequence[int]) -> None:
    """Reject anything that is not a permutation of 1..n."""
    n = len(order)
    seen = [False] * (n + 1)
    for label in order:
        # The range check comes first, so a zero or negative label never indexes.
        if type(label) is not int or not 1 <= label <= n or seen[label]:
            raise ValueError("the list must be a permutation of 1..n")
        seen[label] = True


def _sort_window(values: Sequence[int], start: int, size: int) -> list[int]:
    """Return a copy with values[start:start + size] sorted (0-based start)."""
    result = list(values)
    result[start:start + size] = sorted(result[start:start + size])
    return result


def _best_start(values: Sequence[int], size: int) -> int:
    """Return the smallest 0-based start of an optimal window."""
    n = len(values)

    # Case 1: a window that is already sorted keeps the original list,
    # and no window can beat the original list.
    run_start = 0
    for i in range(n):
        if i > 0 and values[i] < values[i - 1]:
            run_start = i
        if i - run_start + 1 == size:
            return run_start

    # Case 2: every window changes something. The last window leaves
    # positions 0..last-1 alone, so a rival must leave them alone too.
    last = n - size
    if last == 0:
        return 0
    earliest = last - 1
    while earliest > 0 and values[earliest - 1] <= values[earliest]:
        earliest -= 1
    # The run earliest..last-1 is shorter than size (case 1 failed), so the
    # slice below is not empty. The run stays in place only if nothing later
    # in the window is smaller than the end of the run.
    if min(values[last:earliest + size]) >= values[last - 1]:
        return earliest
    return last


def _next_smaller(values: Sequence[int]) -> list[int]:
    """For each index, return the next index with a smaller value, or n."""
    n = len(values)
    answer = [n] * n
    waiting: list[int] = []
    for i, value in enumerate(values):
        while waiting and values[waiting[-1]] > value:
            answer[waiting.pop()] = i
        waiting.append(i)
    return answer


def maximize_shipment_order(shipment_order: Sequence[int], window_size: int) -> list[int]:
    """Return the lexicographically largest list after sorting exactly one window.

    Raise ValueError if the list is not a permutation of 1..n or the size does not fit.
    """
    _check_size(len(shipment_order), window_size)
    _check_permutation(shipment_order)
    return _sort_window(shipment_order, _best_start(shipment_order, window_size), window_size)


def best_window_start(shipment_order: Sequence[int], window_size: int) -> int:
    """Return the smallest 1-based start of a window that gives the largest list.

    Raise ValueError if the list is not a permutation of 1..n or the size does not fit.
    """
    _check_size(len(shipment_order), window_size)
    _check_permutation(shipment_order)
    return _best_start(shipment_order, window_size) + 1


def minimize_shipment_order(shipment_order: Sequence[int], window_size: int) -> list[int]:
    """Return the lexicographically smallest list after sorting exactly one window.

    Raise ValueError if the list is not a permutation of 1..n or the size does not fit.
    """
    n = len(shipment_order)
    _check_size(n, window_size)
    _check_permutation(shipment_order)
    for position, smaller in enumerate(_next_smaller(shipment_order)):
        if smaller - position < window_size and smaller < n:
            # This is the first position that any window can lower. The latest
            # window that covers it brings in the most small labels.
            return _sort_window(shipment_order, min(position, n - window_size), window_size)
    return list(shipment_order)  # every window is already sorted


def maximize_order_with_repeats(values: Sequence[int], window_size: int) -> list[int]:
    """Return the lexicographically largest list after sorting exactly one window.

    The values may be any integers, and equal values are allowed.
    Raise ValueError if a value is not an integer or the size does not fit.
    """
    _check_size(len(values), window_size)
    if any(type(value) is not int for value in values):
        raise ValueError("every value must be an integer")
    return _sort_window(values, _best_start(values, window_size), window_size)


def best_window_starts_for_all_sizes(shipment_order: Sequence[int]) -> list[int]:
    """Return a list whose entry k - 1 is the smallest best 1-based start for size k.

    Raise ValueError if the list is empty or is not a permutation of 1..n.
    """
    n = len(shipment_order)
    _check_size(n, 1)
    _check_permutation(shipment_order)

    run_start = [0] * n
    for i in range(1, n):
        ascending = shipment_order[i - 1] < shipment_order[i]
        run_start[i] = run_start[i - 1] if ascending else i
    smaller = _next_smaller(shipment_order)

    answers: list[int] = []
    # Sizes up to the longest ascending run have a window that is already sorted.
    for i in range(n):
        if i - run_start[i] + 1 > len(answers):
            answers.append(run_start[i] + 1)
    # Larger sizes have two candidates, exactly as in _best_start.
    for size in range(len(answers) + 1, n + 1):
        last = n - size
        start = last
        if last > 0:
            earliest = run_start[last - 1]
            if smaller[last - 1] >= earliest + size:
                start = earliest
        answers.append(start + 1)
    return answers
