"""Minimum hours to finish target courses: base problem and three variants."""

from collections import deque
from typing import Iterable, Optional, Sequence


def _is_int(value: object) -> bool:
    """Return whether value is an int and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_course(course: object, count: int) -> None:
    """Raise ValueError unless course is a valid course number."""
    # A negative number would silently index from the end of a list.
    if not _is_int(course) or not 0 <= course < count:
        raise ValueError(f"course must be an integer in [0, {count}): {course!r}")


def _needed_in_order(
    hours: Sequence[int],
    prerequisites: Iterable[tuple[int, int]],
    targets: Iterable[int],
    completed: Iterable[int] = (),
) -> Optional[tuple[list[int], list[list[int]]]]:
    """Validate the input and order the needed courses, prerequisites first.

    Return (order, required), where required[c] lists the direct prerequisites
    of c that still matter. Return None when needed courses form a cycle.
    """
    count = len(hours)
    for value in hours:
        if not _is_int(value) or value < 0:
            raise ValueError(f"hours must be nonnegative integers: {value!r}")

    done = [False] * count
    for course in completed:
        _check_course(course, count)
        done[course] = True

    required: list[list[int]] = [[] for _ in range(count)]
    for pair in prerequisites:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"each prerequisite must be a pair: {pair!r}")
        course, before = pair
        _check_course(course, count)
        _check_course(before, count)
        # A completed prerequisite no longer makes anything wait.
        if not done[before]:
            required[course].append(before)

    # Step 1: walk backward from all targets at once to find needed courses.
    needed = [False] * count
    stack: list[int] = []
    for course in targets:
        _check_course(course, count)
        if not done[course] and not needed[course]:
            needed[course] = True
            stack.append(course)
    found: list[int] = []
    while stack:
        course = stack.pop()
        found.append(course)
        for before in required[course]:
            if not needed[before]:
                needed[before] = True
                stack.append(before)

    # Step 2: Kahn's algorithm on the needed courses only. A repeated pair is
    # stored twice and counted twice, so the counts still reach zero.
    unlocks: dict[int, list[int]] = {course: [] for course in found}
    waiting = {course: len(required[course]) for course in found}
    for course in found:
        for before in required[course]:
            unlocks[before].append(course)
    ready = deque(course for course in found if waiting[course] == 0)
    order: list[int] = []
    while ready:
        course = ready.popleft()
        order.append(course)
        for after in unlocks[course]:
            waiting[after] -= 1
            if waiting[after] == 0:
                ready.append(after)

    if len(order) < len(found):
        return None  # The leftover courses include a cycle.
    return order, required


def _finish_times(
    hours: Sequence[int], order: list[int], required: list[list[int]]
) -> dict[int, int]:
    """Map each course in order to its earliest finish hour."""
    finish: dict[int, int] = {}
    for course in order:
        start = max((finish[before] for before in required[course]), default=0)
        finish[course] = start + hours[course]
    return finish


def minimum_hours(
    hours: Sequence[int],
    prerequisites: Iterable[tuple[int, int]],
    targets: Iterable[int],
) -> int:
    """Return the fewest hours that pass before every target is finished.

    hours[c] is the length of course c. Each pair (course, required) means
    that required must be finished before course starts. Any number of courses
    may be studied at the same time. Return 0 when there are no targets, and
    -1 when the targets can never be finished. Raise ValueError for a course
    number outside 0 to len(hours) - 1, or for an hour value that is not a
    nonnegative integer.
    """
    return minimum_hours_with_completed(hours, prerequisites, targets, ())


def minimum_hours_one_at_a_time(
    hours: Sequence[int],
    prerequisites: Iterable[tuple[int, int]],
    targets: Iterable[int],
) -> int:
    """Return the fewest hours to finish every target, one course at a time.

    The input and the special results are the same as for minimum_hours, but
    only one course may be studied at any moment.
    """
    plan = _needed_in_order(hours, prerequisites, targets)
    if plan is None:
        return -1
    order, _ = plan
    return sum(hours[course] for course in order)


def earliest_schedule(
    hours: Sequence[int],
    prerequisites: Iterable[tuple[int, int]],
    targets: Iterable[int],
) -> Optional[dict[int, tuple[int, int]]]:
    """Return the earliest (start, finish) hours of every needed course.

    The keys are the targets and every course that they need, directly or
    through other courses. Any number of courses may be studied at the same
    time. Return {} when there are no targets, and None when the targets can
    never be finished. Raise ValueError as minimum_hours does.
    """
    plan = _needed_in_order(hours, prerequisites, targets)
    if plan is None:
        return None
    finish = _finish_times(hours, *plan)
    return {course: (end - hours[course], end) for course, end in finish.items()}


def minimum_hours_with_completed(
    hours: Sequence[int],
    prerequisites: Iterable[tuple[int, int]],
    targets: Iterable[int],
    completed: Iterable[int],
) -> int:
    """Return the fewest further hours when some courses are already finished.

    A course in completed takes no more time and no longer needs its own
    prerequisites. Everything else is the same as for minimum_hours, and a
    bad course number in completed also raises ValueError.
    """
    plan = _needed_in_order(hours, prerequisites, targets, completed)
    if plan is None:
        return -1
    return max(_finish_times(hours, *plan).values(), default=0)
