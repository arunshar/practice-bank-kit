"""Layover experiences that exactly fill the time (h009)."""

from __future__ import annotations

import math
from typing import List, Sequence, Tuple

# How far ten times a duration may sit from a whole number. It absorbs float
# noise such as 0.1 + 0.2, and it still rejects a real second decimal.
_TOLERANCE = 1e-6


def _to_tenths(hours: float) -> int:
    """Return the hours as a whole number of tenths of an hour, so 3.6 gives 36.

    Raise ValueError when hours is not a finite int or float, is negative,
    or has more than one decimal place.
    """
    # bool is a subclass of int, so it needs its own check.
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        raise ValueError(f"not a number of hours: {hours!r}")
    if (isinstance(hours, float) and not math.isfinite(hours)) or hours < 0:
        raise ValueError(f"hours must be finite and at least 0: {hours!r}")
    if hours == int(hours):
        return int(hours) * 10  # exact, even when a float product would overflow
    scaled = hours * 10
    tenths = round(scaled)  # int() would turn 7.999999 into 7
    if abs(scaled - tenths) > _TOLERANCE:
        raise ValueError(f"more than one decimal place: {hours!r}")
    return tenths


def _parse(experiences: Sequence[float], total_hours: float) -> Tuple[List[int], int]:
    """Return the distinct durations, ascending, and the target, in tenths."""
    durations = sorted({_to_tenths(hours) for hours in experiences})
    if durations and durations[0] == 0:
        raise ValueError("every experience must last longer than 0 hours")
    return durations, _to_tenths(total_hours)


def _fill_tables(durations: Sequence[int], target: int) -> Tuple[List[int], List[int]]:
    """Return (best, last) for every total from 0 to target.

    best[t] is the fewest experiences that total t, or target + 1 when t is
    unreachable. last[t] is one duration that ends such a plan, or 0.
    """
    unreachable = target + 1  # each booking adds at least 1, so none needs more
    best = [0] + [unreachable] * target
    last = [0] * (target + 1)
    for total in range(1, target + 1):
        for duration in durations:
            if duration > total:
                break  # durations are ascending
            count = best[total - duration] + 1
            # An unreachable remainder gives target + 2, which never wins.
            if count < best[total]:
                best[total] = count
                last[total] = duration
    return best, last


def fewest_experiences(experiences: Sequence[float], total_hours: float) -> int:
    """Return the fewest bookings whose durations sum to exactly total_hours.

    Return 0 when no exact combination exists or when total_hours is 0.
    Raise ValueError for invalid input.
    """
    durations, target = _parse(experiences, total_hours)
    best, _ = _fill_tables(durations, target)
    return best[target] if best[target] <= target else 0


def fewest_experiences_plan(
    experiences: Sequence[float], total_hours: float
) -> List[float]:
    """Return the durations of one smallest exact booking, longest first.

    Return [] when no exact combination exists or when total_hours is 0.
    When several smallest bookings exist, any one of them is correct.
    Raise ValueError for invalid input.
    """
    durations, target = _parse(experiences, total_hours)
    best, last = _fill_tables(durations, target)
    if best[target] > target:
        return []
    plan: List[int] = []
    remaining = target
    while remaining > 0:
        plan.append(last[remaining])
        remaining -= last[remaining]
    return [tenths / 10 for tenths in sorted(plan, reverse=True)]


def fullest_booking(
    experiences: Sequence[float], total_hours: float
) -> Tuple[float, int]:
    """Return (hours, count) for the fullest booking of at most total_hours.

    hours is the largest total that can be booked without passing total_hours,
    and count is the fewest bookings that reach it. Return (0.0, 0) when
    nothing fits. Raise ValueError for invalid input.
    """
    durations, target = _parse(experiences, total_hours)
    best, _ = _fill_tables(durations, target)
    reached = target
    while best[reached] > target:  # best[0] is 0, so this stops
        reached -= 1
    return reached / 10, best[reached]


def fewest_experiences_long_total(
    experiences: Sequence[float], total_hours: float
) -> int:
    """Return the same value as fewest_experiences, for a very large total.

    It must finish quickly when total_hours is huge and every experience is
    short. Raise ValueError for invalid input.
    """
    durations, target = _parse(experiences, total_hours)
    if not durations:
        return 0
    longest = durations[-1]
    second = durations[-2] if len(durations) > 1 else 0
    # A smallest plan holds at most longest - 1 bookings that are not the
    # longest one (see solution.md), so together they last at most this long.
    others_limit = (longest - 1) * second
    forced = 0
    if target > others_limit:
        # The longest experience must cover the rest, rounded up.
        forced = min(-(-(target - others_limit) // longest), target // longest)
    rest = target - forced * longest
    best, _ = _fill_tables(durations, rest)
    return forced + best[rest] if best[rest] <= rest else 0
