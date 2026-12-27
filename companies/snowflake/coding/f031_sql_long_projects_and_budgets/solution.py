"""f031: SQL: long projects and budget share per employee."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import date, datetime
from fractions import Fraction
from typing import Iterable, Optional

EmployeeRow = tuple[int, str]  # employee_id, name
ProjectRow = tuple[int, date, Optional[date], int]  # project_id, start, end, budget
AssignmentRow = tuple[int, int, str]  # project_id, employee_id, role

# EXISTS keeps one row per employee, however many long projects match.
# A null end_date makes the comparison null, so that project is dropped.
_LONG_PROJECT_NAMES = """
SELECT e.name
FROM employees AS e
WHERE EXISTS (
    SELECT 1
    FROM project_assignments AS a
    JOIN projects AS p ON p.project_id = a.project_id
    WHERE a.employee_id = e.employee_id
      AND p.end_date <= :as_of
      AND julianday(p.end_date) - julianday(p.start_date) > :min_days
)
ORDER BY e.name, e.employee_id
"""

# COUNT over a column skips the nulls of the LEFT JOIN, so an empty project
# counts 0. NULLIF then turns the share into null. 1.0 avoids integer division.
_BUDGET_PER_EMPLOYEE = """
SELECT p.project_id,
       1.0 * p.budget / NULLIF(COUNT(DISTINCT a.employee_id), 0) AS share
FROM projects AS p
LEFT JOIN project_assignments AS a ON a.project_id = p.project_id
GROUP BY p.project_id, p.budget
ORDER BY p.project_id
"""

# members has one row per (project, employee), whatever the number of roles.
_SHARES_CTE = """
WITH members AS (
    SELECT DISTINCT project_id, employee_id
    FROM project_assignments
),
headcount AS (
    SELECT project_id, COUNT(*) AS people
    FROM members
    GROUP BY project_id
),
shares AS (
    SELECT m.project_id,
           m.employee_id,
           1.0 * p.budget / h.people AS share
    FROM members AS m
    JOIN headcount AS h ON h.project_id = m.project_id
    JOIN projects AS p ON p.project_id = m.project_id
)
"""

_AVERAGE_SHARE_BY_EMPLOYEE = _SHARES_CTE + """
SELECT e.employee_id, e.name, AVG(s.share) AS average_share
FROM employees AS e
LEFT JOIN shares AS s ON s.employee_id = e.employee_id
GROUP BY e.employee_id, e.name
ORDER BY e.employee_id
"""

_SHARE_ROWS = _SHARES_CTE + """
SELECT project_id, employee_id, share
FROM shares
ORDER BY project_id, employee_id
"""

_OVERALL_AVERAGE = _SHARES_CTE + "SELECT AVG(share) FROM shares"

# Integer division is wanted here. The remainder says how many people get one
# more cent, and the row number picks them.
_CENT_ROWS = """
WITH members AS (
    SELECT DISTINCT project_id, employee_id
    FROM project_assignments
),
ranked AS (
    SELECT m.project_id,
           m.employee_id,
           p.budget * 100 AS total_cents,
           COUNT(*) OVER (PARTITION BY m.project_id) AS people,
           ROW_NUMBER() OVER (
               PARTITION BY m.project_id ORDER BY m.employee_id
           ) AS position
    FROM members AS m
    JOIN projects AS p ON p.project_id = m.project_id
)
SELECT project_id,
       employee_id,
       total_cents / people
           + CASE WHEN position <= total_cents % people THEN 1 ELSE 0 END AS cents
