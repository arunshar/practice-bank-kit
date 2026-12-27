"""Vehicle readiness from a maintenance log.

The log is validated, put in time order and replayed once. Because a type can have at most
one active job, a set (or a dict from type to open time) is all the state the replay needs.

Public API: is_vehicle_ready, find_problems, ready_at, ReadinessTracker and Problem.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Sequence

OPEN = "open"
END = "end"

TIE_RULES = ("end_first", "open_first", "input_order")

Event = tuple[str, int, str]


@dataclass(frozen=True)
class Problem:
    """Return value of find_problems: the kind of broken rule, and the entry that broke it."""

    kind: str
    time: int
    type: str


def _is_int(value: Any) -> bool:
    """Return True for real integers. Booleans do not count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(action: Any, time: Any, kind: Any) -> None:
    """Raise ValueError if any field of an entry is malformed."""
    if action not in (OPEN, END):
        raise ValueError(f"action must be 'open' or 'end', got {action!r}")
    if not _is_int(time):
        raise ValueError(f"time must be an integer, got {time!r}")
    if not isinstance(kind, str) or not kind:
        raise ValueError(f"type must be a non-empty string, got {kind!r}")


def _ordered(events: Iterable[Sequence[Any]], tie_rule: str) -> list[Event]:
    """Validate the whole log and return it in the order in which the entries happen."""
    if tie_rule not in TIE_RULES:
        raise ValueError(f"tie_rule must be one of {TIE_RULES}, got {tie_rule!r}")

    log: list[Event] = []
    for event in events:
        if not isinstance(event, (list, tuple)) or len(event) != 3:
            raise ValueError(f"an entry must be [action, time, type], got {event!r}")
        action, time, kind = event
        _validate(action, time, kind)
        log.append((action, time, kind))

    first = END if tie_rule == "end_first" else OPEN
    log.sort(key=lambda entry: (entry[1], entry[0] != first))
    return log


def is_vehicle_ready(events: Iterable[Sequence[Any]], tie_rule: str = "end_first") -> bool:
    """Return True when every job is closed and no type ever had two active jobs.

    Time: O(n log n) for the sort. Space: O(n).
    """
    active: set[str] = set()
    for action, _, kind in _ordered(events, tie_rule):
        if action == OPEN:
            if kind in active:
                return False
            active.add(kind)
        else:
            if kind not in active:
                return False
            active.remove(kind)
    return not active


def find_problems(events: Iterable[Sequence[Any]], tie_rule: str = "end_first") -> list[Problem]:
    """Return every broken rule: replay problems in time order, then the jobs never closed."""
    problems: list[Problem] = []
    open_since: dict[str, int] = {}
    for action, time, kind in _ordered(events, tie_rule):
        if action == OPEN:
            if kind in open_since:
                problems.append(Problem("double_open", time, kind))
            else:
                open_since[kind] = time
        elif kind in open_since:
            del open_since[kind]
        else:
            problems.append(Problem("end_without_open", time, kind))

    for kind, time in sorted(open_since.items(), key=lambda item: (item[1], item[0])):
        problems.append(Problem("never_closed", time, kind))
    return problems


def ready_at(events: Iterable[Sequence[Any]], query_times: Iterable[int]) -> list[bool]:
    """For each query time, return True when no maintenance job is active at that moment.

    Time: O(n log n) to prepare the log, then O(log n) per query.
    """
    log = _ordered(events, "end_first")
    for problem in find_problems(log):
        if problem.kind != "never_closed":
            raise ValueError(f"active periods are undefined for this log: {problem}")

    starts = [time for action, time, _ in log if action == OPEN]
    stops = [time for action, time, _ in log if action == END]

    answers: list[bool] = []
    for query in query_times:
        if not _is_int(query):
            raise ValueError(f"a query time must be an integer, got {query!r}")
        opened = bisect_right(starts, query)
        closed = bisect_left(stops, query)
        answers.append(opened == closed)
    return answers


class ReadinessTracker:
    """Track readiness for a live feed. Both methods take O(1) expected time."""

    def __init__(self) -> None:
        self._active: set[str] = set()
        self._broken: bool = False
        self._last_time: Optional[int] = None

    def record(self, action: str, time: int, type: str) -> None:
        """Apply one entry. Raise ValueError if it is malformed or goes back in time."""
        _validate(action, time, type)
        if self._last_time and time < self._last_time:
            raise ValueError(f"time {time} is earlier than the last entry at {self._last_time}")
        self._last_time = time

        if action == OPEN:
            if type in self._active:
                self._broken = True
            self._active.add(type)
        elif type in self._active:
            self._active.remove(type)
        else:
            self._broken = True

    def is_ready(self) -> bool:
        """Return True when nothing is active and no rule has been broken so far."""
        return not self._broken and not self._active
