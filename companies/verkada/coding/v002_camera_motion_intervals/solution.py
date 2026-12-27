"""v002: camera motion intervals."""

from __future__ import annotations

import heapq
import math
from typing import List, Optional, Sequence, Tuple

Reading = Sequence[float]  # (timestamp, intensity)
Interval = List[float]  # [start, end], both ends included


def _check_number(value: float, name: str) -> None:
    # bool is a subclass of int, and NaN would fail every comparison without any error.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")


def _check_threshold(threshold: float) -> None:
    _check_number(threshold, "threshold")
    if not 0 <= threshold <= 1:
        raise ValueError(f"threshold must be between 0 and 1, got {threshold!r}")


def _check_reading(timestamp: float, intensity: float, previous: Optional[float]) -> None:
    _check_number(timestamp, "timestamp")
    _check_number(intensity, "intensity")
    if previous is not None and timestamp <= previous:
        raise ValueError(f"timestamp {timestamp} does not come after {previous}")


def _qualifies(intensity: float, threshold: float, strict: bool) -> bool:
    return intensity > threshold if strict else intensity >= threshold


def motion_intervals(
    readings: Sequence[Reading], threshold: float, strict: bool = False
) -> List[Interval]:
    """Return [start, end] for each run of consecutive qualifying readings.

    A reading qualifies when its intensity is at or above the threshold, or strictly
    above it when strict is True. Both ends are timestamps of qualifying readings.
    Raise ValueError for bad numbers or timestamps that do not strictly increase.
    """
    _check_threshold(threshold)
    result: List[Interval] = []
    previous: Optional[float] = None
    start: Optional[float] = None  # None means that no run is open.
    last = 0.0  # The latest qualifying timestamp of the open run.
    for timestamp, intensity in readings:
        _check_reading(timestamp, intensity, previous)
        previous = timestamp
        if _qualifies(intensity, threshold, strict):
            if start is None:  # Timestamp 0 is valid, so do not test truthiness.
                start = timestamp
            last = timestamp
        elif start is not None:
            result.append([start, last])
            start = None
    if start is not None:  # The input ended inside a run.
        result.append([start, last])
    return result


def _check_intervals(intervals: Sequence[Sequence[float]]) -> None:
    previous_end: Optional[float] = None
    for start, end in intervals:
        _check_number(start, "start")
        _check_number(end, "end")
        if start > end or (previous_end is not None and start <= previous_end):
            raise ValueError(f"interval [{start}, {end}] is backwards, unsorted or overlapping")
        previous_end = end


def overlap_of_intervals(
    first: Sequence[Sequence[float]], second: Sequence[Sequence[float]]
) -> List[Interval]:
    """Return the time that lies in both lists of closed intervals.

    Each list must be sorted, with every start later than the previous end.
    Raise ValueError otherwise.
    """
    _check_intervals(first)
    _check_intervals(second)
    result: List[Interval] = []
    i = j = 0
    while i < len(first) and j < len(second):
        start = max(first[i][0], second[j][0])
        end = min(first[i][1], second[j][1])
        if start <= end:  # Closed ends, so one shared instant counts.
            result.append([start, end])
        # The interval that ends first cannot overlap anything later in the other list.
        first_end, second_end = first[i][1], second[j][1]
        if first_end <= second_end:
            i += 1
        if second_end <= first_end:
            j += 1
    return result


def common_motion_intervals(
    streams: Sequence[Sequence[Reading]], threshold: float, strict: bool = False
) -> List[Interval]:
    """Return the intervals during which every camera qualifies at the same time.

    streams holds one list of readings per camera. No cameras gives an empty list.
    """
    _check_threshold(threshold)
    # Every camera is read and checked before any early exit.
    per_camera = [motion_intervals(stream, threshold, strict) for stream in streams]
    if not per_camera:
        return []
    result = per_camera[0]
    for intervals in per_camera[1:]:
        if not result:
            break
        result = overlap_of_intervals(result, intervals)
    return result


def common_motion_intervals_many_cameras(
    streams: Sequence[Sequence[Reading]], threshold: float, strict: bool = False
) -> List[Interval]:
    """Return the same answer as common_motion_intervals, for a large number of cameras."""
    _check_threshold(threshold)
    per_camera = [motion_intervals(stream, threshold, strict) for stream in streams]
    if not per_camera or not all(per_camera):
        return []
    # One current interval per camera. The heap orders the cameras by current end.
    heap: List[Tuple[float, int, int]] = [
        (intervals[0][1], camera, 0) for camera, intervals in enumerate(per_camera)
    ]
    heapq.heapify(heap)
    latest_start = max(intervals[0][0] for intervals in per_camera)
    result: List[Interval] = []
    while True:
        earliest_end, camera, index = heap[0]
        if latest_start <= earliest_end:
            result.append([latest_start, earliest_end])
        index += 1
        if index == len(per_camera[camera]):
            return result  # This camera never qualifies again.
        start, end = per_camera[camera][index]
        latest_start = max(latest_start, start)
        heapq.heapreplace(heap, (end, camera, index))


class MotionTracker:
    """Reports the motion intervals of one camera while its readings arrive."""

    def __init__(self, threshold: float, strict: bool = False) -> None:
        """Set the threshold and the comparison rule. Raise ValueError for a bad threshold."""
        _check_threshold(threshold)
        self._threshold = threshold
        self._strict = strict
        self._previous: Optional[float] = None
        self._open: Optional[Interval] = None

    def add(self, timestamp: float, intensity: float) -> Optional[Interval]:
        """Take the next reading. Return the [start, end] that it completes, or None.

        Raise ValueError for bad numbers or a timestamp that does not strictly increase.
        A rejected reading changes nothing.
        """
        _check_reading(timestamp, intensity, self._previous)
        self._previous = timestamp
        if not _qualifies(intensity, self._threshold, self._strict):
            return self.finish()
        if self._open is None:
            self._open = [timestamp, timestamp]
        else:
            self._open[1] = timestamp
        return None

    def finish(self) -> Optional[Interval]:
        """Close and return the run that is still open, or None when no run is open."""
        done, self._open = self._open, None
        return done
