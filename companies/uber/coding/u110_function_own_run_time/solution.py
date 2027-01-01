"""u110: own running time of each function, computed from start and end lines."""

from collections.abc import Iterable, Iterator

ASCII_DIGITS = "0123456789"


def _parse_number(text: str, line: str) -> int:
    # str.isdigit would also accept digits from other alphabets.
    if not text or any(char not in ASCII_DIGITS for char in text):
        raise ValueError(f"expected digits 0 to 9 in {line!r}")
    return int(text)


def _parse(line: str, n: int) -> tuple[int, bool, int]:
    """Split one line into (function id, is it a start, time)."""
    if not isinstance(line, str):
        raise ValueError("a log line must be a string")
    parts = line.split(":")
    if len(parts) != 3 or parts[1] not in ("start", "end"):
        raise ValueError(f"expected id:start:time or id:end:time, got {line!r}")
    function = _parse_number(parts[0], line)
    if function >= n:
        raise ValueError(f"function id {function} is not below {n}")
    return function, parts[1] == "start", _parse_number(parts[2], line)


def _zeros(n: int) -> list[int]:
    """Check n and return one zero per function."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("n must be an integer of at least 1")
    return [0] * n


def _slices(
    n: int, logs: Iterable[str], end_offset: int
) -> Iterator[tuple[int, int | None, int, bool]]:
    """Yield (length, running, function, is_start) for each line, and check the log.

    length is the time since the previous event, and running is the function that
    was on top of the stack during that time (None when nothing was open).
    function and is_start describe the event that ends the slice.
    """
    stack: list[int] = []
    last_time = 0
    slice_start = 0
    for line in logs:
        function, is_start, time = _parse(line, n)
        # end_offset is 1 when an end covers its whole unit.
        instant = time if is_start else time + end_offset
        # The first test rejects an end before its start. The second one rejects
        # a start inside a unit that an earlier end has used.
        if time < last_time or instant < slice_start:
            raise ValueError(f"time moves backward at {line!r}")
        running = stack[-1] if stack else None
        if is_start:
            stack.append(function)
        elif running != function:
            raise ValueError(f"{line!r} does not end the latest open call")
        else:
            stack.pop()
        yield instant - slice_start, running, function, is_start
        last_time, slice_start = time, instant
    if stack:
        raise ValueError(f"{len(stack)} call(s) never end")


def _own_times(n: int, logs: Iterable[str], end_offset: int) -> list[int]:
    totals = _zeros(n)
    for length, running, _, _ in _slices(n, logs, end_offset):
        if running is not None:
            totals[running] += length
    return totals


def exclusive_time(n: int, logs: Iterable[str]) -> list[int]:
    """Return a list whose entry i is the number of units in which function i itself runs.

    Each line is "id:start:time" or "id:end:time", and an end at t covers all of
    unit t. Raise ValueError for a bad n, a broken line or a broken log.
    """
    return _own_times(n, logs, end_offset=1)


def exclusive_time_points(n: int, logs: Iterable[str]) -> list[int]:
    """Variant 2: Return the same list when every time is a point on a clock.

    A call that starts at 2 and ends at 5 lasts 3, and a call may start at the
    time at which the previous one ended.
    """
    return _own_times(n, logs, end_offset=0)


def inclusive_time(n: int, logs: Iterable[str]) -> list[int]:
    """Variant 1: Return a list whose entry i counts the units with an open call of i.

    A unit counts once for function i, however many of its calls are open.
    """
    totals = _zeros(n)
    open_calls = _zeros(n)
    opened_at = _zeros(n)  # start of the outermost open call
    clock = 0
    for length, _, function, is_start in _slices(n, logs, end_offset=1):
        clock += length
        if is_start:
            if open_calls[function] == 0:
                opened_at[function] = clock
            open_calls[function] += 1
        else:
            open_calls[function] -= 1
            # Only the outermost call adds its length.
            if open_calls[function] == 0:
                totals[function] += clock - opened_at[function]
    return totals
