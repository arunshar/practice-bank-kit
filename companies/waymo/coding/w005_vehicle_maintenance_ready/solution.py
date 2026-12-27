"""w005: Vehicle readiness from maintenance events.

Base problem: is_vehicle_ready with the default tie rule.
Tie variant: the other two values of tie_rule.
Follow-ups: find_problems, ready_at and ReadinessTracker.
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Sequence

OPEN = "open"
END = "end"

END_FIRST = "end_first"
OPEN_FIRST = "open_first"
INPUT_ORDER = "input_order"

DOUBLE_OPEN = "double_open"
END_WITHOUT_OPEN = "end_without_open"
NEVER_CLOSED = "never_closed"


@dataclass(frozen=True)
class Problem:
    """Return value of find_problems: the kind of broken rule, and the entry that broke it."""

    kind: str
    time: int
    type: str


def _check_fields(action: Any, time: Any, kind: Any) -> None:
    """Raise ValueError unless the three fields form a valid entry."""
    if action not in (OPEN, END):
        raise ValueError(f"unknown action: {action!r}")
    # bool is a subclass of int, so True would otherwise pass as time 1.
    if not isinstance(time, int) or isinstance(time, bool):
        raise ValueError(f"time must be an integer: {time!r}")
    if not isinstance(kind, str) or not kind:
        raise ValueError(f"type must be a non-empty string: {kind!r}")


def _in_time_order(events: Iterable[Sequence[Any]], tie_rule: str) -> list[tuple[str, int, str]]:
    """Validate every entry, then return the entries in the order in which they happen."""
    # The rank decides which action goes first at equal times.
    ranks = {
        END_FIRST: {END: 0, OPEN: 1},
        OPEN_FIRST: {OPEN: 0, END: 1},
        INPUT_ORDER: {OPEN: 0, END: 0},
    }
    if not isinstance(tie_rule, str) or tie_rule not in ranks:
        raise ValueError(f"unknown tie rule: {tie_rule!r}")
    rank = ranks[tie_rule]

    checked: list[tuple[str, int, str]] = []
    for event in events:
        if not isinstance(event, (list, tuple)) or len(event) != 3:
            raise ValueError(f"an entry needs exactly three fields: {event!r}")
        action, time, kind = event
        _check_fields(action, time, kind)
        checked.append((action, time, kind))
    # Python's sort is stable, so entries with equal keys keep their input order.
    checked.sort(key=lambda e: (e[1], rank[e[0]]))
    return checked


def is_vehicle_ready(events: Iterable[Sequence[Any]], tie_rule: str = END_FIRST) -> bool:
    """Return True when every open has a matching end and no type is ever active twice at once."""
    active: set[str] = set()
    for action, _, kind in _in_time_order(events, tie_rule):
        if action == OPEN:
            if kind in active:
                return False  # second open of a type that is still open
            active.add(kind)
        else:
            if kind not in active:
                return False  # end with nothing to close
            active.remove(kind)
    return not active  # anything left was never closed


def find_problems(events: Iterable[Sequence[Any]], tie_rule: str = END_FIRST) -> list[Problem]:
    """Follow-up 1: Return every broken rule in the log, or an empty list when the vehicle is ready."""
    problems: list[Problem] = []
    opened_at: dict[str, int] = {}  # active type -> time of its open entry
    for action, time, kind in _in_time_order(events, tie_rule):
        if action == OPEN:
            if kind in opened_at:
                problems.append(Problem(DOUBLE_OPEN, time, kind))
            else:
                opened_at[kind] = time
        elif kind in opened_at:
            del opened_at[kind]
        else:
            problems.append(Problem(END_WITHOUT_OPEN, time, kind))
    leftovers = sorted((time, kind) for kind, time in opened_at.items())
    problems.extend(Problem(NEVER_CLOSED, time, kind) for time, kind in leftovers)
    return problems


def ready_at(events: Iterable[Sequence[Any]], query_times: Iterable[int]) -> list[bool]:
    """Follow-up 2: Return one bool per query, True when no maintenance is active at that moment."""
    log = _in_time_order(events, END_FIRST)
    for problem in find_problems(log):
        if problem.kind != NEVER_CLOSED:
            raise ValueError(f"the log has no well-defined active periods: {problem}")
    # The log is sorted, so both lists come out sorted too.
    open_times = [time for action, time, _ in log if action == OPEN]
    end_times = [time for action, time, _ in log if action == END]

    answers: list[bool] = []
    for query in query_times:
        if not isinstance(query, int) or isinstance(query, bool):
            raise ValueError(f"a query time must be an integer: {query!r}")
        started = bisect_right(open_times, query)
        finished = bisect_right(end_times, query)
        answers.append(started == finished)
    return answers


class ReadinessTracker:
    """Follow-up 3."""

    def __init__(self) -> None:
        self._active: set[str] = set()
        self._broken = False
        self._last_time: Optional[int] = None

    def record(self, action: str, time: int, type: str) -> None:
        """Raise ValueError for a malformed entry or for one that is earlier than the previous entry."""
        # All checks run before any change, so a rejected call leaves the state alone.
        _check_fields(action, time, type)
        if self._last_time is not None and time < self._last_time:
            raise ValueError(f"time {time} is earlier than {self._last_time}")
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
        """Return True when no rule has been broken so far and nothing is active now."""
        return not self._broken and not self._active


if __name__ == "__main__":
    # The interview asks you to run your own cases, so a small main is part of the answer.
    demo = [
        ("one finished job", [["open", 1, "oil"], ["end", 4, "oil"]], True),
        ("unclosed", [["open", 1, "oil"]], False),
        ("double open", [["open", 1, "oil"], ["open", 2, "oil"], ["end", 3, "oil"]], False),
        ("end without open", [["end", 2, "brake"]], False),
        ("empty", [], True),
    ]
    for name, log, expected in demo:
        got = is_vehicle_ready(log)
        print(f"{'ok  ' if got == expected else 'FAIL'} {name}: {got}")
