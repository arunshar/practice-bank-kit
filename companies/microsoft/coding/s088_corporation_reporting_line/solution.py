"""Corporation class: teams, direct managers and reporting-line checks."""

from __future__ import annotations

import json
from typing import Any, Optional, Union

Result = Union[None, bool, str]


def _require_name(value: object, label: str) -> str:
    """Return value when it is a nonempty string, or raise ValueError."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a nonempty string")
    return value


class Corporation:
    """Hold each person's team and direct manager, as two separate facts."""

    def __init__(self) -> None:
        # Every known person has a team, so this map also records existence.
        self._team: dict[str, str] = {}
        # A person without an entry here has no direct manager.
        self._manager: dict[str, str] = {}

    def _require_known(self, person: object, label: str) -> str:
        name = _require_name(person, label)
        if name not in self._team:
            raise ValueError(f"unknown {label}: {name!r}")
        return name

    def setTeam(self, employee: str, team: str) -> None:
        """Add the employee with this team, or change an existing person's team.

        The employee's manager stays the same.
        Raise ValueError when either name is not a nonempty string.
        """
        _require_name(employee, "employee")
        _require_name(team, "team")
        self._team[employee] = team

    def setManager(self, employee: str, manager: Optional[str]) -> None:
        """Replace the employee's direct manager. None removes the manager.

        Raise ValueError, and change nothing, when a person is unknown, when
        the two people are the same, or when the change would make somebody
        their own direct or indirect manager.
        """
        self._require_known(employee, "employee")
        if manager is None:
            self._manager.pop(employee, None)
            return
        self._require_known(manager, "manager")

        # The new link closes a loop exactly when the employee is the proposed
        # manager or already sits somewhere above the proposed manager.
        person: Optional[str] = manager
        while person is not None:
            if person == employee:
                raise ValueError("this change would create a reporting cycle")
            person = self._manager.get(person)
        self._manager[employee] = manager

    def checkReportingLine(self, employee: str, manager: str) -> bool:
        """Return whether manager is a direct or indirect manager of employee.

        A person is not their own manager.
        Raise ValueError when either person is unknown.
        """
        self._require_known(employee, "employee")
        self._require_known(manager, "manager")
        # Starting one level up is what makes the self query False.
        person = self._manager.get(employee)
        while person is not None:
            if person == manager:
                return True
            person = self._manager.get(person)
        return False

    def getTeam(self, employee: str) -> str:
        """Return the employee's team. Raise ValueError for an unknown person."""
        return self._team[self._require_known(employee, "employee")]

    def getManager(self, employee: str) -> Optional[str]:
        """Return the direct manager, or None when there is none.

        Raise ValueError for an unknown person.
        """
        return self._manager.get(self._require_known(employee, "employee"))


def run_operations(operations: list[list[Any]]) -> list[Result]:
    """Apply the operations in order to a new Corporation and return the results.

    Each operation is [method_name, argument1, argument2], where the method
    name is "setteam", "setmanager" or "checkreportingline". The result is None
    for a successful update, a bool for a query, and "error" for an operation
    that Corporation rejects. Later operations still run after an error.
    Raise ValueError for an unknown method name or a wrong argument count.
    """
    corporation = Corporation()
    methods = {
        "setteam": corporation.setTeam,
        "setmanager": corporation.setManager,
        "checkreportingline": corporation.checkReportingLine,
    }
    results: list[Result] = []
    for operation in operations:
        # A malformed script is the caller's bug, so it is raised out here.
        if (
            not isinstance(operation, (list, tuple))
            or len(operation) != 3
            or not isinstance(operation[0], str)
            or operation[0] not in methods
        ):
            raise ValueError(f"malformed operation: {operation!r}")
        name, first, second = operation
        try:
            results.append(methods[name](first, second))
        except ValueError:
            results.append("error")
    return results


def run_json(text: str) -> str:
    """Read a JSON object with an "operations" array and return a JSON array.

    The returned text has no spaces between items.
    """
    return json.dumps(run_operations(json.loads(text)["operations"]), separators=(",", ":"))


class TeamLedCorporation:
    """Variant: a manager is set for a team, and members report to that person.

    A person who manages their own team has no manager above them.
    """

    def __init__(self) -> None:
        self._team: dict[str, str] = {}  # person -> team
        self._lead: dict[str, str] = {}  # team -> manager of that team

    def _require_known(self, person: object, label: str) -> str:
        name = _require_name(person, label)
        if name not in self._team:
            raise ValueError(f"unknown {label}: {name!r}")
        return name

    def _boss(self, person: str) -> Optional[str]:
        """Derive the direct manager from the person's team."""
        lead = self._lead.get(self._team[person])
        return None if lead == person else lead

    def setTeam(self, employee: str, team: str) -> None:
        """Add the employee with this team, or move an existing person to it.

        A person who manages some team keeps managing it after a move.
        Raise ValueError, and change nothing, when a name is not a nonempty
        string or when the move would make somebody their own indirect manager.
        """
        _require_name(employee, "employee")
        _require_name(team, "team")
        lead = self._lead.get(team)
        if employee in self._team and lead != employee:
            # Only the employee's own upward link changes, so a loop needs the
            # employee to be above the new team's manager already.
            person = lead
            while person is not None:
                if person == employee:
                    raise ValueError("this move would create a reporting cycle")
                person = self._boss(person)
        self._team[employee] = team

    def setManager(self, team: str, manager: Optional[str]) -> None:
        """Replace the manager of the team. None removes the manager.

        The team may have no members yet. Raise ValueError, and change nothing,
        when the manager is unknown or when the change would make somebody
        their own indirect manager.
        """
        _require_name(team, "team")
        if manager is None:
            self._lead.pop(team, None)
            return
        self._require_known(manager, "manager")
        if self._team[manager] != team:
            # Every member of the team would now report to the manager, so
            # no member of the team may sit above the manager.
            person = self._boss(manager)
            while person is not None:
                if self._team[person] == team:
                    raise ValueError("this change would create a reporting cycle")
                person = self._boss(person)
        self._lead[team] = manager

    def checkReportingLine(self, employee: str, manager: str) -> bool:
        """Return whether manager is a direct or indirect manager of employee.

        A person is not their own manager.
        Raise ValueError when either person is unknown.
        """
        self._require_known(employee, "employee")
        self._require_known(manager, "manager")
        person = self._boss(employee)
        while person is not None:
            if person == manager:
                return True
            person = self._boss(person)
        return False
