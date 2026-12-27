"""f002: course plans with prerequisites, durations and batches.

The reports use two pair directions and two numbering schemes, so read each docstring:
- prerequisites [a, b]: course b comes before course a
- relations [u, v]: course u comes before course v
No function recurses, so a long prerequisite chain is safe.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass
from heapq import heapify, heappop, heappush

Pairs = Iterable[Sequence[int]]


# -------------------------------------------------------------- shared helpers


def _checked_pairs(count: int, pairs: Pairs, first_label: int) -> list[tuple[int, int]]:
    """Validate the pairs and return them with labels shifted to 0..count-1.

    Without the range check, a label below the first one would index from the list's end.
    """
    if type(count) is not int or count < 0:
        raise ValueError(f"the course count must be a non-negative integer, got {count!r}")
    last_label = first_label + count - 1
    checked = []
    for pair in pairs:
        try:
            x, y = pair
        except (TypeError, ValueError):
            raise ValueError(f"each pair needs exactly two labels, got {pair!r}") from None
        for label in (x, y):
            if type(label) is not int or not first_label <= label <= last_label:
                raise ValueError(f"label {label!r} is outside {first_label}..{last_label}")
        checked.append((x - first_label, y - first_label))
    return checked


def _check_times(count: int, times: Sequence[int]) -> None:
    """Require one non-negative integer duration per course."""
    if len(times) != count:
        raise ValueError(f"expected {count} durations, got {len(times)}")
    for value in times:
        if type(value) is not int or value < 0:
            raise ValueError(f"a duration must be a non-negative integer, got {value!r}")


def _build(count: int, edges: Iterable[tuple[int, int]]) -> tuple[list[list[int]], list[int]]:
    """Return (unlocks, unmet) for edges (before, after)."""
    unlocks: list[list[int]] = [[] for _ in range(count)]
    unmet = [0] * count
    for before, after in edges:
        unlocks[before].append(after)
        unmet[after] += 1  # a repeated pair is counted twice here and removed twice later
    return unlocks, unmet


def _waves(count: int, edges: Iterable[tuple[int, int]]) -> list[list[int]]:
    """Group courses into waves. Courses on or behind a cycle are left out."""
    unlocks, unmet = _build(count, edges)
    wave = [course for course in range(count) if unmet[course] == 0]
    waves: list[list[int]] = []
    while wave:
        waves.append(wave)
        next_wave: list[int] = []
        for course in wave:
            for later in unlocks[course]:
                unmet[later] -= 1
                if unmet[later] == 0:
                    next_wave.append(later)
        wave = next_wave
    return waves


def _complete_waves(count: int, edges: Iterable[tuple[int, int]]) -> list[list[int]]:
    """Return the waves, or raise ValueError when a cycle blocks some course."""
    waves = _waves(count, edges)
    if sum(map(len, waves)) < count:
        raise ValueError("the prerequisites contain a cycle")
    return waves


def _flip(pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Turn (course, prerequisite) pairs into (before, after) edges."""
    return [(b, a) for a, b in pairs]


# ---------------------------------------------------------------- base problem


def can_finish(num_courses: int, prerequisites: Pairs) -> bool:
    """Return True when every course can be completed.

    Courses are 0 to num_courses - 1, and [a, b] means that b comes before a.
    Raise ValueError for invalid input.
    """
    # Zero courses also give an empty order, but they can be finished.
    return len(find_order(num_courses, prerequisites)) == num_courses