FROM ranked
ORDER BY project_id, employee_id
"""


def _check_report_arguments(as_of: object, min_days: object) -> None:
    # datetime is a subclass of date, and its text would carry a time part.
    if not isinstance(as_of, date) or isinstance(as_of, datetime):
        raise ValueError(f"as_of must be a date: {as_of!r}")
    if isinstance(min_days, bool) or not isinstance(min_days, int) or min_days < 0:
        raise ValueError(f"min_days must be an integer of at least 0: {min_days!r}")


def names_on_long_projects(
    connection: sqlite3.Connection, as_of: date, min_days: int = 90
) -> list[str]:
    """Return the names of employees on a finished project longer than min_days.

    There is one entry per employee, ordered by name and then employee_id.
    Raise ValueError for a bad as_of or min_days.
    """
    _check_report_arguments(as_of, min_days)
    # SQLite integers have 64 bits. No two dates are this many days apart, so the
    # cap changes no answer.
    parameters = {
        "as_of": as_of.isoformat(),
        "min_days": min(min_days, date.max.toordinal()),
    }
    return [name for (name,) in connection.execute(_LONG_PROJECT_NAMES, parameters)]


def budget_per_employee(
    connection: sqlite3.Connection,
) -> list[tuple[int, Optional[float]]]:
    """Return (project_id, share) for every project, ordered by project_id.

    The share is None for a project without employees.
    """
    return connection.execute(_BUDGET_PER_EMPLOYEE).fetchall()


def average_share_by_employee(
    connection: sqlite3.Connection,
) -> list[tuple[int, str, Optional[float]]]:
    """Return (employee_id, name, average_share) for every employee, by employee_id.

    The average is None for an employee without projects.
    """
    return connection.execute(_AVERAGE_SHARE_BY_EMPLOYEE).fetchall()


def employee_project_shares(
    connection: sqlite3.Connection,
) -> list[tuple[int, int, float]]:
    """Return (project_id, employee_id, share) rows, ordered by both ids."""
    return connection.execute(_SHARE_ROWS).fetchall()


def overall_average_share(connection: sqlite3.Connection) -> Optional[float]:
    """Return the average over all (project, employee) shares, or None without any."""
    return connection.execute(_OVERALL_AVERAGE).fetchone()[0]


def employee_project_cents(
    connection: sqlite3.Connection,
) -> list[tuple[int, int, int]]:
    """Return (project_id, employee_id, cents) rows, ordered by both ids.

    The cents of a project add up to its budget. The lowest employee ids get
    the extra cents.
    """
    return connection.execute(_CENT_ROWS).fetchall()


def _load_rows(
    employees: Iterable[EmployeeRow],
    projects: Iterable[ProjectRow],
    assignments: Iterable[AssignmentRow],
) -> tuple[dict[int, str], dict[int, ProjectRow], dict[int, set[int]]]:
    """Check the rows, and index names, projects and members by id."""
    names: dict[int, str] = {}
    for employee_id, name in employees:
        if employee_id in names:
            raise ValueError(f"repeated employee_id: {employee_id!r}")
        names[employee_id] = name

    projects_by_id: dict[int, ProjectRow] = {}
    for project_id, start, end, budget in projects:
        if project_id in projects_by_id:
            raise ValueError(f"repeated project_id: {project_id!r}")
        if end is not None and end < start:
            raise ValueError(f"project ends before it starts: {project_id!r}")
        if budget < 0:
            raise ValueError(f"negative budget: {project_id!r}")
        projects_by_id[project_id] = (project_id, start, end, budget)

    members: dict[int, set[int]] = defaultdict(set)
    for project_id, employee_id, _role in assignments:
        if project_id not in projects_by_id or employee_id not in names:
            raise ValueError(f"unknown id in assignment: {(project_id, employee_id)!r}")
        members[project_id].add(employee_id)  # A set ignores a second role.
    return names, projects_by_id, members


def names_on_long_projects_rows(
    employees: Iterable[EmployeeRow],
    projects: Iterable[ProjectRow],
    assignments: Iterable[AssignmentRow],
    as_of: date,
    min_days: int = 90,
) -> list[str]:
    """Return the names_on_long_projects result for rows given as tuples.

    Raise ValueError for bad arguments or bad rows.
    """
    _check_report_arguments(as_of, min_days)
    names, projects_by_id, members = _load_rows(employees, projects, assignments)
    matched: set[int] = set()
    for project_id, start, end, _budget in projects_by_id.values():
        if end is not None and end <= as_of and (end - start).days > min_days:
            matched |= members.get(project_id, set())
    return [name for name, _ in sorted((names[i], i) for i in matched)]


def average_share_by_employee_rows(
    employees: Iterable[EmployeeRow],
    projects: Iterable[ProjectRow],
    assignments: Iterable[AssignmentRow],
) -> list[tuple[int, str, Optional[float]]]:
    """Return the average_share_by_employee result for rows given as tuples.

    Raise ValueError for bad rows.
    """
    names, projects_by_id, members = _load_rows(employees, projects, assignments)
    total: dict[int, Fraction] = defaultdict(Fraction)
    count: dict[int, int] = defaultdict(int)
    for project_id, people in members.items():
        share = Fraction(projects_by_id[project_id][3], len(people))
        for employee_id in people:
            total[employee_id] += share
            count[employee_id] += 1
    return [
        (i, names[i], float(total[i] / count[i]) if i in count else None)
        for i in sorted(names)
    ]
