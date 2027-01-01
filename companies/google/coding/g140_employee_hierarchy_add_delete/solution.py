"""g140: Employee hierarchy with add, delete, move and replacement by seniority."""

from __future__ import annotations

from collections.abc import Hashable, Mapping
from typing import Optional


class _Employee:
    """One person: links up and down, plus the two ranking facts."""

    __slots__ = ("id", "manager", "reports", "level", "joined")

    def __init__(
        self, employee_id: Hashable, manager: Optional[_Employee], level: int, joined: int
    ) -> None:
        self.id = employee_id
        self.manager = manager
        self.reports: dict[Hashable, _Employee] = {}
        self.level = level
        self.joined = joined


class EmployeeHierarchy:
    """A reporting tree with one CEO at the top.

    Deleting a manager gives their direct reports to the manager one step up.
    Deleting the CEO follows ceo_policy, which is "promote" or "reject".
    """

    def __init__(self, ceo_policy: str = "promote") -> None:
        if ceo_policy not in ("promote", "reject"):
            raise ValueError(f"unknown CEO policy: {ceo_policy!r}")
        self._ceo_policy = ceo_policy
        self._people: dict[Hashable, _Employee] = {}
        self._ceo: Optional[_Employee] = None
        self._next_joined = 0

    def _require(self, employee_id: Hashable) -> _Employee:
        if employee_id not in self._people:
            raise ValueError(f"unknown employee: {employee_id!r}")
        return self._people[employee_id]

    def _insert(self, employee_id: Hashable, manager_id: Optional[Hashable], level: int) -> None:
        if employee_id is None:
            raise ValueError("an employee id must not be None")
        if employee_id in self._people:
            raise ValueError(f"employee already exists: {employee_id!r}")
        manager = None
        if manager_id is None:
            if self._ceo is not None:
                raise ValueError("the chart already has a CEO")
        else:
            # A new person has no reports, so this link cannot close a cycle.
            # It also rejects a person who is listed as their own manager.
            manager = self._require(manager_id)
        person = _Employee(employee_id, manager, level, self._next_joined)
        self._next_joined += 1
        self._people[employee_id] = person
        if manager is None:
            self._ceo = person
        else:
            manager.reports[employee_id] = person

    def addEmployee(self, employee_id: Hashable, manager_id: Optional[Hashable]) -> None:
        """Add a new employee under an existing manager. None as manager adds the CEO.

        Raise ValueError, and change nothing, when the id is None or taken,
        when the manager is unknown, or when a second CEO would appear.
        """
        self._insert(employee_id, manager_id, 0)

    def deleteEmployee(self, employee_id: Hashable) -> None:
        """Remove the employee and keep everybody else in one tree.

        Raise ValueError, and change nothing, when the employee is unknown, or
        when the policy is "reject" and the CEO still has direct reports.
        """
        person = self._require(employee_id)
        if person.manager is not None:
            for report in person.reports.values():
                report.manager = person.manager
                person.manager.reports[report.id] = report
            del person.manager.reports[employee_id]
        elif not person.reports:
            self._ceo = None
        elif self._ceo_policy == "reject":
            raise ValueError("the CEO still has direct reports")
        else:
            heir = min(person.reports.values(), key=lambda report: report.joined)
            self._take_seat(person, heir)
        del self._people[employee_id]

    def _take_seat(self, old: _Employee, new: _Employee) -> None:
        """Put new, who sits somewhere below old, in old's place.

        new keeps their own reports and also receives old's other reports.
        """
        assert new.manager is not None
        del new.manager.reports[new.id]
        for report in old.reports.values():
            report.manager = new
            new.reports[report.id] = report
        new.manager = old.manager
        if old.manager is None:
            self._ceo = new
        else:
            del old.manager.reports[old.id]
            old.manager.reports[new.id] = new

    def moveEmployee(self, employee_id: Hashable, new_manager_id: Hashable) -> None:
        """Give the employee a new manager. Their own reports move with them.

        Raise ValueError, and change nothing, when a person is unknown or when
        the move would put somebody above themselves.
        """
        person = self._require(employee_id)
        new_manager = self._require(new_manager_id)
        above: Optional[_Employee] = new_manager
        while above is not None:
            if above is person:
                raise ValueError("this move would create a reporting cycle")
            above = above.manager
        # Only the CEO has no manager, and the climb above always meets the CEO.
        assert person.manager is not None
        del person.manager.reports[employee_id]
        person.manager = new_manager
        new_manager.reports[employee_id] = person

    def getCeo(self) -> Optional[Hashable]:
        """Return the CEO's id, or None for an empty chart."""
        return None if self._ceo is None else self._ceo.id

    def getManager(self, employee_id: Hashable) -> Optional[Hashable]:
        """Return the id of the direct manager, or None for the CEO.

        Raise ValueError for an unknown employee.
        """
        manager = self._require(employee_id).manager
        return None if manager is None else manager.id

    def getDirectReports(self, employee_id: Hashable) -> list[Hashable]:
        """Return the ids of the direct reports, earliest joiner first.

        Raise ValueError for an unknown employee.
        """
        reports = self._require(employee_id).reports.values()
        return [report.id for report in sorted(reports, key=lambda report: report.joined)]

    def __len__(self) -> int:
        return len(self._people)

    def __contains__(self, employee_id: Hashable) -> bool:
        return employee_id in self._people


