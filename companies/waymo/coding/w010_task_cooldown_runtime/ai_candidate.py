"""Total run time of a task string when each task type has a cooldown.

The fixed-order functions run one greedy pass in linear time. The any-order
functions use a counting formula and a matching frame construction.
"""
from __future__ import annotations

from collections import Counter

DEFAULT_COOLDOWN = 3


def _require_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is an integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def fixed_order_starts(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    task_time: int = 1,
    *,
    measured_from_start: bool = False,
) -> list[int]:
    """Return the earliest start time of each task when the order is fixed.

    The cooldown runs from the end of the previous task of the same type, or
    from its start when measured_from_start is True.
    """
    _require_int("cooldown", cooldown, 0)
    _require_int("task_time", task_time, 1)
    gap = max(cooldown, task_time) if measured_from_start else task_time + cooldown

    ready_at: dict[str, int] = {}  # type -> earliest time it may run again
    starts: list[int] = []
    worker_free = 0
    for kind in tasks:
        # Keep only the types that are still cooling down, to bound the memory.
        ready_at = {k: ready for k, ready in ready_at.items() if ready > worker_free}
        start = ready_at.get(kind, worker_free)
        starts.append(start)
        ready_at[kind] = start + gap
        worker_free = start + task_time
    return starts


def fixed_order_runtime(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    task_time: int = 1,
    *,
    measured_from_start: bool = False,
) -> int:
    """Return the total time to finish all tasks when the order is fixed."""
    starts = fixed_order_starts(
        tasks, cooldown, task_time, measured_from_start=measured_from_start
    )
    return starts[-1] + task_time if starts else 0


def min_runtime_any_order(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    *,
    measured_from_start: bool = False,
) -> int:
    """Return the smallest total time over every order of 1-second tasks.

    The most frequent types define the frames. The answer is the larger of the
    framed length and the number of tasks.
    """
    _require_int("cooldown", cooldown, 0)
    if not tasks:
        return 0
    counts = Counter(tasks).values()
    most = max(counts)
    tied = sum(1 for count in counts if count == most)
    frame_length = cooldown + 1
    return max(len(tasks), (most - 1) * frame_length + tied)


def best_order(
    tasks: str,
    cooldown: int = DEFAULT_COOLDOWN,
    *,
    measured_from_start: bool = False,
) -> str:
    """Return one order of 1-second tasks that reaches the smallest total time.

    Every frame starts with the most frequent types, and the remaining tasks
    are dealt round-robin over the frames. The same order is optimal for every
    cooldown and for both time models.
    """
    _require_int("cooldown", cooldown, 0)
    if not tasks:
        return ""
    counts = Counter(tasks)
    most = max(counts.values())
    leaders = [kind for kind, count in counts.items() if count == most]
    frames = [list(leaders) for _ in range(most - 1)]
    slot = 0
    for kind, count in counts.items():
        if count == most:
            continue
        for _ in range(count):
            frames[slot % len(frames)].append(kind)
            slot += 1
    return "".join("".join(frame) for frame in frames) + "".join(leaders)
