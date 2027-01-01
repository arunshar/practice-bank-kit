"""u119: add step functions that are given as (timestamp, value) checkpoints."""
from __future__ import annotations

import heapq
from bisect import bisect_left
from collections.abc import Iterable, Iterator, Sequence

Checkpoint = Sequence[int]  # [timestamp, value]


def _check_point(point: Checkpoint, previous: int | None) -> tuple[int, int]:
    """Check one checkpoint against the timestamp before it."""
    if not isinstance(point, (list, tuple)) or len(point) != 2:
        raise ValueError("a checkpoint must be a pair [timestamp, value]")
    for number in point:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(number, bool) or not isinstance(number, int):
            raise ValueError("timestamps and values must be integers")
    if previous is not None and point[0] <= previous:
        raise ValueError("timestamps must strictly increase")
    return point[0], point[1]


def _check_function(function: Iterable[Checkpoint]) -> list[list[int]]:
    """Check a whole function and return a copy that shares nothing with the input."""
    copy: list[list[int]] = []
    previous = None
    for point in function:
        previous, value = _check_point(point, previous)
        copy.append([previous, value])
    return copy


def _add_two(a: list[list[int]], b: list[list[int]]) -> list[list[int]]:
    merged: list[list[int]] = []
    i = j = 0
    while i < len(a) and j < len(b):
        # Checkpoint i is the next one of `a`, so its value holds right up to its timestamp.
        time = min(a[i][0], b[j][0])
        merged.append([time, a[i][1] + b[j][1]])
        # Two separate tests, because both functions may have a checkpoint at this time.
        if a[i][0] == time:
            i += 1
        if b[j][0] == time:
            j += 1
    # One function has ended and contributes 0, so the rest of the other one is unchanged.
    merged.extend(a[i:])
    merged.extend(b[j:])
    return merged


def add_step_functions(a: Iterable[Checkpoint], b: Iterable[Checkpoint]) -> list[list[int]]:
    """Return the checkpoints [timestamp, value] of the sum of two step functions.

    The result has one checkpoint per distinct timestamp of the two inputs. Raise
    ValueError when a checkpoint is not a pair of integers or the timestamps of one
    input do not strictly increase.
    """
    return _add_two(_check_function(a), _check_function(b))


def add_many_step_functions(functions: Iterable[Iterable[Checkpoint]]) -> list[list[int]]:
    """Return the checkpoints of the sum of any number of step functions.

    The sum of no functions is []. The input rules are the same as for
    add_step_functions.
    """
    pending = [_check_function(function) for function in functions]
    while len(pending) > 1:
        halved = [_add_two(pending[i], pending[i + 1]) for i in range(0, len(pending) - 1, 2)]
        if len(pending) % 2 == 1:
            halved.append(pending[-1])
        pending = halved
    return pending[0] if pending else []


def iter_sum_of_step_functions(
    functions: Iterable[Iterable[Checkpoint]],
) -> Iterator[list[int]]:
    """Return an iterator over the checkpoints that add_many_step_functions returns.

    It reads each input only once. Raise ValueError when the iterator reaches a bad
    checkpoint.
    """
    upcoming: list[tuple[int, int, int]] = []  # (timestamp, input number, value)
    readers = [iter(function) for function in functions]
    total = 0  # the sum of the values that hold right now

    def read(number: int, previous: int | None) -> int:
        """Load the next checkpoint of one input and return its value, or 0 at the end."""
        for point in readers[number]:
            time, value = _check_point(point, previous)
            heapq.heappush(upcoming, (time, number, value))
            return value
        return 0

    for number in range(len(readers)):
        total += read(number, None)
    while upcoming:
        time = upcoming[0][0]
        yield [time, total]
        # Every input with a checkpoint at this time moves on to its next value.
        while upcoming and upcoming[0][0] == time:
            _, number, value = heapq.heappop(upcoming)
            total += read(number, time) - value


def value_at(function: Sequence[Checkpoint], time: int) -> int:
    """Return the value of one step function at a given time, or 0 after its last checkpoint.

    The caller guarantees that the function follows the input rules.
    """
    index = bisect_left(function, time, key=lambda point: point[0])
    return function[index][1] if index < len(function) else 0


def drop_repeated_values(function: Iterable[Checkpoint]) -> list[list[int]]:
    """Return the shortest list of checkpoints that describes the same step function.

    The input rules are the same as for add_step_functions.
    """
    short: list[list[int]] = []
    for time, value in _check_function(function):
        if short and short[-1][1] == value:
            short[-1][0] = time  # the same value now holds until this later time
        else:
            short.append([time, value])
    return short


def add_functions_that_start_at_checkpoints(
    a: Iterable[Checkpoint], b: Iterable[Checkpoint]
) -> list[list[int]]:
    """Return the sum when [t, v] means that the value v starts at t.

    Each function is 0 before its first checkpoint and keeps its last value forever.
    The input rules are the same as for add_step_functions.
    """
    left, right = _check_function(a), _check_function(b)
    merged: list[list[int]] = []
    i = j = 0
    value_a = value_b = 0
    while i < len(left) or j < len(right):
        time = min(points[k][0] for points, k in ((left, i), (right, j)) if k < len(points))
        if i < len(left) and left[i][0] == time:
            value_a = left[i][1]
            i += 1
        if j < len(right) and right[j][0] == time:
            value_b = right[j][1]
            j += 1
        merged.append([time, value_a + value_b])
    return merged
