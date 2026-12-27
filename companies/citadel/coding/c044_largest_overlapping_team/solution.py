"""c044: size of the largest team in which one core member overlaps the rest."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from typing import List, Optional, Sequence, Tuple


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_windows(start_times: Sequence[int], end_times: Sequence[int]) -> None:
    if len(start_times) != len(end_times):
        raise ValueError("start_times and end_times must have the same length")
    for i, (start, end) in enumerate(zip(start_times, end_times)):
        if not _is_int(start) or not _is_int(end):
            raise ValueError(f"employee {i} has a time that is not an integer")
        if start > end:
            raise ValueError(f"employee {i} starts after the window ends")


def _team_sizes(start_times: Sequence[int], end_times: Sequence[int]) -> List[int]:
    """Return, for each employee, the size of the best team with that core."""
    starts = sorted(start_times)
    ends = sorted(end_times)
    sizes = []
    for start, end in zip(start_times, end_times):
        arrived = bisect_right(starts, end)  # windows that start by our end
        gone = bisect_left(ends, start)  # windows that end before our start
        # Every window in "gone" is also in "arrived", so subtraction is safe.
        # The core itself is in "arrived" and not in "gone".
        sizes.append(arrived - gone)
    return sizes


def largest_team_size(start_times: Sequence[int], end_times: Sequence[int]) -> int:
    """Return the size of the largest team with a core member.

    The core member's closed window overlaps every other member's closed
    window. Return 0 when there is no employee. Raise ValueError for lists of
    different lengths, a time that is not an integer, or a start after its end.
    """
    _check_windows(start_times, end_times)
    return max(_team_sizes(start_times, end_times), default=0)


def largest_team(
    start_times: Sequence[int], end_times: Sequence[int]
) -> Optional[Tuple[int, List[int]]]:
    """Return (core index, ascending member indices) for a largest team.

    The member list includes the core. The smallest core index wins a tie.
    Return None when there is no employee. Raise ValueError for the same bad
    input as largest_team_size.
    """
    _check_windows(start_times, end_times)
    sizes = _team_sizes(start_times, end_times)
    if not sizes:
        return None
    core = sizes.index(max(sizes))  # index() finds the first maximum
    members = [
        i
        for i, (start, end) in enumerate(zip(start_times, end_times))
        if start <= end_times[core] and end >= start_times[core]
    ]
    return core, members


def largest_team_size_min_shared(
    start_times: Sequence[int], end_times: Sequence[int], min_shared: int
) -> int:
    """Return the largest team size when shared time has a minimum length.

    The core must share at least min_shared units of time with every other
    member. One person is a valid team whatever the window length. Return 0
    when there is no employee. Raise ValueError for the same bad input as
    largest_team_size, or when min_shared is negative or not an integer.
    """
    _check_windows(start_times, end_times)
    if not _is_int(min_shared) or min_shared < 0:
        raise ValueError("min_shared must be an integer of at least 0")
    if not start_times:
        return 0
    # A window shorter than min_shared cannot share that much with anyone.
    # For the rest, moving each end back by min_shared turns "share at least
    # min_shared" into the plain closed overlap of the base problem.
    kept_starts = []
    kept_ends = []
    for start, end in zip(start_times, end_times):
        if end - start >= min_shared:
            kept_starts.append(start)
            kept_ends.append(end - min_shared)
    return max(_team_sizes(kept_starts, kept_ends), default=1)


def largest_common_moment_team_size(
    start_times: Sequence[int], end_times: Sequence[int]
) -> int:
    """Return the largest number of employees present at one single moment.

    A window includes both of its endpoints. Return 0 when there is no
    employee. Raise ValueError for the same bad input as largest_team_size.
    """
    _check_windows(start_times, end_times)
    ends = sorted(end_times)
    best = 0
    gone = 0
    for arrived, moment in enumerate(sorted(start_times), start=1):
        # Someone who leaves exactly at this moment is still present.
        while ends[gone] < moment:
            gone += 1
        best = max(best, arrived - gone)
    return best
