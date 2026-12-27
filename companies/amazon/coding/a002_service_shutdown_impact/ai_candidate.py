"""Service shutdown impact, plus the map, class, course and recipe variants.

Reachability questions use a breadth-first search over a reversed dependency map.
Scheduling questions use Kahn's algorithm. Every function runs in linear time.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass


def _check_name(name: object) -> str:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a name must be a non-empty string, got {name!r}")
    return name


def _check_names(names: Iterable[str]) -> list[str]:
    if isinstance(names, str):
        raise ValueError(f"expected a collection of names, got the string {names!r}")
    return [_check_name(name) for name in names]


def _check_pair(pair: object) -> tuple:
    if not isinstance(pair, (tuple, list)) or len(pair) != 2:
        raise ValueError(f"expected a pair, got {pair!r}")
    return tuple(pair)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _build_dependents(dependencies: Iterable[tuple[str, str]]) -> dict[str, list[str]]:
    """Turn (consumer, dependency) pairs into a map: dependency -> its consumers."""
    dependents: dict[str, list[str]] = {}
    for pair in dependencies:
        consumer, dependency = _check_pair(pair)
        _check_name(consumer)
        _check_name(dependency)
        dependents.setdefault(dependency, []).append(consumer)
    return dependents


def _spread(dependents: Mapping[str, Iterable[str]], seeds: set[str]) -> set[str]:
    """Return the services that a failure of the seeds reaches, using breadth-first search."""
    affected: set[str] = set()
    queue = deque(seeds)
    while queue:
        service = queue.popleft()
        for consumer in dependents.get(service, ()):
            if consumer not in affected:
                affected.add(consumer)
                queue.append(consumer)
    return affected


def affected_services(dependencies: Iterable[tuple[str, str]],
                      shut_down: Iterable[str]) -> set[str]:
    """Return every service that becomes unavailable when the shut_down services stop.

    Each pair is (consumer, dependency). Runs in O(V + E) time and space.
    """
    seeds = set(_check_names(shut_down))
    return _spread(_build_dependents(dependencies), seeds)


def affected_from_dependents(dependents: Mapping[str, Iterable[str]],
                             shut_down: Iterable[str]) -> set[str]:
    """Return the same set when the input maps each service to its direct consumers."""
    checked = {_check_name(service): _check_names(consumers)
               for service, consumers in dependents.items()}
    return _spread(checked, set(_check_names(shut_down)))


@dataclass(frozen=True)
class Service:
    """A service and the names of the services it needs."""
    name: str
    depends_on: tuple[str, ...] = ()


class ServiceRegistry:
    """Answers what-if shutdown questions about a fixed list of services.

    The reversed map is built once, and answers are cached per shutdown set.
    """

    def __init__(self, services: Iterable[Service]) -> None:
        services = list(services)
        self._dependents: dict[str, list[str]] = {}
        self._cache: dict[frozenset[str], set[str]] = {}
        for service in services:
            name = _check_name(service.name)
            if name in self._dependents:
                raise ValueError(f"service {name!r} is declared twice")
            self._dependents[name] = []
        for service in services:
            for dependency in _check_names(service.depends_on):
                if dependency not in self._dependents:
                    raise ValueError(f"{service.name!r} needs undeclared {dependency!r}")
                self._dependents[dependency].append(service.name)

    def shutdown(self, services: Iterable[str]) -> set[str]:
        """Return the names of the services that become unavailable."""
        seeds = frozenset(_check_names(services))
        unknown = seeds - self._dependents.keys()
        if unknown:
            raise ValueError(f"unknown services: {sorted(unknown)}")
        if seeds not in self._cache:
            self._cache[seeds] = _spread(self._dependents, set(seeds))
        return self._cache[seeds]


def _check_courses(n: int, prerequisites: Iterable[Sequence[int]]) -> list[tuple[int, int]]:
    if not _is_int(n) or n < 0:
        raise ValueError(f"the number of courses must be an integer >= 0, got {n!r}")
    pairs = []
    for pair in prerequisites:
        course, needed = _check_pair(pair)
        for label in (course, needed):
            if not _is_int(label) or not 0 <= label < n:
                raise ValueError(f"course {label!r} is not in 0..{n - 1}")
        pairs.append((course, needed))
    return pairs


def _kahn(n: int, pairs: list[tuple[int, int]]) -> tuple[list[int], list[list[int]]]:
    """Return (courses in the order they were released, unlocks map).

    The first list has fewer than n courses exactly when the graph has a cycle.
    """
    unlocks: list[list[int]] = [[] for _ in range(n)]
    waiting_for = [0] * n
    for course, needed in pairs:
        unlocks[needed].append(course)
        waiting_for[course] += 1
    queue = deque(c for c in range(n) if waiting_for[c] == 0)
    order: list[int] = []
    while queue:
        done = queue.popleft()
        order.append(done)
        for course in unlocks[done]:
            waiting_for[course] -= 1
            if waiting_for[course] == 0:
                queue.append(course)
    return order, unlocks


def can_finish_courses(n: int, prerequisites: Iterable[Sequence[int]]) -> bool:
    """Return whether all n courses can be finished, where [a, b] means b comes before a."""
    order, _ = _kahn(n, _check_courses(n, prerequisites))
    return len(order) == n


def course_order(n: int, prerequisites: Iterable[Sequence[int]]) -> list[int] | None:
    """Return one valid sequence of all n courses, or None when there is none."""
    order, _ = _kahn(n, _check_courses(n, prerequisites))
    return order if len(order) == n else None


def find_course_cycle(n: int, prerequisites: Iterable[Sequence[int]]) -> list[int]:
    """Return the courses on one cycle in prerequisite order, or [] when there is none."""
    pairs = _check_courses(n, prerequisites)
    order, _ = _kahn(n, pairs)
    if len(order) == n:
        return []
    finished = set(order)
    # Every unfinished course still waits for at least one other unfinished course.
    waits_on = {course: needed for course, needed in pairs
                if course not in finished and needed not in finished}
    path: list[int] = []
    visited: set[int] = set()
    course = next(iter(waits_on))
    while course not in visited:
        visited.add(course)
        path.append(course)
        course = waits_on[course]
    path.reverse()
    return path


def makeable_items(needs: Mapping[str, Iterable[str]], supplies: Iterable[str]) -> set[str]:
    """Return the items that can be made, where needs maps an item to all its ingredients."""
    missing: dict[str, int] = {}
    used_in: dict[str, list[str]] = {}
    for item, ingredients in needs.items():
        distinct = set(_check_names(ingredients))
        missing[_check_name(item)] = len(distinct)
        for ingredient in distinct:
            used_in.setdefault(ingredient, []).append(item)
    on_hand = set(_check_names(supplies))
    made = {item for item, count in missing.items() if count == 0}
    on_hand |= made
    queue = deque(on_hand)
    while queue:
        ready = queue.popleft()
        for item in used_in.get(ready, ()):
            missing[item] -= 1
            if missing[item] == 0:
                made.add(item)
                if item not in on_hand:
                    on_hand.add(item)
                    queue.append(item)
    return made


def minimum_months(n: int, prerequisites: Iterable[Sequence[int]],
                   months: Sequence[int]) -> int | None:
    """Return the fewest months to finish n courses, or None when that cannot happen.

    Any number of courses may run together, and course i takes months[i].
    """
    pairs = _check_courses(n, prerequisites)
    if len(months) != n or any(not _is_int(m) or m < 0 for m in months):
        raise ValueError("months needs one integer >= 0 per course")
    order, unlocks = _kahn(n, pairs)
    if len(order) < n:
        return None
    start = [0] * n
    finish_all = 0
    for course in order:
        finish = start[course] + months[course]
        finish_all = max(finish_all, finish)
        for later in unlocks[course]:
            start[later] = max(start[later], finish)
    return finish_all


def affected_services_alternative(dependencies: Iterable[tuple[str, str]],
                                  shut_down: Iterable[str]) -> set[str]:
    """Return the same set as affected_services, using an iterative depth-first search."""
    dependents = _build_dependents(dependencies)
    seeds = set(_check_names(shut_down))
    visited: set[str] = set()
    stack = list(seeds)
    while stack:
        service = stack.pop()
        if service in visited:
            continue
        visited.add(service)
        for consumer in dependents.get(service, ()):
            if consumer not in visited:
                stack.append(consumer)
    return visited - seeds


if __name__ == "__main__":
    print(sorted(affected_services([("A", "B"), ("C", "B"), ("D", "C")], ["B"])))
