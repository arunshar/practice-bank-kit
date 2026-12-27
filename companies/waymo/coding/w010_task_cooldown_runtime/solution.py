"""w010: total run time with a cooldown per task type."""
from __future__ import annotations

from collections import Counter

DEFAULT_COOLDOWN = 3


def _check_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a real integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _start_gap(cooldown: int, task_time: int, measured_from_start: bool) -> int:
    """Smallest distance between the starts of two tasks of the same type."""
    if measured_from_start:
        # Tasks cannot overlap, so starts are always at least task_time apart.
        return max(cooldown, task_time)
    return task_time + cooldown


def fixed_order_runtime(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    task_time: int = 1,
    *,
    measured_from_start: bool = False,
) -> int:
    """Return the total time to finish all tasks when the order is fixed.

    The arguments and errors match fixed_order_starts. An empty string takes 0.
    """
    starts = fixed_order_starts(
        tasks, cooldown, task_time, measured_from_start=measured_from_start
    )
    return starts[-1] + task_time if starts else 0


def fixed_order_starts(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    task_time: int = 1,
    *,
    measured_from_start: bool = False,
) -> list[int]:
    """Return the earliest start time of each task when the order is fixed.

    The first task starts at 0. The cooldown runs from the end of the earlier
    task of the same type, or from its start when measured_from_start is True.
    Raise ValueError for a cooldown below 0, a task_time below 1, or a value
    that is not an integer.
    """
    _check_int("cooldown", cooldown, 0)
    _check_int("task_time", task_time, 1)
    gap = _start_gap(cooldown, task_time, measured_from_start)

    last_start: dict[str, int] = {}  # type -> start time of its latest task
    starts: list[int] = []
    worker_free = 0
    for kind in tasks:
        start = worker_free
        if kind in last_start:
            start = max(start, last_start[kind] + gap)
        starts.append(start)
        last_start[kind] = start
        worker_free = start + task_time
    return starts


def min_runtime_any_order(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    *,
    measured_from_start: bool = False,
) -> int:
    """Return the smallest total time over every order of the tasks.

    Each task takes 1 second. The cooldown rule and its errors match
    fixed_order_starts. An empty string takes 0.
    """
    _check_int("cooldown", cooldown, 0)
    if not tasks:
        return 0
    gap = _start_gap(cooldown, 1, measured_from_start)
    counts = Counter(tasks).values()
    most = max(counts)
    tied = sum(1 for count in counts if count == most)
    return max(len(tasks), (most - 1) * gap + tied)


def best_order(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    *,
    measured_from_start: bool = False,
) -> str:
    """Return one order of the tasks that finishes in the smallest total time.

    Each task takes 1 second. The result uses exactly the given tasks, and any
    order that reaches min_runtime_any_order is correct. The cooldown rule and
    its errors match fixed_order_starts.
    """
    # The construction below works for every cooldown and both time models, so
    # these two arguments only need a check.
    _check_int("cooldown", cooldown, 0)
    del measured_from_start
    if not tasks:
        return ""
    counts = Counter(tasks)
    most = max(counts.values())
    frames: list[list[str]] = [[] for _ in range(most - 1)]
    # The most frequent types go first, one copy per frame and one in the tail.
    tail = [kind for kind, count in counts.items() if count == most]
    for frame in frames:
        frame.extend(tail)
    row = most - 2
    for kind, count in counts.items():
        if count == most:
            continue
        # Deal from the last frame back to the first. When a type wraps around,
        # its later copy then sits one place further right, never further left.
        for _ in range(count):
            frames[row].append(kind)
            row = row - 1 if row > 0 else most - 2
    return "".join("".join(frame) for frame in frames) + "".join(tail)
