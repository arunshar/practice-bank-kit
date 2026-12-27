"""a130: Task Scheduler with a cooldown."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence


def _check_int(value: int, lowest: int, name: str) -> None:
    """Raise ValueError unless value is a real integer that is at least lowest."""
    if isinstance(value, bool) or not isinstance(value, int) or value < lowest:
        raise ValueError(f"{name} must be an integer that is at least {lowest}")


def _check_tasks(tasks: Sequence[str]) -> None:
    """Raise ValueError unless every label is a non-empty string."""
    for label in tasks:
        if not isinstance(label, str) or not label:
            raise ValueError("every task label must be a non-empty string")


def least_time(tasks: Sequence[str], n: int) -> int:
    """Return the fewest time units in which one processor can finish all tasks.

    At least n units must lie between two runs of the same label. The tasks may
    run in any order. Return 0 when there are no tasks. Raise ValueError for a
    label that is not a non-empty string, or for an n that is not an integer >= 0.
    """
    return least_time_with_workers(tasks, n, 1)


def build_schedule(tasks: Sequence[str], n: int) -> list[str | None]:
    """Return a shortest timeline for one processor.

    Entry t is the label that runs in unit t, or None when the processor is idle.
    At least n units lie between two runs of the same label. Any shortest timeline
    is correct. Return [] when there are no tasks. Raise ValueError for bad labels
    or for an n that is not an integer >= 0.
    """
    total = least_time(tasks, n)
    timeline: list[str | None] = [None] * total
    slots = _slot_order(total, n + 1)
    # Place the labels one after another, and start with the largest count.
    for label, count in Counter(tasks).most_common():
        for _ in range(count):
            timeline[next(slots)] = label
    return timeline


def _slot_order(total: int, step: int) -> Iterator[int]:
    """Yield every unit in 0..total-1 once, one column (unit % step) at a time.

    Written as rows of `step` units, the timeline has `long_columns` columns with
    one extra unit, on the left. They go first, from right to left. The shorter
    columns follow, also from right to left. solution.md proves that this order
    keeps equal labels at least `step` units apart.
    """
    long_columns = total % step
    for column in range(long_columns - 1, -1, -1):
        yield from range(column, total, step)
    # min() skips the empty columns when step is larger than total.
    for column in range(min(step, total) - 1, long_columns - 1, -1):
        yield from range(column, total, step)


def least_time_in_order(tasks: Sequence[str], n: int) -> int:
    """Return the fewest time units when the tasks must run in the given order.

    Only idle units may be added. At least n units must lie between two runs of the
    same label. Return 0 when there are no tasks. Raise ValueError for bad labels
    or for an n that is not an integer >= 0.
    """
    _check_int(n, 0, "n")
    _check_tasks(tasks)
    next_allowed: dict[str, int] = {}  # label -> first unit in which it may run again
    clock = 0  # first unit after the last task that ran
    for label in tasks:
        start = max(clock, next_allowed.get(label, 0))
        next_allowed[label] = start + n + 1
        clock = start + 1
    return clock


def least_time_with_workers(tasks: Sequence[str], n: int, workers: int) -> int:
    """Return the fewest time units when up to `workers` tasks can run in each unit.

    Two runs of one label, on any workers, need at least n units between them, so
    they never share a unit. Return 0 when there are no tasks. Raise ValueError
    for bad labels, for a bad n, or for a workers value that is not an integer >= 1.
    """
    _check_int(n, 0, "n")
    _check_int(workers, 1, "workers")
    _check_tasks(tasks)
    if not tasks:
        return 0

    counts = Counter(tasks)
    most = max(counts.values())
    # How many labels are tied for the largest count?
    tied = sum(1 for count in counts.values() if count == most)

    # In the first (most - 1) * (n + 1) units, a label can run at most most - 1
    # times. Each tied label therefore still has a run left after those units.
    cooldown_bound = (most - 1) * (n + 1) + _ceil_div(tied, workers)
    # The workers also need enough unit slots for all tasks.
    work_bound = _ceil_div(len(tasks), workers)
    return max(cooldown_bound, work_bound)


def _ceil_div(a: int, b: int) -> int:
    """Return a / b rounded up, for a >= 0 and b >= 1."""
    return (a + b - 1) // b
