"""Largest valid team from overlapping work shifts.

A team is valid when one member, the core, overlaps every other member. For a
fixed core the best team is everyone who overlaps it, so each core's team size
comes from two binary searches: one over the sorted starts and one over the
sorted ends. The variants reuse the same counting helper where possible.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from typing import List, Optional, Sequence, Tuple


def _is_plain_int(value: object) -> bool:
    """Return True for integers, excluding Booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(start_times: Sequence[int], end_times: Sequence[int]) -> None:
    """Raise ValueError unless the two lists describe legal closed shifts."""
    if len(start_times) != len(end_times):
        raise ValueError("start_times and end_times must have the same length")
    for i, (start, end) in enumerate(zip(start_times, end_times)):
        if not _is_plain_int(start) or not _is_plain_int(end):
            raise ValueError(f"shift {i} has a time that is not an integer")
        if start > end:
            raise ValueError(f"shift {i} starts after it ends")


def _sizes_by_core(start_times: Sequence[int], end_times: Sequence[int]) -> List[int]:
    """Return the size of the best team for each choice of core."""
    sorted_starts = sorted(start_times)
    sorted_ends = sorted(end_times)
    return [
        bisect_right(sorted_starts, end) - bisect_left(sorted_ends, start)
        for start, end in zip(start_times, end_times)
    ]


def largest_team_size(start_times: Sequence[int], end_times: Sequence[int]) -> int:
    """Return the size of the largest valid team, or 0 with no employees.

    Runs in O(n log n) time and O(n) space.
    """
    _validate(start_times, end_times)
    return max(_sizes_by_core(start_times, end_times), default=0)


def largest_team(
    start_times: Sequence[int], end_times: Sequence[int]
) -> Optional[Tuple[int, List[int]]]:
    """Return (core index, ascending member indices) for a largest team.

    The smallest core index wins a tie. Return None with no employees.
    Runs in O(n log n) time and O(n) space.
    """
    _validate(start_times, end_times)
    if not start_times:
        return None
    sizes = _sizes_by_core(start_times, end_times)
    core = next(i for i, size in enumerate(sizes) if size == max(sizes))
    core_start, core_end = start_times[core], end_times[core]
    members = [
        i
        for i, (start, end) in enumerate(zip(start_times, end_times))
        if start <= core_end and end >= core_start
    ]
    return core, members


def largest_team_size_min_shared(
    start_times: Sequence[int], end_times: Sequence[int], min_shared: int
) -> int:
    """Return the largest team size when the core shares min_shared time units.

    Two shifts share at least min_shared units when each one starts no later
    than min_shared units before the other one ends. Moving every end back by
    min_shared therefore reduces the task to the base problem.
    Runs in O(n log n) time and O(n) space.
    """
    _validate(start_times, end_times)
    if not _is_plain_int(min_shared) or min_shared < 0:
        raise ValueError("min_shared must be a non-negative integer")
    if not start_times:
        return 0
    shifted_ends = [end - min_shared for end in end_times]
    # One person is always a valid team.
    return max(1, max(_sizes_by_core(start_times, shifted_ends)))


def largest_common_moment_team_size(
    start_times: Sequence[int], end_times: Sequence[int]
) -> int:
    """Return the largest number of employees present at one moment.

    Sweeps over arrival and departure events in time order.
    Runs in O(n log n) time and O(n) space.
    """
    _validate(start_times, end_times)
    events = [(start, 1) for start in start_times]
    events += [(end, -1) for end in end_times]
    events.sort()
    present = 0
    best = 0
    for _, change in events:
        present += change
        best = max(best, present)
    return best
