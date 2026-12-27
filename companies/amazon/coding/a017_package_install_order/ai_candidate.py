"""Package installation order with dependency resolution.

Every entry point shares one iterative depth-first search. The search writes a node
down when all of its needs are finished, which gives a valid order in O(V + E) time.
"""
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


def _validate_name(name: object) -> None:
    """Raise ValueError unless name is a non-empty string."""
    if not isinstance(name, str) or not name:
        raise ValueError(f"a name must be a non-empty string, got {name!r}")


def _iter_needs(graph: Mapping[Node, Iterable[Node]], node: Node) -> Iterator[Node]:
    """Return an iterator over the direct needs of node."""
    if node not in graph:
        raise ValueError(f"{node!r} has no entry in the map")
    needs = graph[node]
    if isinstance(needs, str) or not isinstance(needs, Iterable):
        raise ValueError(f"the needs of {node!r} must be a collection, got {needs!r}")
    return iter(needs)


def _depth_first(
    graph: Mapping[Node, Iterable[Node]],
    root: Node,
    done: set[Node],
    check_names: bool = True,
) -> list[Node]:
    """Return root and its unfinished needs in postorder, and add them to done.

    An explicit stack is used, so deep chains do not reach the recursion limit.
    """
    if root in done:
        return []
    order: list[Node] = []
    active = {root}
    stack = [(root, _iter_needs(graph, root))]
    while stack:
        node, needs = stack[-1]
        for need in needs:
            if check_names:
                _validate_name(need)
            if need in active:
                raise CycleError([entry[0] for entry in stack] + [need])
            if need not in done:
                active.add(need)
                stack.append((need, _iter_needs(graph, need)))
                break
        else:
            stack.pop()
            active.remove(node)
            done.add(node)
            order.append(node)
    return order


def build_order(dependencies: Mapping[str, Iterable[str]], target: str) -> list[str]:
    """Return target and everything it needs, once each, with every need first.

    Raise CycleError if the target can reach a circular dependency. Raise ValueError
    for an invalid name or for a reachable name that has no entry in the map.
    """
    _validate_name(target)
    return _depth_first(dependencies, target, set())


class PackageInstaller:
    """Installs packages from a map of package object to the packages it needs."""

    def __init__(self, dependencies: Mapping[Package, Collection[Package]]) -> None:
        self._dependencies = dependencies
        self._installed: set[Package] = set()

    def install_with_dependencies(self, package: Package) -> None:
        """Install everything the package needs, and then the package itself.

        The full plan is computed before the first install() call. Packages that this
        installer has already handled are skipped.
        """
        plan = _depth_first(
            self._dependencies, package, self._installed, check_names=False
        )
        for item in plan:
            item.install()


def task_order(prerequisites: Mapping[str, Iterable[str]]) -> list[str]:
    """Return every task once, with each task after all of its prerequisites.

    Raise CycleError if the map contains a circular dependency. Raise ValueError for
    an invalid name or for a prerequisite that has no entry in the map.
    """
    for task in prerequisites:
        _validate_name(task)
    done: set[str] = set()
    order: list[str] = []
    for task in prerequisites:
        order.extend(_depth_first(prerequisites, task, done))
    return order


def tasks_to_rerun(
    prerequisites: Mapping[str, Iterable[str]], changed: Iterable[str]
) -> list[str]:
    """Return the changed tasks and all tasks affected by them, in a valid order.

    Raise CycleError if the map contains any circular dependency. Raise ValueError
    for an invalid name or for a name that has no entry in the map.
    """
    if isinstance(changed, str):
        raise ValueError("changed must be a collection of names, got a string")
    changed = list(changed)
    for task in changed:
        _validate_name(task)
        if task not in prerequisites:
            raise ValueError(f"{task!r} has no entry in the map")

    # The needs are read twice, so one-time iterators are stored as lists first.
    graph = {
        task: list(needs) if isinstance(needs, Iterable) else needs
        for task, needs in prerequisites.items()
    }
    order = task_order(graph)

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
