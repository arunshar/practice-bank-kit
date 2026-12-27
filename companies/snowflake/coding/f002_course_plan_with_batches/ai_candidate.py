"""Course planning with prerequisites, durations, batches and retries.

Pair conventions:
- prerequisites [a, b]: course b must be finished before course a
- relations [u, v]: course u must be finished before course v

Every function is iterative, so long prerequisite chains do not hit the recursion limit.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass

Pairs = Iterable[Sequence[int]]


def _parse_pairs(count: int, pairs: Pairs, base: int) -> list[tuple[int, int]]:
    """Validate the pairs and shift their labels to 0..count-1."""
    if type(count) is not int or count < 0:
        raise ValueError(f"course count must be a non-negative integer, got {count!r}")
    parsed: list[tuple[int, int]] = []
    for pair in pairs:
        try:
            first, second = pair
        except (TypeError, ValueError):
            raise ValueError(f"expected a pair of labels, got {pair!r}") from None
        for label in (first, second):
            if type(label) is not int or not base <= label < base + count:
                raise ValueError(f"invalid course label {label!r}")
        parsed.append((first - base, second - base))
    return parsed


def _validate_times(count: int, times: Sequence[int]) -> None:
    """Require exactly one non-negative integer duration per course."""
    if len(times) != count:
        raise ValueError(f"expected {count} durations, got {len(times)}")
    for value in times:
        if type(value) is not int or value < 0:
            raise ValueError(f"invalid duration {value!r}")


def _build_graph(
    count: int, edges: Iterable[tuple[int, int]]
) -> tuple[list[list[int]], list[int]]:
    """Return the adjacency list and the in-degrees for (before, after) edges."""
    graph: list[list[int]] = [[] for _ in range(count)]
    indegree = [0] * count
    for before, after in edges:
        graph[before].append(after)
        indegree[after] += 1
    return graph, indegree


def _levels(count: int, edges: Iterable[tuple[int, int]]) -> list[list[int]]:
    """Run Kahn's algorithm level by level and return the levels it completes."""
    graph, indegree = _build_graph(count, edges)
    level = [course for course in range(count) if indegree[course] == 0]
    levels: list[list[int]] = []
    while level:
        levels.append(level)
        following: list[int] = []
        for course in level:
            for neighbor in graph[course]:
                indegree[neighbor] -= 1
                if indegree[neighbor] == 0:
                    following.append(neighbor)
        level = following
    return levels


def _all_levels(count: int, edges: Iterable[tuple[int, int]]) -> list[list[int]]:
    """Return the levels of an acyclic graph, or raise ValueError on a cycle."""
    levels = _levels(count, edges)
    if sum(len(level) for level in levels) != count:
        raise ValueError("prerequisites contain a cycle")
    return levels


