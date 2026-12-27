"""a021: Course Schedule with ordering and cycle follow-ups.

A pair [a, b] means that course b must be finished before course a.
"""

from __future__ import annotations

import heapq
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
        # A repeated pair adds one edge and one count, so the two stay in step.
        unlocks[needed].append(course)
        unmet[course] += 1
    return unlocks, unmet


def can_finish(num_courses: int, prerequisites: Iterable[Sequence[int]]) -> bool:
    """Return True if every course can be finished, and False otherwise."""
    return course_order(num_courses, prerequisites) is not None


def course_order(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[int] | None:
    """Return any valid order of all the courses, or None if there is none."""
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
    # A course on a cycle never reaches zero, so a short list means a cycle.
    return order if len(order) == num_courses else None


def find_cycle(num_courses: int, prerequisites: Iterable[Sequence[int]]) -> list[int]:
    """Return the courses of any one cycle, or [] if there is none.

    Each course appears once. Each course must be finished before the next one in
    the list, and the last must be finished before the first.
    """
    unlocks, _ = _build_graph(num_courses, _checked_pairs(num_courses, prerequisites))
    white, gray, black = 0, 1, 2  # not visited, on the current path, finished
    color = [white] * num_courses

    for start in range(num_courses):
        if color[start] != white:
            continue
        color[start] = gray
        path = [start]
        # pending[i] holds the edges out of path[i] that are not yet explored.
        pending = [iter(unlocks[start])]
        while path:
            for course in pending[-1]:
                if color[course] == gray:
                    # The edge returns to the current path, so it closes a cycle.
                    return path[path.index(course):]
                if color[course] == white:
                    color[course] = gray
                    path.append(course)
                    pending.append(iter(unlocks[course]))
                    break
            else:
                # Every edge is explored and none closed a cycle.
                color[path.pop()] = black
                pending.pop()
    return []


def smallest_order(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[int] | None:
    """Return the valid order that is smallest as a list, or None if there is none.

    Lists are compared from left to right, so [0, 2, 1] is smaller than [1, 0, 2].
    """
    unlocks, unmet = _build_graph(num_courses, _checked_pairs(num_courses, prerequisites))
    # The labels are added in increasing order, so this list is already a valid heap.
    ready = [course for course in range(num_courses) if unmet[course] == 0]
    order: list[int] = []
    while ready:
        done = heapq.heappop(ready)
        order.append(done)
        for course in unlocks[done]:
            unmet[course] -= 1
            if unmet[course] == 0:
                heapq.heappush(ready, course)
    return order if len(order) == num_courses else None


def courses_on_cycles(
    num_courses: int, prerequisites: Iterable[Sequence[int]]
) -> list[int]:
    """Return, in increasing order, every course that lies on at least one cycle.

    A course that only waits for a cycle is not included.
    """
    pairs = _checked_pairs(num_courses, prerequisites)
    unlocks, _ = _build_graph(num_courses, pairs)
    needs: list[list[int]] = [[] for _ in range(num_courses)]
    for course, needed in pairs:
        needs[course].append(needed)

    # Pass 1 (Kosaraju): record the order in which a DFS finishes the courses.
    seen = [False] * num_courses
    finished: list[int] = []
    for start in range(num_courses):
        if seen[start]:
            continue
        seen[start] = True
        stack = [(start, iter(unlocks[start]))]
        while stack:
            node, edges = stack[-1]
            for course in edges:
                if not seen[course]:
                    seen[course] = True
                    stack.append((course, iter(unlocks[course])))
                    break
            else:
                finished.append(node)
                stack.pop()

    # Pass 2: search the reversed edges, starting from the last course to finish.
    # Each search collects one strongly connected component.
    grouped = [False] * num_courses
    result: list[int] = []
    for start in reversed(finished):
        if grouped[start]:
            continue
        grouped[start] = True
        component = [start]
        for node in component:  # the list grows while we read it
            for needed in needs[node]:
                if not grouped[needed]:
                    grouped[needed] = True
                    component.append(needed)
        # A lone course is on a cycle only when it needs itself.
        if len(component) > 1 or start in needs[start]:
            result.extend(component)
    return sorted(result)
