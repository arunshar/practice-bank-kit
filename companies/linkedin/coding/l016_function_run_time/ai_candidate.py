"""Inclusive and exclusive function times from a single-threaded call log.

Every public function replays the log once. The replay keeps a stack of the open
calls and reports the time that passes between neighboring lines, so each
function only decides which calls receive that time.
"""

from collections.abc import Iterable, Iterator

DIGITS = frozenset("0123456789")


def _parse_line(line: str) -> tuple[str, str, int]:
    """Split "function_id:event:timestamp" into its three fields."""
    if not isinstance(line, str):
        raise ValueError(f"log line must be a string, got {line!r}")
    fields = line.rsplit(":", 2)
    if len(fields) != 3:
        raise ValueError(f"malformed log line: {line!r}")
    name, event, stamp = fields
    if not name:
        raise ValueError(f"missing function id: {line!r}")
    if event not in ("start", "end"):
        raise ValueError(f"unknown event: {line!r}")
    if not stamp or not DIGITS.issuperset(stamp):
        raise ValueError(f"invalid timestamp: {line!r}")
    return name, event, int(stamp)


def _validate_target(target: str) -> None:
    if not isinstance(target, str) or not target:
        raise ValueError("target must be a non-empty string")


def _replay(
    logs: Iterable[str], end_shift: int = 0, now: int | None = None
) -> Iterator[tuple[int, list[str], str | None, str | None]]:
    """Yield (elapsed, stack, name, event) for each line of the log.

    elapsed is the time since the previous line, and stack holds the calls that
    were open during that time, outermost first. The line itself is applied
    after the yield. end_shift is added to every end timestamp. When now is
    given, calls may stay open and a last item covers the time up to now.
    """
    stack: list[str] = []
    previous_stamp = 0
    clock = 0
    for line in logs:
        name, event, stamp = _parse_line(line)
        if stamp < previous_stamp:
            raise ValueError(f"timestamp goes backward: {line!r}")
        if event == "end" and (not stack or stack[-1] != name):
            raise ValueError(f"end does not match the latest open call: {line!r}")
        moment = stamp + end_shift if event == "end" else stamp
        yield moment - clock, stack, name, event
        if event == "start":
            stack.append(name)
        else:
            stack.pop()
        previous_stamp = stamp
        clock = moment

    if now is not None:
        if now < clock:
            raise ValueError("now is earlier than the last log line")
        yield now - clock, stack, None, None
    elif stack:
        raise ValueError(f"{len(stack)} call(s) never end")


def _sum_target(
    replay: Iterable[tuple[int, list[str], str | None, str | None]], target: str
) -> tuple[int, int]:
    """Add up the time with target on the stack and with target on top of it."""
    inclusive = exclusive = 0
    for elapsed, stack, _, _ in replay:
        if target in stack:
            inclusive += elapsed
            if stack[-1] == target:
                exclusive += elapsed
    return inclusive, exclusive


def target_times(logs: Iterable[str], target: str) -> tuple[int, int]:
    """Return (inclusive, exclusive) time of target over the whole log.

    Overlapping calls of target count once in the inclusive time. A target that
    never runs gives (0, 0). Raise ValueError for invalid input.
    """
    _validate_target(target)
    return _sum_target(_replay(logs), target)


def target_times_every_call(logs: Iterable[str], target: str) -> tuple[int, int]:
    """Return (inclusive, exclusive), counting the full length of every call."""
    _validate_target(target)
    inclusive = exclusive = 0
    clock = 0
    started: list[int] = []
    for elapsed, stack, name, event in _replay(logs):
        clock += elapsed
        if stack and stack[-1] == target:
            exclusive += elapsed
        if name == target:
            if event == "start":
                started.append(clock)
            else:
                inclusive += clock - started.pop()
    return inclusive, exclusive


def target_times_whole_units(logs: Iterable[str], target: str) -> tuple[int, int]:
    """Return (inclusive, exclusive) when an end at t covers all of unit t.

    A call that starts at 2 and ends at 5 lasts 4.
    """
    _validate_target(target)
    return _sum_target(_replay(logs, end_shift=1), target)


def target_times_so_far(
    logs: Iterable[str], target: str, now: int
) -> tuple[int, int]:
    """Return (inclusive, exclusive) up to now for a log with unfinished calls."""
    _validate_target(target)
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise ValueError("now must be a non-negative integer")
    return _sum_target(_replay(logs, now=now), target)


def all_function_times(logs: Iterable[str]) -> dict[str, tuple[int, int]]:
    """Return {function_id: (inclusive, exclusive)} for every function in the log."""
    inclusive: dict[str, int] = {}
    exclusive: dict[str, int] = {}
    clock = 0
    started: list[int] = []
    for elapsed, stack, name, event in _replay(logs):
        clock += elapsed
        if stack:
            exclusive[stack[-1]] += elapsed
        if event == "start":
            inclusive.setdefault(name, 0)
            exclusive.setdefault(name, 0)
            started.append(clock)
        else:
            inclusive[name] += clock - started.pop()
    return {name: (inclusive[name], exclusive[name]) for name in inclusive}


def target_times_keep_grandchildren(
    logs: Iterable[str], target: str
) -> tuple[int, int]:
    """Return (inclusive, exclusive), leaving out only what a child itself runs."""
    _validate_target(target)
    inclusive = exclusive = 0
    open_calls = 0
    for elapsed, stack, name, event in _replay(logs):
        if open_calls:
            inclusive += elapsed
            if stack[-1] == target or stack[-2] != target:
                exclusive += elapsed
        if name == target:
            open_calls += 1 if event == "start" else -1
    return inclusive, exclusive