class SeniorityHierarchy(EmployeeHierarchy):
    """A reporting tree where a deleted manager is replaced by their most senior person.

    group is "direct" (choose among direct reports) or "subtree" (choose among
    everybody below the deleted manager).
    """

    def __init__(self, group: str = "direct") -> None:
        super().__init__()
        if group not in ("direct", "subtree"):
            raise ValueError(f"unknown group: {group!r}")
        self._group = group

    def addEmployee(
        self, employee_id: Hashable, manager_id: Optional[Hashable], level: int = 0
    ) -> None:
        """Add a new employee with a level, where a larger number is more senior.

        Raise ValueError in the same cases as EmployeeHierarchy.addEmployee.
        """
        self._insert(employee_id, manager_id, level)

    def getLevel(self, employee_id: Hashable) -> int:
        """Return the employee's level. Raise ValueError for an unknown employee."""
        return self._require(employee_id).level

    def deleteEmployee(self, employee_id: Hashable) -> None:
        """Remove the employee. The most senior person in their group takes the place.

        Equal levels go to the person who joined first. The CEO follows the same
        rule. Raise ValueError when the employee is unknown.
        """
        person = self._require(employee_id)
        group = list(person.reports.values())
        if self._group == "subtree":
            # The list grows while it is read, so it ends with every descendant.
            for member in group:
                group.extend(member.reports.values())
        if group:
            heir = max(group, key=lambda member: (member.level, -member.joined))
            self._take_seat(person, heir)
        elif person.manager is None:
            self._ceo = None
        else:
            del person.manager.reports[employee_id]
        del self._people[employee_id]


def find_reporting_cycle(
    manager_of: Mapping[Hashable, Optional[Hashable]],
) -> list[Hashable]:
    """Return the people on one reporting cycle, or an empty list when there is none.

    manager_of maps a person to their manager, or to None. Each person in the
    result reports to the next one, and the last one reports to the first. A
    manager who is not a key counts as a person without a manager.
    """
    cleared: set[Hashable] = set()
    for start in manager_of:
        position: dict[Hashable, int] = {}
        person: Optional[Hashable] = start
        while person is not None and person not in cleared and person not in position:
            position[person] = len(position)
            person = manager_of.get(person)
        if person is not None and person in position:
            # Dictionaries keep insertion order, so the cycle is the tail.
            return list(position)[position[person]:]
        cleared.update(position)
    return []
