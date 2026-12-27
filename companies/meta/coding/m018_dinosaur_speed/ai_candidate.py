"""Dinosaur speeds from the crossing times of two parallel sensor lines (m018).

The main matcher walks both sorted lines with two pointers. The other functions
cover a very long second line, closest-first pairing and speed filters.
"""

from __future__ import annotations

import math
from bisect import bisect_left
from typing import Sequence

# One matched dinosaur: (time at line 1, time at line 2, speed).
Match = tuple[float, float, float]

FEET_PER_MILE = 5280
SECONDS_PER_HOUR = 3600


def dinosaur_speeds(
    line1: Sequence[float],
    line2: Sequence[float],
    distance: float,
    min_dt: float,
    max_dt: float,
) -> list[Match]:
    """Match each start to its closest unused end and return the speeds.

    Starts choose in time order, and both window limits are included.
    Runs in O(n + m) time. Invalid input raises ValueError.
    """
    _check_settings(distance, min_dt, max_dt)
    _check_times(line1, "line1")
    _check_times(line2, "line2")

    matches: list[Match] = []
    j = 0
    for start in line1:
        while j < len(line2) and line2[j] - start < min_dt:
            j += 1
        if j == len(line2):
            break
        gap = line2[j] - start
        if gap <= max_dt:
            matches.append((start, line2[j], distance / gap))
            j += 1
    return matches


def dinosaur_speeds_few_starts(
    line1: Sequence[float],
    line2: Sequence[float],
    distance: float,
    min_dt: float,
    max_dt: float,
) -> list[Match]:
    """Return the dinosaur_speeds result while reading little of line2.

    Each start runs one binary search, so the time is O(n log m).
    The order and the values of line2 are trusted. Every other invalid input
    raises ValueError.
    """
    _check_settings(distance, min_dt, max_dt)
    _check_times(line1, "line1")

    matches: list[Match] = []
    j = 0
    for start in line1:
        j = bisect_left(line2, start + min_dt, lo=j)
        if j == len(line2):
            break
        end = line2[j]
        gap = end - start
        if gap <= max_dt:
            matches.append((start, end, distance / gap))
            j += 1
    return matches


def dinosaur_speeds_closest_first(
    line1: Sequence[float],
    line2: Sequence[float],
    distance: float,
    min_dt: float,
    max_dt: float,
) -> list[Match]:
    """Return the matches made by repeatedly taking the smallest allowed gap.

    Unmatched starts wait on a stack, and each end takes the latest one that
    fits the window. The scan is O(n + m), and the matches are then sorted by
    first time and second time. Invalid input raises ValueError.
    """
    _check_settings(distance, min_dt, max_dt)
    _check_times(line1, "line1")
    _check_times(line2, "line2")

    matches: list[Match] = []
    waiting: list[float] = []
    i = 0
    for end in line2:
        while i < len(line1) and end - line1[i] >= min_dt:
            waiting.append(line1[i])
            i += 1
        # Drop the starts that are too old for this end and all later ends.
        waiting = [start for start in waiting if end - start <= max_dt]
        if waiting:
            start = waiting.pop()
            matches.append((start, end, distance / (end - start)))
    matches.sort()
    return matches


def pairs_faster_than(
    line1: Sequence[float],
    line2: Sequence[float],
    distance: float,
    min_dt: float,
    max_dt: float,
    threshold: float,
) -> list[Match]:
    """Return the dinosaur_speeds matches with a speed above threshold.

    The comparison is strict. Invalid input, including a negative threshold,
    raises ValueError.
    """
    _check_number(threshold, "threshold")
    if threshold < 0:
        raise ValueError("threshold must be zero or more")
    matches = dinosaur_speeds(line1, line2, distance, min_dt, max_dt)
    # Multiplying keeps whole-number comparisons exact.
    return [match for match in matches if distance > threshold * (match[1] - match[0])]


def pairs_faster_than_mph(
    line1: Sequence[float],
    line2: Sequence[float],
    distance_feet: float,
    min_dt: float,
    max_dt: float,
    mph: float,
) -> list[Match]:
    """Return the matches that move faster than mph, with speeds in mph.

    Times are in seconds and the distance is in feet. The comparison is strict.
    Invalid input, including a negative mph, raises ValueError.
    """
    _check_number(mph, "mph")
    if mph < 0:
        raise ValueError("mph must be zero or more")
    _check_settings(distance_feet, min_dt, max_dt)

    scaled_distance = distance_feet * SECONDS_PER_HOUR
    if mph > 0:
        # A dinosaur slower than mph needs more time than this to cross.
        max_dt = max(min_dt, min(max_dt, scaled_distance / (FEET_PER_MILE * mph)))

    result: list[Match] = []
    for start, end, _ in dinosaur_speeds(line1, line2, distance_feet, min_dt, max_dt):
        scaled_time = FEET_PER_MILE * (end - start)
        if scaled_distance > mph * scaled_time:
            result.append((start, end, scaled_distance / scaled_time))
    return result


def _check_number(value: float, name: str) -> None:
    """Raise ValueError unless value is an int or float that fits a finite float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be an int or a float")
    try:
        finite = math.isfinite(value)
    except OverflowError as error:  # An int beyond the float range.
        raise ValueError(f"{name} is too large") from error
    if not finite:
        raise ValueError(f"{name} must be finite")


def _check_settings(distance: float, min_dt: float, max_dt: float) -> None:
    _check_number(distance, "distance")
    _check_number(min_dt, "min_dt")
    _check_number(max_dt, "max_dt")
    if distance <= 0:
        raise ValueError("distance must be greater than zero")
    if min_dt <= 0:
        raise ValueError("min_dt must be greater than zero")
    if max_dt < min_dt:
        raise ValueError("max_dt must be at least min_dt")


def _check_times(times: Sequence[float], name: str) -> None:
    for index, value in enumerate(times):
        _check_number(value, f"{name}[{index}]")
        if index and value < times[index - 1]:
            raise ValueError(f"{name} must be sorted")
