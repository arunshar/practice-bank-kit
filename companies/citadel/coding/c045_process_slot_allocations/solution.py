"""c045: count slot schedules where no process fills two neighboring slots."""

from collections import deque
from typing import Optional, Sequence

MODULUS = 1_000_000_007


def count_allocations(n_processes: int, n_intervals: int) -> int:
    """Return the number of valid schedules, modulo MODULUS.

    A schedule puts exactly one process in each of n_intervals slots in a row,
    and no process fills two neighboring slots. Zero slots have one schedule.
    Raise ValueError when either argument is not an integer of at least 0.
    """
    _check_not_negative(n_processes, "n_processes")
    _check_not_negative(n_intervals, "n_intervals")
    if n_intervals == 0:
        return 1
    # The first slot is free. Every later slot avoids only its left neighbor.
    later_choices = (n_processes - 1) % MODULUS
    return n_processes * pow(later_choices, n_intervals - 1, MODULUS) % MODULUS


def count_circular_allocations(n_processes: int, n_intervals: int) -> int:
    """Return the number of valid schedules on a repeating cycle, modulo MODULUS.

    The last slot is also a neighbor of the first slot. A cycle of one slot has
    no neighboring pair, and a cycle of zero slots has one schedule.
    Raise ValueError when either argument is not an integer of at least 0.
    """
    _check_not_negative(n_processes, "n_processes")
    _check_not_negative(n_intervals, "n_intervals")
    if n_intervals == 0:
        return 1
    if n_intervals == 1:
        return n_processes % MODULUS
    later_choices = n_processes - 1
    sign = -1 if n_intervals % 2 else 1
    power = pow(later_choices % MODULUS, n_intervals, MODULUS)
    return (power + sign * later_choices) % MODULUS


def count_with_run_limit(n_processes: int, n_intervals: int, max_run: int) -> int:
    """Return the number of schedules with no run above max_run, modulo MODULUS.

    A run is a block of neighboring slots that all hold the same process.
    Zero slots have one schedule. Raise ValueError when n_processes or
    n_intervals is not an integer of at least 0, or when max_run is not an
    integer of at least 1.
    """
    _check_not_negative(n_processes, "n_processes")
    _check_not_negative(n_intervals, "n_intervals")
    if not _is_int(max_run) or max_run < 1:
        raise ValueError("max_run must be an integer of at least 1")

    if n_intervals <= max_run:
        # No run can be too long, so every schedule is valid.
        return pow(n_processes, n_intervals, MODULUS)

    # recent holds the counts for the last max_run lengths, oldest first.
    recent: deque[int] = deque()
    count = 1
    for _ in range(max_run):
        count = count * n_processes % MODULUS
        recent.append(count)
    window_sum = sum(recent) % MODULUS

    # Remove the final run, which has 1 to max_run slots. A shorter valid
    # schedule is left, and the final run had n_processes - 1 possible owners.
    for _ in range(max_run, n_intervals):
        count = (n_processes - 1) * window_sum % MODULUS
        window_sum = (window_sum + count - recent.popleft()) % MODULUS
        recent.append(count)
    return count


def count_with_reserved(n_processes: int, reserved: Sequence[Optional[int]]) -> int:
    """Return the number of valid schedules that keep every reservation.

    reserved has one entry per slot. An entry is None for an open slot, or the
    label of the process that must fill it. Labels run from 1 to n_processes.
    No process fills two neighboring slots, and the count is modulo MODULUS.
    Raise ValueError when n_processes is not an integer of at least 0, or when
    a label is not an integer in that range.
    """
    _check_not_negative(n_processes, "n_processes")
    for label in reserved:
        if label is not None and not (_is_int(label) and 1 <= label <= n_processes):
            raise ValueError("a reserved label must be an integer from 1 to n_processes")
    if not reserved:
        return 1

    # ends_last: ways to fill the prefix so that it ends with last_label.
    # ends_other: ways to end with one particular different label. All the
    # different labels share this value by symmetry. Before any reservation
    # every label is alike, so the two values are equal.
    last_label = reserved[0]
    ends_last = 1
    ends_other = 1 if last_label is None else 0

    for label in reserved[1:]:
        next_last = (n_processes - 1) * ends_other % MODULUS
        next_other = (ends_last + (n_processes - 2) * ends_other) % MODULUS
        if label is None:
            ends_last, ends_other = next_last, next_other
        else:
            ends_last = next_last if label == last_label else next_other
            ends_other = 0
            last_label = label
    return (ends_last + (n_processes - 1) * ends_other) % MODULUS


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_not_negative(value: int, name: str) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0")
