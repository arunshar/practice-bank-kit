"""a015: Lowest common manager in an org chart."""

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


def _manager(manager_of: Mapping[Name, Name | None], person: Name) -> Name | None:
    """Look up one manager, and reject a person who is not in the map."""
    if person is None or person not in manager_of:
        raise ValueError(f"not in the hierarchy: {person!r}")
    return manager_of[person]


def _distinct(employees: Iterable[Name]) -> set[Name]:
    """Return the different names in a query, and reject an empty query."""
    if isinstance(employees, str):
        raise ValueError("employees must be a collection of names, not one string")
    targets = set(employees)
    if not targets:
        raise ValueError("at least one employee is required")
    return targets


def lowest_common_manager(
    manager_of: Mapping[Name, Name | None], first: Name, second: Name
) -> Name:
    """Return the lowest person whose organization contains both employees.

    manager_of maps each employee to a direct manager and the top person to None.
    A person belongs to their own organization. Raise ValueError for an unknown
    name, or when a cycle or a missing link prevents an answer.
    """
    _manager(manager_of, second)  # Reject an unknown second name up front.

    # Record everyone on the path from first to the top, including first.
    above_first: set[Name] = set()
    person: Name | None = first
    while person is not None:
        if person in above_first:
            raise ValueError("the hierarchy contains a cycle")
        manager = _manager(manager_of, person)
        above_first.add(person)
        person = manager

    # Climb from second. The first recorded person is the lowest shared one.
    climbed: set[Name] = set()
    person = second
    while person is not None:
        if person in above_first:
            return person
        if person in climbed:
            raise ValueError("the hierarchy contains a cycle")
        climbed.add(person)
        person = _manager(manager_of, person)
    raise ValueError("the employees have no common manager")


def _top_down(
    reports: Mapping[Name, Iterable[Name]],
) -> tuple[list[Name], dict[Name, Name | None]]:
    """Return people with managers before reports, and each person's manager.

    Raise ValueError unless the input is exactly one tree.
    """
    manager_of: dict[Name, Name | None] = {}
    teams: dict[Name, list[Name]] = {}  # A team may be an iterator, so read it once.
    for manager, team in reports.items():
        if isinstance(team, str):
            raise ValueError("a team must be a collection of names, not one string")
        manager_of.setdefault(manager, None)
        teams[manager] = list(team)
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
    stack = tops
    while stack:
        person = stack.pop()
        order.append(person)
        stack.extend(teams.get(person, ()))
    if len(order) != len(manager_of):  # A separate cycle is never reached.
        raise ValueError("the hierarchy contains a cycle")
    return order, manager_of


def lowest_common_manager_in_reports(
    reports: Mapping[Name, Iterable[Name]], first: Name, second: Name
) -> Name:
    """Return the lowest person whose organization contains both employees.

    reports maps a manager to a list of direct reports. People without reports may
    be missing as keys. A person belongs to their own organization. Raise
    ValueError for an unknown name or a hierarchy that is not exactly one tree.
    """
    return lowest_common_manager_of_group_in_reports(reports, [first, second])


def lowest_common_ancestor(
    root: BinaryNode | None, first: BinaryNode, second: BinaryNode
) -> BinaryNode:
    """Return the lowest node whose subtree contains both given nodes.

    A node belongs to its own subtree. Nodes are matched by identity, not by
    value. Raise ValueError when either node is not in the tree.
    """
    # Record each node's parent. Nodes hash by identity, so equal values are safe.
    parent: dict[BinaryNode, BinaryNode | None] = {}
    if root is not None:
        parent[root] = None
    stack = [root] if root is not None else []
    while stack and not (first in parent and second in parent):
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parent[child] = node
                stack.append(child)
    # With parents known, this is the manager-map problem.
    return lowest_common_manager(parent, first, second)


def lowest_common_manager_of_group(
    manager_of: Mapping[Name, Name | None], employees: Iterable[Name]
) -> Name:
    """Return the lowest person whose organization contains every employee listed.

    manager_of maps each employee to a direct manager and the top person to None.
    Repeated names count once. Raise ValueError for an empty list, an unknown
    name, or when a cycle or a missing link prevents an answer.
    """
    targets = _distinct(employees)
    for target in targets:
        _manager(manager_of, target)

    # The answer lies on the path from any one target to the top.
    start = next(iter(targets))
    path: list[Name] = []
    height: dict[Name, int] = {}  # Position on the path, with start at 0.
    person: Name | None = start
    while person is not None:
        if person in height:
            raise ValueError("the hierarchy contains a cycle")
        height[person] = len(path)
        path.append(person)
        person = _manager(manager_of, person)

    # Each other target climbs until it meets the path or an earlier climb.
    # Every person off the path is therefore stepped through at most once.
    answer = 0
    climbed_by: dict[Name, Name] = {}
    for target in targets:
        person = target
        while person not in height:
            if person in climbed_by:
                if climbed_by[person] == target:
                    raise ValueError("the hierarchy contains a cycle")
                break  # An earlier climb already counted this meeting point.
            climbed_by[person] = target
            person = _manager(manager_of, person)
            if person is None:
                raise ValueError("the employees have no common manager")
        else:
            answer = max(answer, height[person])
    return path[answer]


def lowest_common_manager_of_group_in_reports(
    reports: Mapping[Name, Iterable[Name]], employees: Iterable[Name]
) -> Name:
    """Return the lowest person whose organization contains every employee listed.

    reports maps a manager to a list of direct reports. People without reports may
    be missing as keys. Repeated names count once. Raise ValueError for an empty
    list, an unknown name, or a hierarchy that is not exactly one tree.
    """
    targets = _distinct(employees)
    order, manager_of = _top_down(reports)
    for target in targets:
        _manager(manager_of, target)

    # covered[p] is the number of targets in p's organization, p included.
    covered = {person: int(person in targets) for person in order}
    for person in reversed(order):  # Everyone below a person comes first.
        if covered[person] == len(targets):
            return person  # The first full count is the lowest one.
        # The top person covers every target, so a non-full person has a manager.
        covered[manager_of[person]] += covered[person]
    raise AssertionError("unreachable: the top person covers every target")
