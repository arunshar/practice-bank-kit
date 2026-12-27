"""Course Schedule: feasibility, orderings and cycle queries.

A pair [a, b] means that course b must be finished before course a. Every
function validates its input first and avoids recursion, so long prerequisite
chains are safe.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence


def _checked_pairs(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[tuple[int, int]]:
    """Return the pairs as (course, needed) tuples, or raise ValueError."""
    if type(num_courses) is not int or num_courses < 0:
        raise ValueError(f"num_courses must be an integer of at least 0: {num_courses!r}")
    pairs: list[tuple[int, int]] = []
    for entry in prerequisites:
        try:
            course, needed = entry
        except (TypeError, ValueError):
            raise ValueError(f"each prerequisite must be a pair: {entry!r}") from None
        for label in (course, needed):
            # A negative label would silently index from the end of a list.
            if type(label) is not int or not 0 <= label < num_courses:
                raise ValueError(f"unknown course label: {label!r}")
        pairs.append((course, needed))
    return pairs


def _build_graph(
    num_courses: int, pairs: list[tuple[int, int]]
) -> tuple[list[list[int]], list[int]]:
    """Return unlocks[needed] = [courses] and the count of unmet needs per course."""
    unlocks: list[list[int]] = [[] for _ in range(num_courses)]
    unmet = [0] * num_courses
    for course, needed in pairs:
        unlocks[needed].append(course)
        unmet[course] += 1
    return unlocks, unmet


def can_finish(num_courses: int, prerequisites: Iterable[Sequence[int]]) -> bool:
    """Return True if every course can be finished, and False otherwise."""
    return course_order(num_courses, prerequisites) is not None


def course_order(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[int] | None:
    """Return a valid order of all the courses, or None if there is none.

    Uses Kahn's algorithm in O(V + E) time and space.
    """
    unlocks, unmet = _build_graph(num_courses, _checked_pairs(num_courses, prerequisites))
    ready = deque(course for course in range(num_courses) if unmet[course] == 0)
    order: list[int] = []
    while ready:
        done = ready.popleft()
        order.append(done)
        for course in unlocks[done]:
            unmet[course] -= 1
            if unmet[course] == 0:
                ready.append(course)
    return order if len(order) == num_courses else None


def find_cycle(num_courses: int, prerequisites: Iterable[Sequence[int]]) -> list[int]:
    """Return the courses of one cycle in prerequisite order, or [] if there is none.

    Uses an iterative three-color depth-first search in O(V + E) time and space.
    """
    unlocks, _ = _build_graph(num_courses, _checked_pairs(num_courses, prerequisites))
    white, gray, black = 0, 1, 2
    color = [white] * num_courses

    for start in range(num_courses):
        if color[start] != white:
            continue
        color[start] = gray
        path = [start]
        while path:
            for course in unlocks[path[-1]]:
                if color[course] == gray:
                    return path[path.index(course):]
                if color[course] == white:
                    color[course] = gray
                    path.append(course)
                    break
            else:
                color[path.pop()] = black
    return []


def smallest_order(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[int] | None:
    """Return the lexicographically smallest valid order, or None if there is none."""
    unlocks, unmet = _build_graph(num_courses, _checked_pairs(num_courses, prerequisites))
    ready = [course for course in range(num_courses) if unmet[course] == 0]
    order: list[int] = []
    while ready:
        order.extend(ready)
        released: list[int] = []
        for done in ready:
            for course in unlocks[done]:
                unmet[course] -= 1
                if unmet[course] == 0:
                    released.append(course)
        ready = sorted(released)
    return order if len(order) == num_courses else None


def courses_on_cycles(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[int]:
    """Return, in increasing order, every course that lies on at least one cycle.

    Uses Kosaraju's algorithm to find the strongly connected components.
    """
    pairs = _checked_pairs(num_courses, prerequisites)
    unlocks, _ = _build_graph(num_courses, pairs)
    needs: list[list[int]] = [[] for _ in range(num_courses)]
    for course, needed in pairs:
        needs[course].append(needed)

    # Pass 1: record the courses in the order in which the search finishes them.
    seen = [False] * num_courses
    finished: list[int] = []
    for start in range(num_courses):
        stack = [(start, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                finished.append(node)
                continue
            if seen[node]:
                continue
            seen[node] = True
            stack.append((node, True))
            stack.extend((course, False) for course in unlocks[node] if not seen[course])

    # Pass 2: walk the reversed edges and collect one component per search.
    grouped = [False] * num_courses
    result: list[int] = []
    for start in reversed(finished):
        if grouped[start]:
            continue
        grouped[start] = True
        component = [start]
        for node in component:
            for needed in needs[node]:
                if not grouped[needed]:
                    grouped[needed] = True
                    component.append(needed)
        if len(component) > 1:
            result.extend(component)
    return sorted(result)
