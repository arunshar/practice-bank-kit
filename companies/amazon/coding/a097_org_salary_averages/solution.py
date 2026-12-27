"""Salary averages over an org chart (a097)."""

from __future__ import annotations

from typing import Iterable, Optional

# (employee, manager or None, salary)
Record = tuple[str, Optional[str], int]


def _check_salary(salary: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(salary, bool) or not isinstance(salary, int) or salary < 0:
        raise ValueError(f"salary must be a nonnegative integer: {salary!r}")


def _load(
    records: Iterable[Record],
) -> tuple[dict[str, int], dict[str, Optional[str]], list[str]]:
    """Validate the records and return (salary_of, manager_of, order).

    `order` is a depth-first preorder. Every manager comes before their
    reports, and the people below one manager fill one contiguous block.
    """
    salary_of: dict[str, int] = {}
    manager_of: dict[str, Optional[str]] = {}
    for record in records:
        if not isinstance(record, (tuple, list)) or len(record) != 3:
            raise ValueError(f"a record must be (employee, manager, salary): {record!r}")
        employee, manager, salary = record
        if not isinstance(employee, str) or not employee:
            raise ValueError(f"employee must be a nonempty string: {employee!r}")
        if manager is not None and (not isinstance(manager, str) or not manager):
            raise ValueError(f"manager must be None or a nonempty string: {manager!r}")
        if employee in salary_of:
            raise ValueError(f"repeated employee: {employee!r}")
        _check_salary(salary)
        salary_of[employee] = salary
        manager_of[employee] = manager

    # Link people only after reading every row, because a report can be
    # listed before their manager.
    reports: dict[str, list[str]] = {employee: [] for employee in salary_of}
    stack: list[str] = []
    for employee, manager in manager_of.items():
        if manager is None:
            stack.append(employee)
        elif manager not in salary_of:
            raise ValueError(f"manager has no record: {manager!r}")
        else:
            reports[manager].append(employee)

    order: list[str] = []
    while stack:  # An explicit stack is safe on a chain of any length.
        person = stack.pop()
        order.append(person)
        stack.extend(reports[person])
    # Nobody on a cycle, or below one, can be reached from the top.
    if len(order) != len(salary_of):
        raise ValueError("the reporting lines contain a cycle")
    return salary_of, manager_of, order


def _best(groups: dict[str, tuple[int, int]]) -> Optional[str]:
    """Return the key with the largest total/count, smallest key on a tie."""
    best: Optional[str] = None
    best_total, best_count = 0, 1
    for name, (total, count) in groups.items():
        # Compare total/count with best_total/best_count without dividing.
        left, right = total * best_count, best_total * count
        if best is None or left > right or (left == right and name < best):
            best, best_total, best_count = name, total, count
    return best


def _org_totals(
    salary_of: dict[str, int],
    manager_of: dict[str, Optional[str]],
    order: list[str],
) -> dict[str, tuple[int, int]]:
    """Return {person: (salary total, head count)} for everyone below them."""
    total = dict.fromkeys(order, 0)
    count = dict.fromkeys(order, 0)
    # In reverse order each person is complete before their manager reads them.
    for person in reversed(order):
        manager = manager_of[person]
        if manager is not None:
            total[manager] += total[person] + salary_of[person]
            count[manager] += count[person] + 1
    return {person: (total[person], count[person]) for person in order}


def top_average_manager(records: Iterable[Record]) -> Optional[str]:
    """Return the ID of the manager with the best-paid direct reports, on average.

    On an exact tie, return the ID that sorts first. Return None when nobody
    has a direct report. Raise ValueError on malformed records.
    """
    salary_of, manager_of, _ = _load(records)
    groups: dict[str, tuple[int, int]] = {}
    for employee, manager in manager_of.items():
        if manager is not None:
            total, count = groups.get(manager, (0, 0))
            groups[manager] = (total + salary_of[employee], count + 1)
    return _best(groups)


def average_org_salary(
    records: Iterable[Record], manager: str, include_manager: bool = False
) -> Optional[float]:
    """Return the average salary of everyone below `manager` at any depth.

    Count the manager's own salary only when `include_manager` is true.
    Return None when the group is empty. Raise ValueError on malformed
    records or when `manager` has no record.
    """
    salary_of, manager_of, order = _load(records)
    if manager not in salary_of:
        raise ValueError(f"unknown person: {manager!r}")
    # A manager comes before their reports in `order`, so one pass is enough.
    below = {manager}
    total = salary_of[manager] if include_manager else 0
    count = 1 if include_manager else 0
    for person in order:
        if manager_of[person] in below:
            below.add(person)
            total += salary_of[person]
            count += 1
    return total / count if count else None


def average_direct_salary(records: Iterable[Record], manager: str) -> Optional[float]:
    """Return the average salary of the direct reports of `manager`.

    Return None when there are none. Raise ValueError on malformed records or
    when `manager` has no record.
    """
    salary_of, manager_of, _ = _load(records)
    if manager not in salary_of:
        raise ValueError(f"unknown person: {manager!r}")
    paid = [salary_of[person] for person, boss in manager_of.items() if boss == manager]
    return sum(paid) / len(paid) if paid else None


def all_org_averages(records: Iterable[Record]) -> dict[str, float]:
    """Return {manager: average salary of everyone below them at any depth}.

    Include only people with at least one report, and leave out each manager's
    own salary. Raise ValueError on malformed records.
    """
    groups = _org_totals(*_load(records))
    return {name: total / count for name, (total, count) in groups.items() if count}


def top_org_average_manager(records: Iterable[Record]) -> Optional[str]:
    """Return the manager with the highest average salary over everyone below.

    Leave out each manager's own salary. On an exact tie, return the ID that
    sorts first. Return None when nobody has a report. Raise ValueError on
    malformed records.
    """
    groups = _org_totals(*_load(records))
    return _best({name: group for name, group in groups.items() if group[1]})


class SalaryTracker:
    """Answer average-salary queries while individual salaries change.

    The reporting lines are fixed when the object is built. Raise ValueError
    on malformed records.
    """

    def __init__(self, records: Iterable[Record]) -> None:
        self._salary_of, manager_of, order = _load(records)
        self._position = {person: i for i, person in enumerate(order)}
        groups = _org_totals(self._salary_of, manager_of, order)
        self._count_below = {name: count for name, (_, count) in groups.items()}
        # A Fenwick tree over salaries in preorder, built in linear time.
        size = len(order)
        self._tree = [0] + [self._salary_of[person] for person in order]
        for i in range(1, size + 1):
            parent = i + (i & -i)
            if parent <= size:
                self._tree[parent] += self._tree[i]

    def _prefix(self, length: int) -> int:
        """Return the sum of the first `length` salaries in preorder."""
        total = 0
        while length:
            total += self._tree[length]
            length &= length - 1
        return total

    def set_salary(self, employee: str, salary: int) -> None:
        """Replace one person's salary.

        Raise ValueError when the person has no record or the salary is not a
        nonnegative integer.
        """
        if employee not in self._salary_of:
            raise ValueError(f"unknown person: {employee!r}")
        _check_salary(salary)
        change = salary - self._salary_of[employee]
        self._salary_of[employee] = salary
        i = self._position[employee] + 1
        while i < len(self._tree):
            self._tree[i] += change
            i += i & -i

    def average(self, manager: str) -> Optional[float]:
        """Return the current average salary of everyone below `manager`.

        Leave out the manager's own salary. Return None when the person has no
        reports. Raise ValueError when the person has no record.
        """
        if manager not in self._salary_of:
            raise ValueError(f"unknown person: {manager!r}")
        count = self._count_below[manager]
        if count == 0:
            return None
        start = self._position[manager] + 1  # Skip the manager.
        return (self._prefix(start + count) - self._prefix(start)) / count
