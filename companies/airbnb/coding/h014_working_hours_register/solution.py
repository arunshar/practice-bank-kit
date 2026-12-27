"""Working hours register: attendance, ranking, promotions, salary and double pay."""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field

DOUBLE_PAY_MULTIPLIER = 2


@dataclass(frozen=True)
class _Session:
    """One finished stay. The pay is copied in, so later promotions cannot change it."""

    start: int
    end: int
    pay: int


@dataclass
class _Pending:
    position: str
    pay: int
    not_before: int


@dataclass
class _Employee:
    position: str
    pay: int
    entered_at: int | None = None  # None means that the employee is outside
    last_event: int = 0
    worked: int = 0
    pending: _Pending | None = None
    sessions: list[_Session] = field(default_factory=list)


def _check_int(value: int, name: str) -> None:
    """Accept whole numbers of at least zero. bool is an int in Python, so refuse it."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a whole number >= 0, got {value!r}")


def _check_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


class EmployeeRegister:
    """An in-memory register of employees, their office visits and their pay."""

    def __init__(self) -> None:
        self._employees: dict[str, _Employee] = {}
        # Grant periods with every period that lies inside another one removed.
        # Both lists are then strictly increasing, and entry i is one period.
        self._grant_starts: list[int] = []
        self._grant_ends: list[int] = []

    # ---------------------------------------------------------------- level 1

    def add_employee(self, employee_id: str, position: str, pay: int) -> bool:
        """Add an employee who earns `pay` per time unit.

        Return True, or False when the id is already in use.
        """
        _check_text(employee_id, "employee_id")
        _check_text(position, "position")
        _check_int(pay, "pay")
        if employee_id in self._employees:
            return False
        self._employees[employee_id] = _Employee(position, pay)
        return True

    def enter(self, employee_id: str, timestamp: int) -> bool:
        """Record that the employee comes in at `timestamp`.

        Return True when the event is recorded. Return False, and change nothing,
        for an unknown id, for an employee who is already inside, or for a
        timestamp before the employee's last recorded event.
        """
        _check_int(timestamp, "timestamp")
        person = self._employees.get(employee_id)
        if person is None or person.entered_at is not None or timestamp < person.last_event:
            return False
        # Only an accepted entry may turn a waiting promotion into the current role.
        pending = person.pending
        if pending is not None and timestamp >= pending.not_before:
            person.position, person.pay = pending.position, pending.pay
            person.pending = None
        person.entered_at = person.last_event = timestamp
        return True

    def exit(self, employee_id: str, timestamp: int) -> bool:
        """Record that the employee leaves at `timestamp`.

        Return True when the event is recorded. Return False, and change nothing,
        for an unknown id, for an employee who is not inside, or for a timestamp
        before the matching entry.
        """
        _check_int(timestamp, "timestamp")
        person = self._employees.get(employee_id)
        if person is None or person.entered_at is None or timestamp < person.entered_at:
            return False
        # The role can change only at an entry, so the current pay is this session's pay.
        person.sessions.append(_Session(person.entered_at, timestamp, person.pay))
        person.worked += timestamp - person.entered_at
        person.entered_at = None
        person.last_event = timestamp
        return True

    def total_time(self, employee_id: str) -> int | None:
        """Return the time in finished sessions, or None for an unknown id."""
        person = self._employees.get(employee_id)
        return None if person is None else person.worked

    # ---------------------------------------------------------------- level 2

    def top_employees(self, n: int, position: str | None = None) -> list[tuple[str, int]]:
        """Return up to `n` pairs (employee_id, total time), longest time first.

        Equal times are ordered by employee id, ascending. When `position` is
        given, only employees who hold that position now are listed.
        """
        _check_int(n, "n")
        rows = (
            (employee_id, person.worked)
            for employee_id, person in self._employees.items()
            if position is None or person.position == position
        )
        return heapq.nsmallest(n, rows, key=lambda row: (-row[1], row[0]))

    # ---------------------------------------------------------------- level 3

    def schedule_promotion(
        self, employee_id: str, position: str, pay: int, not_before: int = 0
    ) -> bool:
        """Plan a new position and pay that start at a later entry.

        The promotion starts at the employee's next recorded entry whose timestamp
        is at least `not_before`. Return True when it is planned. Return False, and
        change nothing, for an unknown id or when a promotion is already waiting.
        """
        _check_text(position, "position")
        _check_int(pay, "pay")
        _check_int(not_before, "not_before")
        person = self._employees.get(employee_id)
        if person is None or person.pending is not None:
            return False
        person.pending = _Pending(position, pay, not_before)
        return True

    def current_role(self, employee_id: str) -> tuple[str, int] | None:
        """Return (position, pay) as they are now, or None for an unknown id."""
        person = self._employees.get(employee_id)
        return None if person is None else (person.position, person.pay)

    def salary(self, employee_id: str) -> int | None:
        """Return the pay for all finished sessions, or None for an unknown id.

        Each session uses the pay that was active for it. A session that qualifies
        for double pay counts twice.
        """
        person = self._employees.get(employee_id)
        if person is None:
            return None
        return sum(
            (s.end - s.start) * s.pay * self._multiplier(s) for s in person.sessions
        )

    def salary_between(self, employee_id: str, start: int, end: int) -> int | None:
        """Return the pay for the finished work between `start` and `end`.

        Only the part of a session inside the window is paid. The whole session, and
        not that part, decides whether double pay applies. Return None for an unknown
        id. Raise ValueError when `end` is before `start`.
        """
        _check_int(start, "start")
        _check_int(end, "end")
        if end < start:
            raise ValueError("end must not be before start")
        person = self._employees.get(employee_id)
        if person is None:
            return None
        total = 0
        for s in person.sessions:
            overlap = min(s.end, end) - max(s.start, start)
            if overlap > 0:
                total += overlap * s.pay * self._multiplier(s)
        return total

    # ---------------------------------------------------------------- level 4

    def add_grant_period(self, start: int, end: int) -> None:
        """Register a double-pay period from `start` to `end`, for all employees.

        It also applies to sessions that finished before this call. Raise ValueError
        unless `start` is before `end`.
        """
        _check_int(start, "start")
        _check_int(end, "end")
        if start >= end:
            raise ValueError("a grant period must start before it ends")
        if self._inside_grant(start, end):
            return  # an existing period already covers everything this one could
        # Drop the old periods that lie inside the new one. They sit side by side.
        first = bisect_left(self._grant_starts, start)
        last = bisect_right(self._grant_ends, end)
        self._grant_starts[first:last] = [start]
        self._grant_ends[first:last] = [end]

    def double_pay_total(self, extra_only: bool = False) -> int:
        """Return the double-pay compensation issued to all employees.

        This is the full doubled pay of every finished session that qualifies. With
        `extra_only`, return only the part above the normal pay.
        """
        factor = DOUBLE_PAY_MULTIPLIER - 1 if extra_only else DOUBLE_PAY_MULTIPLIER
        return sum(
            (s.end - s.start) * s.pay * factor
            for person in self._employees.values()
            for s in person.sessions
            if self._inside_grant(s.start, s.end)
        )

    def _inside_grant(self, start: int, end: int) -> bool:
        """Tell whether one single grant period contains [start, end]."""
        # Ends grow with starts, so the last period that starts in time ends latest.
        i = bisect_right(self._grant_starts, start) - 1
        return i >= 0 and self._grant_ends[i] >= end

    def _multiplier(self, session: _Session) -> int:
        inside = self._inside_grant(session.start, session.end)
        return DOUBLE_PAY_MULTIPLIER if inside else 1


class BadgeRegister(EmployeeRegister):
    """The same register, for a door that sends one kind of event."""

    def badge(self, employee_id: str, timestamp: int) -> str | None:
        """Record an entry for an employee who is outside and an exit for one inside.

        Return "entry" or "exit" for the event that was recorded. Return None, and
        change nothing, for an unknown id or a timestamp before the last event.
        """
        if self.enter(employee_id, timestamp):
            return "entry"
        if self.exit(employee_id, timestamp):
            return "exit"
        return None
