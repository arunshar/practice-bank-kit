"""Incident monitor: rolling per-merchant totals that raise and clear error alerts.

Each merchant keeps a queue of recent rows plus running totals, so every row is
added once and removed once.
"""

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
        """Drop the rows that have left the window and subtract their counts."""
        cutoff = now - oldest_age
        while self.rows and self.rows[0][0] <= cutoff:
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

        events: list[_Event] = []

        # Clear alerts whose conditions no longer hold.
        if self._part == 3:
            for code in sorted(state.active):
                if not self._holds(state.failures[code], state.successes):
                    state.active.remove(code)
                    events.append((timestamp, merchant, code, "RESOLVE"))

        # Raise a new alert once the conditions are met.
        if status != SUCCESS_STATUS and status not in state.active:
            if self._holds(state.failures[status], state.successes):
                state.active.add(status)
                events.append((timestamp, merchant, status, "TRIGGER"))
        return events

    def _holds(self, failures: int, successes: int) -> bool:
        if failures < MIN_FAILURES:
            return False
        # Integer form of failures / successes > 1%, which also covers zero successes.
        return self._part == 1 or 100 * failures > successes
