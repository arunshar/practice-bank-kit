"""Fill a layover exactly with bookable experiences.

All durations are converted to integer tenths of an hour, so no float sums are
compared. A bottom-up table over the total time gives the fewest bookings, and
the variants reuse that table.
"""

from __future__ import annotations

import math
from typing import List, Sequence, Tuple

_TOLERANCE = 1e-6
_UNREACHABLE = 10 ** 5


def _to_tenths(hours: float) -> int:
    """Convert hours to integer tenths, or raise ValueError if that is not exact."""
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        raise ValueError(f"expected a number of hours, got {hours!r}")
    if isinstance(hours, float) and not math.isfinite(hours):
        raise ValueError(f"hours must be finite, got {hours!r}")
    if hours < 0:
        raise ValueError(f"hours cannot be negative, got {hours!r}")
    if hours == int(hours):
        return int(hours) * 10
    tenths = round(hours * 10)
    if abs(hours * 10 - tenths) > _TOLERANCE:
        raise ValueError(f"at most one decimal place is allowed, got {hours!r}")
    return tenths


def _normalize(
    experiences: Sequence[float], total_hours: float
) -> Tuple[List[int], int]:
    """Return the distinct durations in ascending order and the target, in tenths."""
    durations = sorted({_to_tenths(hours) for hours in experiences})
    if durations and durations[0] == 0:
        raise ValueError("experience durations must be positive")
    return durations, _to_tenths(total_hours)


def _fewest_table(durations: Sequence[int], target: int) -> List[int]:
    """Return a table whose entry t is the fewest bookings that total t tenths."""
    best = [0] + [_UNREACHABLE] * target
    for total in range(1, target + 1):
        for duration in durations:
            if duration > total:
                break
            best[total] = min(best[total], best[total - duration] + 1)
    return best


def fewest_experiences(experiences: Sequence[float], total_hours: float) -> int:
    """Return the fewest bookings that sum to exactly total_hours, or 0 if none do."""
    durations, target = _normalize(experiences, total_hours)
    best = _fewest_table(durations, target)
    return best[target] if best[target] < _UNREACHABLE else 0


def fewest_experiences_plan(
    experiences: Sequence[float], total_hours: float
) -> List[float]:
    """Return the durations of one smallest exact plan, longest first.

    The list is empty when nothing is booked.
    """
    durations, target = _normalize(experiences, total_hours)
    best = _fewest_table(durations, target)
    if best[target] >= _UNREACHABLE:
        return []
    plan: List[float] = []
    remaining = target
    for duration in reversed(durations):
        while duration <= remaining and best[remaining - duration] < _UNREACHABLE:
            plan.append(duration / 10)
            remaining -= duration
    return plan


def fullest_booking(
    experiences: Sequence[float], total_hours: float
) -> Tuple[float, int]:
    """Return (hours, count) for the largest reachable total up to total_hours.

    count is the fewest bookings that reach that total.
    """
    durations, target = _normalize(experiences, total_hours)
    best = _fewest_table(durations, target)
    for total in range(target, -1, -1):
        if best[total] < _UNREACHABLE:
            return total / 10, best[total]
    return 0.0, 0


def fewest_experiences_long_total(
    experiences: Sequence[float], total_hours: float
) -> int:
    """Return the same value as fewest_experiences, for very large totals.

    By a pigeonhole argument on remainders, a smallest plan holds only a limited
    amount of time outside the longest experience. The rest of the layover must
    be copies of the longest one, so they are counted directly and the table
    covers only what is left.
    """
    durations, target = _normalize(experiences, total_hours)
    if not durations:
        return 0
    longest = durations[-1]
    second = durations[-2] if len(durations) > 1 else 0
    others_limit = longest * (second - 1)
    forced = 0
    if target > others_limit:
        needed = (target - others_limit + longest - 1) // longest
        forced = min(needed, target // longest)
    rest = target - forced * longest
    best = _fewest_table(durations, rest)
    return forced + best[rest] if best[rest] < _UNREACHABLE else 0
