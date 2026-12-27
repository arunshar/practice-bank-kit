"""Employee time tracking: sessions, ranking, promotions, pay and double-pay windows."""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from typing import Iterator


@dataclass(frozen=True)
class _Session:
    """One finished visit. The rate is copied in, so later promotions cannot change it."""

    start: int
    end: int
    rate: int


@dataclass
class _Employee:
    name: str
    position: str
    rate: int
    open_since: int | None = None  # None means that the employee is clocked out
    last_event: int = 0
    worked: int = 0
    pending: tuple[str, int] | None = None  # (position, rate) for the next clock_in
    sessions: list[_Session] = field(default_factory=list)  # in time order
    rate_history: list[tuple[int, int]] = field(default_factory=list)  # (since, rate)


class _MergedWindows:
    """A union of time windows, kept as sorted and separate [start, end) pieces."""

    def __init__(self) -> None:
        self._starts: list[int] = []
        self._ends: list[int] = []
        self._before: list[int] = []  # covered length to the left of piece i

    def add(self, start: int, end: int) -> None:
        # Pieces first..last-1 touch or overlap the new window, so they all join it.
        first = bisect_left(self._ends, start)
        last = bisect_right(self._starts, end)
        if first < last:
            start = min(start, self._starts[first])
            end = max(end, self._ends[last - 1])
        self._starts[first:last] = [start]
        self._ends[first:last] = [end]
        self._before = []
        total = 0
        for s, e in zip(self._starts, self._ends):
            self._before.append(total)
            total += e - s

    def _covered_until(self, t: int) -> int:
        """Covered length inside [0, t)."""
        i = bisect_right(self._starts, t) - 1
        if i < 0:
            return 0
        return self._before[i] + min(t, self._ends[i]) - self._starts[i]

    def covered(self, start: int, end: int) -> int:
        return self._covered_until(end) - self._covered_until(start)


