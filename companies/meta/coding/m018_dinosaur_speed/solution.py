"""Dinosaur speed from two sensor lines (m018)."""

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
    """Return (first time, second time, speed) for each matched dinosaur.

    Crossings of line1 choose in time order. Each one takes the unused crossing
    of line2 with the smallest gap in [min_dt, max_dt], if there is one.
    The result follows the order of line1. Invalid input raises ValueError.
    """
    _check_settings(distance, min_dt, max_dt)
    _check_times(line1, "line1")
    _check_times(line2, "line2")

    matches: list[Match] = []
    j = 0  # Every line2 crossing before j is used or too early for good.
    for start in line1:
        # Too early for this start means too early for every later start.
        while j < len(line2) and line2[j] - start < min_dt:
            j += 1
        if j == len(line2):
            break
        gap = line2[j] - start
        if gap <= max_dt:
            matches.append((start, line2[j], distance / gap))
            j += 1
        # Otherwise this start has no partner, and line2[j] stays available.
    return matches


def dinosaur_speeds_few_starts(
    line1: Sequence[float],
    line2: Sequence[float],
    distance: float,
    min_dt: float,
    max_dt: float,
) -> list[Match]:
    """Return the same result as dinosaur_speeds for a very long line2.

    Only a small part of line2 may be read. Its order and values are trusted
    and not checked. Every other invalid input raises ValueError.
    """
    _check_settings(distance, min_dt, max_dt)
    _check_times(line1, "line1")

    matches: list[Match] = []
    j = 0
    for start in line1:
        # Find the first crossing at or after position j whose gap is >= min_dt.
        # The key compares gaps, so rounding matches dinosaur_speeds exactly.
        j = bisect_left(line2, min_dt, lo=j, key=lambda end: end - start)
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

    At each step, the pair of unused crossings with the smallest gap in
    [min_dt, max_dt] is matched, until no allowed pair is left. The result is
    sorted by first time and then by second time.
    Invalid input raises ValueError.
    """
    _check_settings(distance, min_dt, max_dt)
    _check_times(line1, "line1")
    _check_times(line2, "line2")

    matches: list[Match] = []
    waiting: list[float] = []  # Unmatched starts, with the latest on top.
    i = 0
    for end in line2:
        # A start joins once it is at least min_dt older than this end.
        while i < len(line1) and end - line1[i] >= min_dt:
            waiting.append(line1[i])
            i += 1
        # The top has the smallest gap. If it is too old, all the rest are too.
        if waiting and end - waiting[-1] <= max_dt:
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
    """Return the dinosaur_speeds matches whose speed is above threshold.

    A speed equal to the threshold is left out. Matching happens before the
    filter. Invalid input, including a negative threshold, raises ValueError.
    """
    _check_number(threshold, "threshold")
    if threshold < 0:
        raise ValueError("threshold must be zero or more")
    return [
        (start, end, speed)
        for start, end, speed in dinosaur_speeds(
            line1, line2, distance, min_dt, max_dt
        )
        # Multiplying keeps whole-number comparisons exact.
        if distance > threshold * (end - start)
    ]


def pairs_faster_than_mph(
    line1: Sequence[float],
    line2: Sequence[float],
    distance_feet: float,
    min_dt: float,
    max_dt: float,
    mph: float,
) -> list[Match]:
    """Return the matches that move faster than mph, with speeds in mph.

    Times are in seconds and the distance is in feet. A speed equal to mph is
    left out. Matching is the same as in dinosaur_speeds and happens before the
    filter. Invalid input, including a negative mph, raises ValueError.
    """
    _check_number(mph, "mph")
    if mph < 0:
        raise ValueError("mph must be zero or more")
    result: list[Match] = []
    for start, end, _ in dinosaur_speeds(
        line1, line2, distance_feet, min_dt, max_dt
    ):
        scaled_distance = distance_feet * SECONDS_PER_HOUR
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