def find_order(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return any valid order of all the courses, or an empty list when none exists.

    Courses are 0 to num_courses - 1, and [a, b] means that b comes before a.
    Raise ValueError for invalid input.
    """
    edges = _flip(_checked_pairs(num_courses, prerequisites, 0))
    order = [course for wave in _waves(num_courses, edges) for course in wave]
    return order if len(order) == num_courses else []


def find_cycle(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return the courses of one cycle, or an empty list when there is none.

    Courses are 0 to num_courses - 1, and [a, b] means that b comes before a.
    Each returned course comes before the next one, and the last comes before the first.
    No course is repeated. Raise ValueError for invalid input.
    """
    pairs = _checked_pairs(num_courses, prerequisites, 0)
    stuck = [True] * num_courses
    for wave in _waves(num_courses, _flip(pairs)):
        for course in wave:
            stuck[course] = False

    # Each stuck course still waits for at least one stuck prerequisite. Remember one.
    waits_for = {a: b for a, b in pairs if stuck[a] and stuck[b]}
    if not waits_for:
        return []
    course = next(iter(waits_for))
    position: dict[int, int] = {}
    path: list[int] = []
    while course not in position:
        position[course] = len(path)
        path.append(course)
        course = waits_for[course]
    # The path reads "needs", so its reverse reads "comes before".
    return path[position[course]:][::-1]


# ------------------------------------------------------- follow-ups 1, 2 and 3


def unit_total_time(num_courses: int, prerequisites: Pairs) -> int:
    """Follow-up 1: Return the total time when every course takes 1 unit.

    Any number of courses can run together, and a course waits for all its prerequisites.
    Courses are 0 to num_courses - 1, and [a, b] means that b comes before a.
    Raise ValueError for invalid input or for a cycle.
    """
    edges = _flip(_checked_pairs(num_courses, prerequisites, 0))
    return len(_complete_waves(num_courses, edges))


def batch_total_time(n: int, prerequisites: Pairs, times: Sequence[int]) -> int:
    """Follow-up 2: Return the total time when courses run in batches.

    A batch holds every course whose prerequisites were all in earlier batches, and the
    next batch starts only when the whole current batch has finished.
    Courses are 1 to n, [a, b] means that b comes before a, and course i takes times[i - 1].
    Raise ValueError for invalid input or for a cycle.
    """
    edges = _flip(_checked_pairs(n, prerequisites, 1))
    _check_times(n, times)
    return sum(max(times[course] for course in wave) for wave in _complete_waves(n, edges))


def any_prerequisite_time(n: int, prerequisites: Pairs, times: Sequence[int]) -> int:
    """Follow-up 3: Return the total time when one finished prerequisite is enough.

    A course starts as soon as any one of its prerequisites has finished, and a course
    without prerequisites starts at time 0. All n courses are taken.
    Courses are 1 to n, [a, b] means that b comes before a, and course i takes times[i - 1].
    Raise ValueError for invalid input or when some course can never start.
    """
    unlocks, unmet = _build(n, _flip(_checked_pairs(n, prerequisites, 1)))
    _check_times(n, times)
    started = [count == 0 for count in unmet]
    running = [(times[course], course) for course in range(n) if started[course]]
    heapify(running)
    finished = 0
    total = 0
    while running:
        # Courses leave in order of finish time, so the first prerequisite to leave
        # is the earliest one. It fixes the start of every course that it unlocks.
        total, course = heappop(running)
        finished += 1
        for later in unlocks[course]:
            if not started[later]:
                started[later] = True
                heappush(running, (total + times[later], later))
    if finished < n:
        raise ValueError("some course can never start")
    return total


# ------------------------------------------------- variant: no batch boundary


def minimum_time(n: int, relations: Pairs, time: Sequence[int]) -> int:
    """Variant: Return the smallest total time when no course waits for a batch.

    A course starts as soon as all its own prerequisites have finished.
    Courses are 1 to n, [u, v] means that u comes before v, and course i takes time[i - 1].
    Raise ValueError for invalid input or for a cycle.
    """
    edges = _checked_pairs(n, relations, 1)
    _check_times(n, time)
    unlocks, unmet = _build(n, edges)
    ready = deque(course for course in range(n) if unmet[course] == 0)
    start = [0] * n
    finished = 0
    total = 0
    while ready:
        course = ready.popleft()
        finished += 1
        # Every prerequisite was handled earlier, so start[course] is final here.
        finish = start[course] + time[course]
        total = max(total, finish)
        for later in unlocks[course]:
            start[later] = max(start[later], finish)
            unmet[later] -= 1
            if unmet[later] == 0:
                ready.append(later)
    if finished < n:
        raise ValueError("the relations contain a cycle")
    return total


# --------------------------------------- variant: course objects that can fail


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
    """Variant: Run every course and return the course ids, one entry per attempt.

    did_fail(course) is called exactly once after each attempt. A failed course runs again
    after the courses that are already waiting to run. A course runs only after all its
    previous courses have succeeded.
    Raise ValueError before the first attempt for a repeated id, an unknown previous
    course, a cycle or a max_attempts below 1. Raise RuntimeError when one course has
    failed max_attempts times.
    """
    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError(f"max_attempts must be a positive integer, got {max_attempts!r}")
    items = list(courses)
    index = {course.course_id: i for i, course in enumerate(items)}
    if len(index) < len(items):
        raise ValueError("two courses share one id")
    edges = []
    for i, course in enumerate(items):
        for previous in course.prev_courses:
            if previous not in index:
                raise ValueError(f"unknown previous course {previous!r}")
            edges.append((index[previous], i))
    _complete_waves(len(items), edges)  # find a cycle before anything has run

    unlocks, unmet = _build(len(items), edges)
    ready = deque(i for i in range(len(items)) if unmet[i] == 0)
    failures = [0] * len(items)
    log: list[Hashable] = []
    while ready:
        i = ready.popleft()
        log.append(items[i].course_id)
        if did_fail(items[i]):
            failures[i] += 1
            if failures[i] == max_attempts:
                raise RuntimeError(f"course {items[i].course_id!r} failed {max_attempts} times")
            ready.append(i)
            continue  # nothing is unlocked by a failed attempt
        for later in unlocks[i]:
            unmet[later] -= 1
            if unmet[later] == 0:
                ready.append(later)
    return log
