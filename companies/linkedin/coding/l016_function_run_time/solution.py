"""Inclusive and exclusive time of a function, computed from start and end lines."""

from collections.abc import Iterable, Iterator

ASCII_DIGITS = "0123456789"


def _parse(line: str) -> tuple[str, bool, int]:
    """Split one line into (function id, is it a start, timestamp)."""
    if not isinstance(line, str):
        raise ValueError("a log line must be a string")
    # Split from the right, because a function id may contain colons.
    parts = line.rsplit(":", 2)
    if len(parts) != 3:
        raise ValueError(f"expected id:event:timestamp, got {line!r}")
    name, event, stamp = parts
    if not name:
        raise ValueError(f"empty function id in {line!r}")
    if event not in ("start", "end"):
        raise ValueError(f"unknown event in {line!r}")
    # str.isdigit would also accept digits from other alphabets.
    if not stamp or any(char not in ASCII_DIGITS for char in stamp):
        raise ValueError(f"bad timestamp in {line!r}")
    return name, event == "start", int(stamp)


def _check_target(target: str) -> None:
    if not isinstance(target, str) or not target:
        raise ValueError("target must be a non-empty string")


def _intervals(
    logs: Iterable[str], end_offset: int = 0, now: int | None = None
) -> Iterator[tuple[int, str | None, str | None, bool]]:
    """Yield (gap, running, name, is_start) for each line, and check the log.

    gap is the time since the previous line, and running is the function that
    was on top of the stack during that gap (None when nothing was open).
    name and is_start describe the line that closes the gap. When now is given,
    open calls are allowed and one last gap up to now has name None.
    """
    stack: list[str] = []
    last_stamp = 0
    last_instant = 0
    for line in logs:
        name, is_start, stamp = _parse(line)
        # end_offset is 1 when an end covers its whole time unit.
        instant = stamp if is_start else stamp + end_offset
        if stamp < last_stamp or instant < last_instant:
            raise ValueError(f"time moves backward at {line!r}")
        running = stack[-1] if stack else None
        if is_start:
            stack.append(name)
        elif running != name:
            raise ValueError(f"{line!r} does not end the latest open call")
        else:
            stack.pop()
        yield instant - last_instant, running, name, is_start
        last_stamp, last_instant = stamp, instant

    if now is None:
        if stack:
            raise ValueError(f"{len(stack)} call(s) never end")
        return
    if now < last_instant:
        raise ValueError("now is earlier than the last line")
    yield now - last_instant, stack[-1] if stack else None, None, False


def _target_sweep(
    intervals: Iterable[tuple[int, str | None, str | None, bool]],
    target: str,
    every_call: bool = False,
) -> tuple[int, int]:
    inclusive = exclusive = 0
    open_calls = 0  # Calls of the target that are open right now.
    for gap, running, name, is_start in intervals:
        # First charge the gap to the state that held before this line.
        if running == target:
            exclusive += gap
        if open_calls:
            inclusive += gap * open_calls if every_call else gap
        # Then apply the line.
        if name == target:
            open_calls += 1 if is_start else -1
    return inclusive, exclusive


def target_times(logs: Iterable[str], target: str) -> tuple[int, int]:
    """Return the pair (inclusive, exclusive) of the target over the whole log.

    Each line is "function_id:event:timestamp". The inclusive time counts every
    moment with at least one open call of the target once. A target that never
    runs gives (0, 0). Raise ValueError for a broken line, a broken log or an
    empty target.
    """
    _check_target(target)
    return _target_sweep(_intervals(logs), target)


def target_times_every_call(logs: Iterable[str], target: str) -> tuple[int, int]:
    """Return (inclusive, exclusive), adding the full length of each target call.

    A call of the target inside another call of the target adds its length to
    the inclusive time again. All other rules are those of target_times.
    """
    _check_target(target)
    return _target_sweep(_intervals(logs), target, every_call=True)


def target_times_whole_units(logs: Iterable[str], target: str) -> tuple[int, int]:
    """Return (inclusive, exclusive) when an end at t covers all of unit t.

    A call that starts at 2 and ends at 5 lasts 4. A start at t after an end at
    t raises ValueError. All other rules are those of target_times.
    """
    _check_target(target)
    return _target_sweep(_intervals(logs, end_offset=1), target)


def target_times_so_far(
    logs: Iterable[str], target: str, now: int
) -> tuple[int, int]:
    """Return (inclusive, exclusive) up to now, when some calls may still be open.

    Raise ValueError when now is not an integer of at least 0 or is earlier than
    the last line. All other rules are those of target_times.
    """
    _check_target(target)
    # bool is a subclass of int, so it needs its own test.
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise ValueError("now must be an integer of at least 0")
    return _target_sweep(_intervals(logs, now=now), target)


def target_times_keep_grandchildren(
    logs: Iterable[str], target: str
) -> tuple[int, int]:
    """Return (inclusive, exclusive), leaving out only what a child itself runs.

    A child is another function that the target calls directly. What runs below
    a child stays in the exclusive result. All other rules are those of
    target_times.
    """
    _check_target(target)
    inclusive = exclusive = 0
    open_calls = 0
    stack: list[str] = []
    for gap, running, name, is_start in _intervals(logs):
        if open_calls:
            inclusive += gap
            # A running child has the target directly below it. When the top
            # is not the target, an open target call lies deeper, so
            # stack[-2] exists.
            if running == target or stack[-2] != target:
                exclusive += gap
        if is_start:
            stack.append(name)
        else:
            stack.pop()
        if name == target:
            open_calls += 1 if is_start else -1
    return inclusive, exclusive


def all_function_times(logs: Iterable[str]) -> dict[str, tuple[int, int]]:
    """Return a dictionary from each function id in the log to (inclusive, exclusive).

    Each pair equals the result of target_times for that id. Raise ValueError
    for a broken line or a broken log.
    """
    clock = 0
    inclusive: dict[str, int] = {}
    exclusive: dict[str, int] = {}
    open_calls: dict[str, int] = {}
    opened_at: dict[str, int] = {}  # Start of the outermost open call.
    for gap, running, name, is_start in _intervals(logs):
        clock += gap
        if running is not None:
            exclusive[running] += gap
        if is_start:
            if name not in inclusive:
                inclusive[name] = exclusive[name] = open_calls[name] = 0
            if open_calls[name] == 0:
                opened_at[name] = clock
            open_calls[name] += 1
        else:
            open_calls[name] -= 1
            # Only the outermost call adds to the inclusive time.
            if open_calls[name] == 0:
                inclusive[name] += clock - opened_at[name]
    return {name: (inclusive[name], exclusive[name]) for name in inclusive}