def _reverse(pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Convert (course, prerequisite) pairs to (before, after) edges."""
    return [(prerequisite, course) for course, prerequisite in pairs]


def can_finish(num_courses: int, prerequisites: Pairs) -> bool:
    """Return True if all the courses can be completed."""
    return len(find_order(num_courses, prerequisites)) == num_courses


def find_order(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return a valid order of all the courses, or an empty list if there is none."""
    edges = _reverse(_parse_pairs(num_courses, prerequisites, 0))
    order = [course for level in _levels(num_courses, edges) for course in level]
    return order if len(order) == num_courses else []


def find_cycle(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return the courses of one cycle in "comes before" order, or an empty list.

    Kahn's algorithm removes every course that can be completed. Each remaining course
    has a remaining prerequisite, so following those links must revisit a course.
    """
    pairs = _parse_pairs(num_courses, prerequisites, 0)
    completed = {course for level in _levels(num_courses, _reverse(pairs)) for course in level}
    blocked_by: dict[int, int] = {}
    for course, prerequisite in pairs:
        if course not in completed and prerequisite not in completed:
            blocked_by[course] = prerequisite
    if not blocked_by:
        return []

    course = next(iter(blocked_by))
    visited: set[int] = set()
    path: list[int] = []
    while course not in visited:
        visited.add(course)
        path.append(course)
        course = blocked_by[course]
    path.reverse()
    return path


def unit_total_time(num_courses: int, prerequisites: Pairs) -> int:
    """Return the total time when every course takes one unit."""
    edges = _reverse(_parse_pairs(num_courses, prerequisites, 0))
    return len(_all_levels(num_courses, edges))


def batch_total_time(n: int, prerequisites: Pairs, times: Sequence[int]) -> int:
    """Return the total time when each batch waits for the whole previous batch."""
    edges = _reverse(_parse_pairs(n, prerequisites, 1))
    _validate_times(n, times)
    return sum(max(times[course] for course in level) for level in _all_levels(n, edges))


def any_prerequisite_time(n: int, prerequisites: Pairs, times: Sequence[int]) -> int:
    """Return the total time when one finished prerequisite is enough to start a course.

    A breadth-first search starts from the courses without prerequisites. Each course is
    scheduled once, by the first prerequisite that reaches it. Runs in O(n + m).
    """
    graph, indegree = _build_graph(n, _reverse(_parse_pairs(n, prerequisites, 1)))
    _validate_times(n, times)
    finish: list[int | None] = [None] * n
    queue: deque[int] = deque()
    for course in range(n):
        if indegree[course] == 0:
            finish[course] = times[course]
            queue.append(course)

    scheduled = 0
    total = 0
    while queue:
        course = queue.popleft()
        scheduled += 1
        total = max(total, finish[course])
        for neighbor in graph[course]:
            if finish[neighbor] is None:
                finish[neighbor] = finish[course] + times[neighbor]
                queue.append(neighbor)
    if scheduled != n:
        raise ValueError("some course can never start")
    return total


def minimum_time(n: int, relations: Pairs, time: Sequence[int]) -> int:
    """Return the smallest total time when each course waits only for its own prerequisites."""
    edges = _parse_pairs(n, relations, 1)
    _validate_times(n, time)
    graph, indegree = _build_graph(n, edges)
    earliest = [0] * n
    queue = deque(course for course in range(n) if indegree[course] == 0)
    processed = 0
    total = 0
    while queue:
        course = queue.popleft()
        processed += 1
        finish = earliest[course] + time[course]
        total = max(total, finish)
        for neighbor in graph[course]:
            earliest[neighbor] = max(earliest[neighbor], finish)
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)
    if processed != n:
        raise ValueError("relations contain a cycle")
    return total


@dataclass(frozen=True)
class Course:
    """A course with its own id and the ids of the courses that must come before it."""

    course_id: Hashable
    prev_courses: Sequence[Hashable] = ()


def run_courses(
    courses: Iterable[Course],
    did_fail: Callable[[Course], bool],
    max_attempts: int = 10,
) -> list[Hashable]:
    """Run every course, retrying failures, and return the course ids in attempt order.

    A failed course goes to the back of the queue. The plan is validated before the first
    attempt, and RuntimeError is raised once the retry limit is reached.
    """
    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError(f"max_attempts must be a positive integer, got {max_attempts!r}")
    plan = list(courses)
    index = {course.course_id: i for i, course in enumerate(plan)}
    if len(index) != len(plan):
        raise ValueError("course ids must be unique")
    edges: list[tuple[int, int]] = []
    for i, course in enumerate(plan):
        for previous in course.prev_courses:
            if previous not in index:
                raise ValueError(f"unknown previous course {previous!r}")
            edges.append((index[previous], i))
    _all_levels(len(plan), edges)

    graph, indegree = _build_graph(len(plan), edges)
    queue = deque(i for i in range(len(plan)) if indegree[i] == 0)
    attempts: list[Hashable] = []
    failures = 0
    while queue:
        i = queue.popleft()
        course = plan[i]
        attempts.append(course.course_id)
        if did_fail(course):
            failures += 1
            if failures >= max_attempts:
                raise RuntimeError(f"course {course.course_id!r} failed {max_attempts} times")
            queue.append(i)
            continue
        for neighbor in graph[i]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)
    return attempts