def _check_int(value: int, name: str) -> None:
    """Accept whole numbers of at least zero. bool is an int in Python, so refuse it."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a whole number >= 0, got {value!r}")


def _check_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


def _check_window(start: int, end: int) -> None:
    _check_int(start, "start")
    _check_int(end, "end")
    if end < start:
        raise ValueError("end must not be before start")


class TimeTracker:
    """An in-memory record of employees, their work sessions and their pay.

    The first employee added gets the id "e1", the second gets "e2", and so on.
    Every method that takes an employee_id raises ValueError for an unknown id.
    """

    def __init__(self, tie_break: str = "employee_id") -> None:
        """Set the order of equal totals in top_k_workers.

        `tie_break` is "employee_id" or "name". Any other value raises ValueError.
        """
        if tie_break not in ("employee_id", "name"):
            raise ValueError('tie_break must be "employee_id" or "name"')
        self._tie_break = tie_break
        self._employees: dict[str, _Employee] = {}
        self._double_pay = _MergedWindows()

    # ---------------------------------------------------------------- level 1

    def add_employee(self, name: str, position: str, hourly_salary: int) -> None:
        """Add an employee under the next free id. Two employees may share a name."""
        _check_text(name, "name")
        _check_text(position, "position")
        _check_int(hourly_salary, "hourly_salary")
        employee_id = f"e{len(self._employees) + 1}"
        self._employees[employee_id] = _Employee(name, position, hourly_salary)

    def clock_in(self, employee_id: str, timestamp: int) -> None:
        """Start a session at `timestamp`.

        The call is ignored when the employee is already clocked in. Otherwise a
        timestamp before the employee's last recorded event raises ValueError.
        """
        person = self._get(employee_id)
        _check_int(timestamp, "timestamp")
        if person.open_since is not None:
            return
        self._check_order(person, timestamp)
        # Only an accepted clock_in may turn a waiting promotion into the current role.
        if person.pending is not None:
            person.position, person.rate = person.pending
            person.pending = None
            person.rate_history.append((timestamp, person.rate))
        elif not person.rate_history:
            person.rate_history.append((timestamp, person.rate))
        person.open_since = person.last_event = timestamp

    def clock_out(self, employee_id: str, timestamp: int) -> None:
        """End the open session at `timestamp`.

        The call is ignored when the employee is not clocked in. Otherwise a
        timestamp before the matching clock_in raises ValueError.
        """
        person = self._get(employee_id)
        _check_int(timestamp, "timestamp")
        if person.open_since is None:
            return
        self._check_order(person, timestamp)
        # A rate changes only at a clock_in, so one rate holds for the whole session.
        person.sessions.append(_Session(person.open_since, timestamp, person.rate))
        person.worked += timestamp - person.open_since
        person.open_since = None
        person.last_event = timestamp

    # ---------------------------------------------------------------- level 2

    def get_total_work_time(self, employee_id: str) -> int:
        """Return the total length of the employee's finished sessions."""
        return self._get(employee_id).worked

    def top_k_workers(self, k: int) -> list[str]:
        """Return up to `k` employee ids, largest total of finished time first.

        Equal totals follow the tie_break of the constructor, ascending. With
        "name", employees who also share a name are ordered by id. Ids are compared
        as strings, so "e10" comes before "e2".
        """
        _check_int(k, "k")

        def rank(employee_id: str) -> tuple[int, str, str]:
            person = self._employees[employee_id]
            name = person.name if self._tie_break == "name" else ""
            return (-person.worked, name, employee_id)

        return heapq.nsmallest(k, self._employees, key=rank)

    # ---------------------------------------------------------------- level 3

    def set_promotion(self, employee_id: str, new_position: str, new_hourly_salary: int) -> None:
        """Plan a role that starts at the employee's next accepted clock_in.

        A later call replaces a promotion that is still waiting.
        """
        person = self._get(employee_id)
        _check_text(new_position, "new_position")
        _check_int(new_hourly_salary, "new_hourly_salary")
        person.pending = (new_position, new_hourly_salary)

    def current_role(self, employee_id: str) -> tuple[str, int]:
        """Return (position, hourly_salary) as they are now."""
        person = self._get(employee_id)
        return person.position, person.rate

    def calculate_pay(
        self, employee_id: str, start: int, end: int, include_open: bool = False
    ) -> int:
        """Return the pay for work between `start` and `end`, double pay included.

        The salary counts per time unit. Each part of a session is paid at the rate
        of that session, and twice that rate inside a double-pay window. An open
        session pays nothing, unless `include_open` is true. Then it is paid as if it
        ran until `end`. Raise ValueError when `end` is before `start`.
        """
        person = self._get(employee_id)
        _check_window(start, end)
        return sum(
            rate * (hi - lo + self._double_pay.covered(lo, hi))
            for lo, hi, rate in self._pieces(person, start, end, include_open)
        )

    # ---------------------------------------------------------------- level 4

    def set_double_pay(self, start: int, end: int) -> None:
        """Pay every employee twice the normal rate between `start` and `end`.

        Time inside several windows is still paid twice, not more. The window also
        applies to sessions that were recorded before this call. A window with
        start == end changes nothing. Raise ValueError when `end` is before `start`.
        """
        _check_window(start, end)
        if start < end:
            self._double_pay.add(start, end)

    # --------------------------------------------------------------- variants

    def calculate_single_rate_pay(self, employee_id: str, start: int, end: int) -> int:
        """Return the same pay as calculate_pay for a window that has one rate.

        Raise ValueError when a promotion started strictly between `start` and
        `end`, or when `end` is before `start`. A promotion that started at the
        employee's first clock_in never counts as inside, because no work came before.
        """
        person = self._get(employee_id)
        _check_window(start, end)
        rate = person.rate_history[0][1] if person.rate_history else person.rate
        # Entry 0 is the first clock_in. No work comes before it, so it never splits a
        # window, even when a promotion was waiting. Every later entry is a promotion.
        for since, new_rate in person.rate_history[1:]:
            if start < since < end:
                raise ValueError("a promotion starts inside the window")
            if since <= start:
                rate = new_rate
        units = 0
        for lo, hi, _ in self._pieces(person, start, end, False):
            units += hi - lo + self._double_pay.covered(lo, hi)
        return rate * units

    def get_total_grant(self, start: int, end: int) -> int:
        """Return the extra pay that double-pay windows add between `start` and `end`.

        This is the sum over all employees and their finished sessions. It holds only
        the part above the normal pay. Raise ValueError when `end` is before `start`.
        """
        _check_window(start, end)
        return sum(
            rate * self._double_pay.covered(lo, hi)
            for person in self._employees.values()
            for lo, hi, rate in self._pieces(person, start, end, False)
        )

    # ---------------------------------------------------------------- helpers

    def _get(self, employee_id: str) -> _Employee:
        if not isinstance(employee_id, str) or employee_id not in self._employees:
            raise ValueError(f"unknown employee_id {employee_id!r}")
        return self._employees[employee_id]

    @staticmethod
    def _check_order(person: _Employee, timestamp: int) -> None:
        if timestamp < person.last_event:
            raise ValueError("timestamp is before the employee's last recorded event")

    @staticmethod
    def _pieces(
        person: _Employee, start: int, end: int, include_open: bool
    ) -> Iterator[tuple[int, int, int]]:
        """Yield (lo, hi, rate) for each session part inside [start, end)."""
        sessions = person.sessions
        # Sessions do not overlap, so their ends are sorted too. Skip the ones that
        # finished by `start`, and stop at the first one that begins at `end` or later.
        for i in range(bisect_right(sessions, start, key=lambda s: s.end), len(sessions)):
            session = sessions[i]
            if session.start >= end:
                return
            yield max(session.start, start), min(session.end, end), session.rate
        if include_open and person.open_since is not None and person.open_since < end:
            yield max(person.open_since, start), end, person.rate
