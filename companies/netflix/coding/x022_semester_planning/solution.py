"""x022: Fewest semesters to finish all courses.

A pair [u, v] in relations means that course u must be finished in an earlier
semester than course v. Courses are numbered 1 to n, and each takes one semester.
"""

from __future__ import annotations

import reprlib
from collections import deque
from collections.abc import Sequence
from itertools import combinations

MAX_CAPPED_COURSES = 15
"""The largest n that minimum_semesters_with_limit accepts."""


def _checked_graph(
    n: int, relations: Sequence[Sequence[int]]
) -> tuple[list[list[int]], list[int]]:
    """Validate the input and return (unlocks, unmet), both with 0-based courses."""
    if type(n) is not int or n < 1:
        raise ValueError(f"n must be an integer of at least 1: {reprlib.repr(n)}")
    unlocks: list[list[int]] = [[] for _ in range(n)]
    unmet = [0] * n
    for entry in relations:
        try:
            before, after = entry
        except (TypeError, ValueError):
            raise ValueError(f"each relation must be a pair: {reprlib.repr(entry)}") from None
        for label in (before, after):
            # Label 0 would become index -1 and silently read the last course.
            if type(label) is not int or not 1 <= label <= n:
                raise ValueError(f"unknown course label: {reprlib.repr(label)}")
        # A repeated pair adds one edge and one count, so the two stay in step.
        unlocks[before - 1].append(after - 1)
        unmet[after - 1] += 1
    return unlocks, unmet


def _check_limit(k: int) -> None:
    if type(k) is not int or k < 1:
        raise ValueError(f"k must be an integer of at least 1: {reprlib.repr(k)}")


def minimum_semesters(n: int, relations: Sequence[Sequence[int]]) -> int:
    """Return the fewest semesters that finish all n courses, or -1 if no plan can.

    Any number of courses fits in one semester. Raise ValueError for invalid input.
    """
    unlocks, unmet = _checked_graph(n, relations)
    available = [course for course in range(n) if unmet[course] == 0]
    semesters = finished = 0
    while available:
        semesters += 1
        finished += len(available)
        # Newly unlocked courses go to a new list, so they wait for next semester.
        opened: list[int] = []
        for course in available:
            for later in unlocks[course]:
                unmet[later] -= 1
                if unmet[later] == 0:
                    opened.append(later)
        available = opened
    # A course on a cycle, or behind one, never becomes available.
    return semesters if finished == n else -1


def plan_with_limit(
    n: int, relations: Sequence[Sequence[int]], k: int
) -> list[list[int]]:
    """Return a valid plan with at most k courses in each semester, or [] if none exists.

    Element i holds the labels taken in semester i + 1. No semester leaves a place
    empty while a course is available for it. The plan may use more semesters than
    necessary. Raise ValueError for invalid input.
    """
    _check_limit(k)
    unlocks, unmet = _checked_graph(n, relations)
    available = deque(course for course in range(n) if unmet[course] == 0)
    plan: list[list[int]] = []
    finished = 0
    while available:
        # Take the whole batch before unlocking anything.
        batch = [available.popleft() for _ in range(min(k, len(available)))]
        finished += len(batch)
        plan.append([course + 1 for course in batch])
        for course in batch:
            for later in unlocks[course]:
                unmet[later] -= 1
                if unmet[later] == 0:
                    available.append(later)
    return plan if finished == n else []


def minimum_semesters_with_limit(
    n: int, relations: Sequence[Sequence[int]], k: int
) -> int:
    """Return the fewest semesters with at most k courses in each, or -1 if no plan can.

    Raise ValueError for invalid input or if n is above MAX_CAPPED_COURSES.
    """
    _check_limit(k)
    # Check the cap first, so that a huge n fails before any list of size n is built.
    if type(n) is int and n > MAX_CAPPED_COURSES:
        raise ValueError(f"n must be at most {MAX_CAPPED_COURSES} here: {reprlib.repr(n)}")
    unlocks, _ = _checked_graph(n, relations)

    needs = [0] * n  # Bit u of needs[v] is set when course u comes before course v.
    for before, laters in enumerate(unlocks):
        for later in laters:
            needs[later] |= 1 << before

    everything = (1 << n) - 1
    # Each mask is a set of finished courses. The layer holds every set that the
    # search can reach after the current number of semesters.
    layer = {0}
    seen = {0}
    semesters = 0
    while layer:
        if everything in layer:
            return semesters
        next_layer: set[int] = set()
        for done in layer:
            choices = [
                1 << course
                for course in range(n)
                if not done >> course & 1 and needs[course] & ~done == 0
            ]
            if not choices:
                continue  # The remaining courses block each other.
            # A full semester is never worse than one with a place left empty.
            for picked in combinations(choices, min(k, len(choices))):
                reached = done | sum(picked)
                if reached not in seen:
                    seen.add(reached)
                    next_layer.add(reached)
        layer = next_layer
        semesters += 1
    return -1
