"""a077: Minimum months to finish all courses.

A pair [u, v] in relations means that course u must finish before course v starts.
Courses are numbered 1 to n, and course i takes time[i - 1] months.
"""

from __future__ import annotations

import json
import reprlib
from collections import deque
from collections.abc import Sequence


def _checked_graph(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> tuple[list[list[int]], list[int]]:
    """Validate the input and return (unlocks, unmet), both with 0-based courses."""
    if type(n) is not int or n < 1:
        raise ValueError(f"n must be an integer of at least 1: {reprlib.repr(n)}")
    if len(time) != n:
        raise ValueError(f"time must hold {n} values, but it holds {len(time)}")
    for months in time:
        if type(months) is not int or months < 1:
            raise ValueError(f"a duration must be an integer of at least 1: {reprlib.repr(months)}")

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


def _plan(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> tuple[list[list[int]], list[int], list[int]]:
    """Return (unlocks, topological order, earliest start), all 0-based."""
    unlocks, unmet = _checked_graph(n, relations, time)
    start = [0] * n
    ready = deque(course for course in range(n) if unmet[course] == 0)
    order: list[int] = []
    while ready:
        course = ready.popleft()
        order.append(course)
        # Every prerequisite was handled earlier, so start[course] is final here.
        finish = start[course] + time[course]
        for later in unlocks[course]:
            start[later] = max(start[later], finish)
            unmet[later] -= 1
            if unmet[later] == 0:
                ready.append(later)
    if len(order) < n:
        raise ValueError("the relations contain a cycle, so some courses can never start")
    return unlocks, order, start


def minimum_time(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> int:
    """Return the smallest number of months in which every course can be finished.

    Raise ValueError for invalid input or for relations that contain a cycle.
    """
    _, _, start = _plan(n, relations, time)
    return max(begin + months for begin, months in zip(start, time))


def minimum_time_from_line(line: str) -> int:
    """Return the answer for one JSON line with the keys n, relations and time.

    Raise ValueError if the line is not a JSON object with those keys.
    """
    try:
        data = json.loads(line)  # JSONDecodeError is a kind of ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("the line must hold a JSON object")
    for key, kind in (("n", int), ("relations", list), ("time", list)):
        if not isinstance(data.get(key), kind):
            raise ValueError(f"the key {key!r} is missing or has the wrong type")
    return minimum_time(data["n"], data["relations"], data["time"])


def earliest_times(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> list[tuple[int, int]]:
    """Return (start, finish) for courses 1 to n when each starts as early as it can.

    Month counts begin at 0, so a course with no prerequisites starts at 0.
    """
    _, _, start = _plan(n, relations, time)
    return [(begin, begin + months) for begin, months in zip(start, time)]


def spare_months(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> list[int]:
    """Return, for courses 1 to n, the longest delay that keeps the total the same.

    Each value assumes that only this one course is delayed past its earliest start.
    """
    unlocks, order, start = _plan(n, relations, time)
    total = max(begin + months for begin, months in zip(start, time))
    latest_start = [0] * n
    for course in reversed(order):
        # The course must end before the latest start of everything that needs it.
        deadline = min((latest_start[later] for later in unlocks[course]), default=total)
        latest_start[course] = deadline - time[course]
    return [late - early for late, early in zip(latest_start, start)]


def bottleneck_courses(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> list[int]:
    """Return, in increasing order, each course that raises the total if it takes longer."""
    spare = spare_months(n, relations, time)
    return [course for course in range(1, n + 1) if spare[course - 1] == 0]


def courses_worth_shortening(
    n: int, relations: Sequence[Sequence[int]], time: Sequence[int]
) -> list[int]:
    """Return, in increasing order, each course that lowers the total by one month
    when that course alone takes one month less.
    """
    times = earliest_times(n, relations, time)
    # A course helps only if no other bottleneck course runs at the same moment.
    running = sorted(
        (*times[course - 1], course) for course in bottleneck_courses(n, relations, time)
    )
    result: list[int] = []
    latest_finish = 0
    for position, (begin, finish, course) in enumerate(running):
        alone_before = latest_finish <= begin
        is_last = position + 1 == len(running)
        alone_after = is_last or running[position + 1][0] >= finish
        if alone_before and alone_after:
            result.append(course)
        latest_finish = max(latest_finish, finish)
    return sorted(result)
