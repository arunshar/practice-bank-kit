"""a017: Install packages with dependencies, or return the build order."""
from __future__ import annotations

from collections import deque
from collections.abc import Collection, Hashable, Iterable, Iterator, Mapping
from typing import Protocol, TypeVar

Node = TypeVar("Node", bound=Hashable)


class CycleError(ValueError):
    """Raised for a circular dependency.

    `cycle` lists the items around the cycle. Each item needs the next one, and the
    first item is repeated at the end.
    """

    def __init__(self, cycle: list) -> None:
        super().__init__("circular dependency: " + " -> ".join(map(str, cycle)))
        self.cycle = cycle


class Package(Protocol):
    """Any hashable object whose install() installs that package and nothing else."""

    def install(self) -> None: ...


# ---------------------------------------------------------------- shared helpers

def _check_name(name: object) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a name must be a non-empty string, got {name!r}")


def _check_names(names: Iterable[str]) -> None:
    # A bare string is iterable, so "ab" would silently become the names "a" and "b".
    if isinstance(names, str):
        raise ValueError(f"expected a collection of names, got the string {names!r}")
    for name in names:
        _check_name(name)


def _needs_of(graph: Mapping[Node, Iterable[Node]], node: Node) -> Iterator[Node]:
    if node not in graph:
        raise ValueError(f"{node!r} has no entry in the map")
    needs = graph[node]
    if isinstance(needs, str) or not isinstance(needs, Iterable):
        raise ValueError(f"the needs of {node!r} must be a collection, got {needs!r}")
    return iter(needs)


def _visit(
    graph: Mapping[Node, Iterable[Node]],
    root: Node,
    visited: set[Node],
    order: list[Node],
    by_name: bool = True,
) -> None:
    """Append root and its unvisited needs to order, with every need first.

    This is a depth-first search with an explicit stack, so depth is not limited by
    Python's recursion limit. `visiting` holds the nodes on the active path, and
    `visited` holds the finished nodes. With by_name, every need must be a valid name.
    """
    if root in visited:
        return
    visiting = {root}
    stack = [(root, _needs_of(graph, root))]
    while stack:
        node, remaining = stack[-1]
        for need in remaining:  # Resumes where this node stopped last time.
            if by_name:
                _check_name(need)  # Runs before any lookup, so a list cannot crash it.
            if need in visiting:
                path = [entry[0] for entry in stack]
                raise CycleError(path[path.index(need):] + [need])
            if need not in visited:
                visiting.add(need)
                stack.append((need, _needs_of(graph, need)))
                break
        else:
            # Every need is finished, so this node can go next.
            stack.pop()
            visiting.remove(node)
            visited.add(node)
            order.append(node)


# ---------------------------------------------------------------- base problem

def build_order(dependencies: Mapping[str, Iterable[str]], target: str) -> list[str]:
    """Return target and everything it needs, once each, with every need first.

    dependencies maps each package name to the names it needs directly.
    Raise CycleError if the target can reach a circular dependency. Raise ValueError
    for an invalid name or for a reachable name that has no entry in the map.
    """
    _check_names([target])
    order: list[str] = []
    _visit(dependencies, target, set(), order)
    return order


# ---------------------------------------------------------------- variant 1

class PackageInstaller:
    """Installs packages from a map of package object to the packages it needs."""

    def __init__(self, dependencies: Mapping[Package, Collection[Package]]) -> None:
        """Keep the map, which must not change while this installer is in use."""
        self._dependencies = dependencies
        self._installed: set[Package] = set()

    def install_with_dependencies(self, package: Package) -> None:
        """Call install() on everything the package needs, and then on the package.

        Never install a package again if this installer already installed it. Raise
        CycleError for a circular dependency and ValueError for a package with no
        entry in the map. Install nothing in either case. An error raised by
        install() reaches the caller, and a later call can continue from there.
        """
        # Plan first. A copy keeps planned packages apart from installed ones.
        plan: list[Package] = []
        _visit(self._dependencies, package, set(self._installed), plan, by_name=False)
        for item in plan:
            item.install()
            self._installed.add(item)


# ---------------------------------------------------------------- variant 2

def task_order(prerequisites: Mapping[str, Iterable[str]]) -> list[str]:
    """Return every task once, with each task after all of its prerequisites.

    prerequisites maps each task name to the names that must run before it.
    Raise CycleError if the map contains a circular dependency. Raise ValueError for
    an invalid name or for a prerequisite that has no entry in the map.
    """
    _check_names(prerequisites)
    visited: set[str] = set()
    order: list[str] = []
    for task in prerequisites:
        _visit(prerequisites, task, visited, order)
    return order


# ---------------------------------------------------------------- follow-up 1

def tasks_to_rerun(
    prerequisites: Mapping[str, Iterable[str]], changed: Iterable[str]
) -> list[str]:
    """Return the changed tasks and all tasks affected by them, in a valid order.

    A task is affected if it needs a changed task directly or through other tasks.
    Raise CycleError if the map contains any circular dependency. Raise ValueError
    for an invalid name or for a name that has no entry in the map.
    """
    if isinstance(changed, str):
        raise ValueError("changed must be a collection of names, got a string")
    changed = list(changed)
    _check_names(changed)
    for task in changed:
        if task not in prerequisites:
            raise ValueError(f"{task!r} has no entry in the map")

    # The needs are read twice below, so copy them in case one is a one-time iterator.
    graph = {task: list(_needs_of(prerequisites, task)) for task in prerequisites}
    order = task_order(graph)  # This also rejects cycles and unknown names.

    # Turn the edges around, because a change moves from a prerequisite to its users.
    dependents: dict[str, list[str]] = {task: [] for task in graph}
    for task, needs in graph.items():
        for need in needs:
            dependents[need].append(task)

    affected = set(changed)
    queue = deque(affected)
    while queue:
        for user in dependents[queue.popleft()]:
            if user not in affected:
                affected.add(user)
                queue.append(user)
    return [task for task in order if task in affected]
