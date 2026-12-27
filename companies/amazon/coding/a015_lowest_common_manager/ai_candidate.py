"""a015: Lowest common manager in an org chart.

Pair queries intersect two upward paths. Group queries on a manager map merge
every climb into one path, and group queries on a reports map count targets
from the bottom up. All functions are iterative and run in linear time.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping

Name = Hashable


class BinaryNode:
    """A binary tree node with a value and optional left and right children."""

    def __init__(
        self,
        value: object,
        left: BinaryNode | None = None,
        right: BinaryNode | None = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right


def _require_known(people: Mapping[Name, object], person: Name) -> None:
    """Raise ValueError when a person is not in the hierarchy."""
    if person is None or person not in people:
        raise ValueError(f"not in the hierarchy: {person!r}")


def _as_targets(employees: Iterable[Name]) -> list[Name]:
    """Read the queried employees, and reject a bare string or an empty query."""
    if isinstance(employees, str):
        raise ValueError("employees must be a collection of names, not one string")
    targets = list(employees)
    if not targets:
        raise ValueError("at least one employee is required")
    return targets


def _path_to_top(manager_of: Mapping[Name, Name | None], start: Name) -> list[Name]:
    """Return the people from start up to the top person, start included."""
    _require_known(manager_of, start)
    path: list[Name] = []
    seen: set[Name] = set()
    person: Name | None = start
    while person:
        if person in seen:
            raise ValueError("the hierarchy contains a cycle")
        _require_known(manager_of, person)
        seen.add(person)
        path.append(person)
        person = manager_of[person]
    return path


def lowest_common_manager(
    manager_of: Mapping[Name, Name | None], first: Name, second: Name
) -> Name:
    """Return the lowest person whose organization contains both employees.

    manager_of maps each employee to a direct manager and the top person to None.
    A person belongs to their own organization. Takes O(h) time and space, where
    h is the depth of the hierarchy.
    """
    above_first = set(_path_to_top(manager_of, first))
    for person in _path_to_top(manager_of, second):
        if person in above_first:
            return person
    raise ValueError("the employees have no common manager")


def _top_down(
    reports: Mapping[Name, Iterable[Name]],
) -> tuple[list[Name], dict[Name, Name | None]]:
    """Return people with managers before reports, and each person's manager.

    Raise ValueError unless the input is exactly one tree.
    """
    teams: dict[Name, list[Name]] = {}
    manager_of: dict[Name, Name | None] = {}
    for manager, team in reports.items():
        if isinstance(team, str):
            raise ValueError("a team must be a collection of names, not one string")
        teams[manager] = list(team)
        manager_of.setdefault(manager, None)
        for person in teams[manager]:
            if manager_of.get(person) is not None:
                raise ValueError(f"listed under a manager twice: {person!r}")
            manager_of[person] = manager
    if None in manager_of:
        raise ValueError("None is not a valid name")

    tops = [person for person, manager in manager_of.items() if manager is None]
    if len(tops) != 1:
        raise ValueError("the hierarchy must have exactly one top person")

    order: list[Name] = []
    stack = [tops[0]]
    while stack:
        person = stack.pop()
        order.append(person)
        stack.extend(teams.get(person, ()))
    if len(order) != len(manager_of):
        raise ValueError("the hierarchy contains a cycle")
    return order, manager_of


def lowest_common_manager_in_reports(
    reports: Mapping[Name, Iterable[Name]], first: Name, second: Name
) -> Name:
    """Return the lowest person whose organization contains both employees.

    reports maps a manager to a list of direct reports. People without reports may
    map to an empty list or be missing as keys.
    """
    return lowest_common_manager_of_group_in_reports(reports, [first, second])


def lowest_common_ancestor(
    root: BinaryNode | None, first: BinaryNode, second: BinaryNode
) -> BinaryNode:
    """Return the lowest node whose subtree contains both given nodes.

    Nodes are matched by identity, so repeated values are allowed. Raise
    ValueError when either node is not in the tree.
    """
    parent: dict[BinaryNode, BinaryNode | None] = {}
    stack: list[BinaryNode] = []
    if root is not None:
        parent[root] = None
        stack.append(root)
    while stack:
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parent[child] = node
                stack.append(child)
    return lowest_common_manager(parent, first, second)


def lowest_common_manager_of_group(
    manager_of: Mapping[Name, Name | None], employees: Iterable[Name]
) -> Name:
    """Return the lowest person whose organization contains every employee listed.

    The path from the first employee to the top holds every possible answer. Each
    other employee climbs until they meet that path or an earlier climb, so every
    person is visited a constant number of times.
    """
    targets = _as_targets(employees)
    for target in targets:
        _require_known(manager_of, target)

    path = _path_to_top(manager_of, targets[0])
    height = {person: i for i, person in enumerate(path)}
    top = len(path) - 1

    answer = 0
    climbed_by: dict[Name, int] = {}
    for climb, target in enumerate(targets[1:]):
        person: Name | None = target
        while person not in height and person not in climbed_by:
            climbed_by[person] = climb
            person = manager_of[person]
            if person is None:
                raise ValueError("the employees have no common manager")
            _require_known(manager_of, person)
        if person in height:
            answer = max(answer, height[person])
            if answer == top:
                break
        elif climbed_by[person] == climb:
            raise ValueError("the hierarchy contains a cycle")
    return path[answer]


def lowest_common_manager_of_group_in_reports(
    reports: Mapping[Name, Iterable[Name]], employees: Iterable[Name]
) -> Name:
    """Return the lowest person whose organization contains every employee listed.

    One bottom-up pass counts the listed employees in each organization. The first
    person whose organization holds all of them is the lowest one.
    """
    targets = _as_targets(employees)
    order, manager_of = _top_down(reports)
    for target in targets:
        _require_known(manager_of, target)

    listed = set(targets)
    covered = {person: int(person in listed) for person in order}
    for person in reversed(order):
        if covered[person] == len(targets):
            return person
        manager = manager_of[person]
        if manager is not None:
            covered[manager] += covered[person]
    raise ValueError("the employees have no common manager")
