"""Reference solution for j008: incident monitor that raises and clears alerts."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Iterable

MIN_FAILURES = 5
SUCCESS_STATUS = 200
DEFAULT_OLDEST_AGE = 30

_ASCII_DIGITS = frozenset("0123456789")
# (timestamp, merchant_id, status_code, event_type): this is also the sort order.
_Event = tuple[int, str, int, str]


def _parse_number(text: str, field: str) -> int:
    """Read a non-negative integer written with ASCII digits only."""
    if not text or not set(text) <= _ASCII_DIGITS:
        raise ValueError(f"{field} must be a non-negative integer, got {text!r}")
    return int(text)


def _parse_log(log: str) -> tuple[int, str, int, int]:
    fields = log.split(",")
    if len(fields) != 4:
        raise ValueError(f"a log needs exactly 4 fields, got {log!r}")
    timestamp = _parse_number(fields[0], "timestamp")
    merchant = fields[1]
    if not merchant:
        raise ValueError("merchant_id must not be empty")
    status = _parse_number(fields[2], "status_code")
    if status != SUCCESS_STATUS and not 400 <= status <= 599:
        raise ValueError(f"status_code must be 200, 4xx or 5xx, got {status}")
    return timestamp, merchant, status, _parse_number(fields[3], "count")


def _format_event(event: _Event) -> str:
    timestamp, merchant, status, kind = event
    return f"{timestamp},{kind},{merchant},{status}"


class _MerchantState:
    """Everything the monitor remembers about one merchant."""

    def __init__(self) -> None:
        self.rows: deque[tuple[int, int, int]] = deque()  # (time, status, count)
        self.successes = 0
        self.failures: defaultdict[int, int] = defaultdict(int)  # code -> count
        self.active: set[int] = set()  # codes whose alert is active

    def add(self, timestamp: int, status: int, count: int) -> None:
        self.rows.append((timestamp, status, count))
        self._change(status, count)

    def evict(self, now: int, oldest_age: int) -> None:
        # This is the only line that knows the window boundary.
        while self.rows and now - self.rows[0][0] > oldest_age:
            _, status, count = self.rows.popleft()
            self._change(status, -count)

    def _change(self, status: int, delta: int) -> None:
        if status == SUCCESS_STATUS:
            self.successes += delta
        else:
            self.failures[status] += delta


def detect_incidents(
    logs: Iterable[str], part: int = 3, oldest_age: int = DEFAULT_OLDEST_AGE
) -> list[str]:
    """Return every alert event as "timestamp,event_type,merchant_id,status_code".

    `part` is 1, 2 or 3 and selects the rules of that part of the question.
    A row counts at time T when T minus its timestamp is at most `oldest_age`.
    The result is sorted by timestamp, merchant ID, status code and event type.
    Raise ValueError for bad settings, a malformed log or unsorted logs.
    """
    monitor = IncidentMonitor(part, oldest_age)
    events: list[_Event] = []
    for log in logs:
        events.extend(monitor._step(log))
    events.sort()
    return [_format_event(event) for event in events]


class IncidentMonitor:
    """Accept logs one at a time and report the alert events each one causes.

    `part` is 1, 2 or 3 and selects the rules of that part of the question.
    A row counts at time T when T minus its timestamp is at most `oldest_age`.
    Bad settings raise ValueError.
    """

    def __init__(self, part: int = 3, oldest_age: int = DEFAULT_OLDEST_AGE) -> None:
        if part not in (1, 2, 3):
            raise ValueError("part must be 1, 2 or 3")
        if not isinstance(oldest_age, int) or oldest_age < 0:
            raise ValueError("oldest_age must be a non-negative integer")
        self._part = part
        self._oldest_age = oldest_age
        self._merchants: defaultdict[str, _MerchantState] = defaultdict(_MerchantState)
        self._last_time = 0

    def observe(self, log: str) -> list[str]:
        """Process one log and return the event strings it causes.

        The strings are sorted by status code. Raise ValueError for a malformed
        log or for a timestamp earlier than the previous one.
        """
        return [_format_event(event) for event in self._step(log)]

    def _step(self, log: str) -> list[_Event]:
        timestamp, merchant, status, count = _parse_log(log)
        if timestamp < self._last_time:
            raise ValueError("logs must be sorted by timestamp")
        self._last_time = timestamp

        state = self._merchants[merchant]
        state.evict(timestamp, self._oldest_age)
        state.add(timestamp, status, count)

        # Any code of this merchant may flip: an expired row changes its own
        # code, and a change in successes moves the bar for every code.
        events: list[_Event] = []
        for code in sorted(state.failures):
            holds = self._holds(state.failures[code], state.successes)
            if holds and code not in state.active:
                state.active.add(code)
                events.append((timestamp, merchant, code, "TRIGGER"))
            elif not holds and code in state.active and self._part == 3:
                state.active.remove(code)
                events.append((timestamp, merchant, code, "RESOLVE"))
            if state.failures[code] == 0:
                del state.failures[code]  # safe: sorted() made a copy of the keys
        return events

    def _holds(self, failures: int, successes: int) -> bool:
        if failures < MIN_FAILURES:
            return False
        # failures > 1% of successes, kept in integers so the tie is exact.
        return self._part == 1 or 100 * failures > successes
