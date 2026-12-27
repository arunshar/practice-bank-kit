"""Weekly deployment window scheduler.

Rows are parsed into a weekly calendar, laid out on one timeline of minutes from Monday 00:00
UTC, and combined with small set operations on half-open [start, end) intervals.
"""
from __future__ import annotations

import re
from typing import Iterable, Sequence

WEEK = 10080  # minutes in one week

Interval = tuple[int, int]

# int() alone would also accept "1_000" and non-ASCII digits, so check the text first.
_INTEGER = re.compile(r"[+-]?[0-9]+")


# --------------------------------------------------------------------------- parsing

def _to_int(text: str) -> int:
    text = text.strip()
    if not _INTEGER.fullmatch(text):
        raise ValueError(f"not an integer: {text!r}")
    return int(text)


def _fields(row: str, count: int) -> list[str]:
    fields = [field.strip() for field in row.split(",")]
    if len(fields) != count:
        raise ValueError(f"expected {count} fields in {row!r}")
    return fields


def _weekly_rows(rows: Iterable[str], with_offset: bool) -> dict[str, list[Interval]]:
    """Group rows by type as (start, end) with 0 <= start < WEEK and end - start <= WEEK.

    Only the start is reduced modulo the week. The end is start + length, so an interval that
    crosses the week boundary stays in one piece.
    """
    groups: dict[str, list[Interval]] = {"allowed": [], "freeze": []}
    for row in rows:
        fields = _fields(row, 4 if with_offset else 3)
        start, end, kind = _to_int(fields[0]), _to_int(fields[1]), fields[2]
        if not (0 <= start <= WEEK and 0 <= end <= WEEK):
            raise ValueError(f"endpoint outside 0..{WEEK} in {row!r}")
        if kind not in groups:
            raise ValueError(f"unknown type in {row!r}")
        length = end - start
        if length < 0:  # the row runs past Sunday midnight
            length += WEEK
        offset = _to_int(fields[3]) if with_offset else 0
        utc_start = (start - offset) % WEEK  # UTC = local - offset
        groups[kind].append((utc_start, utc_start + length))
    return groups


def _deployable(groups: dict[str, list[Interval]], weeks: Iterable[int]) -> list[Interval]:
    """Lay the weekly rows out over the given week numbers, then take allowed minus freeze."""
    weeks = list(weeks)

    def unroll(rows: list[Interval]) -> list[Interval]:
        return [(s + w * WEEK, e + w * WEEK) for w in weeks for s, e in rows]

    return subtract_intervals(unroll(groups["allowed"]), unroll(groups["freeze"]))


def _header(rows: Sequence[str]) -> tuple[int, int, int, int]:
    if not rows:
        raise ValueError("the settings row is missing")
    now, lead, minimum, k = (_to_int(field) for field in _fields(rows[0], 4))
    if not 0 <= now < WEEK:
        raise ValueError("utc_now must be a minute of the week")
    if lead < 0 or k < 0:
        raise ValueError("lead time and k must not be negative")
    if not 1 <= minimum <= WEEK:
        raise ValueError(f"the minimum length must be in 1..{WEEK}")
    return now, lead, minimum, k


# --------------------------------------------------------------------------- main API

def deployable_intervals(rows: Sequence[str]) -> list[list[int]]:
    """Part 1: return the continuous deployable intervals of the week, sorted by start."""
    groups = _weekly_rows(rows, with_offset=False)
    # The previous week supplies the Monday part of rows that wrap past Sunday midnight.
    stretches = _deployable(groups, range(-1, 1))
    return [[start, end] for start, end in intersect_intervals(stretches, [(0, WEEK)])]


def _cut(start: int, end: int, length: int, room: int) -> list[list[int]]:
    """Cut [start, end) into at most `room` back-to-back windows of the given length."""
    count = min(room, max(0, end - start) // length)
    return [[start + i * length, start + (i + 1) * length] for i in range(count)]


def next_deployment_windows(rows: Sequence[str], search_weeks: int = 1) -> list[list[int]]:
    """Part 2: return the first k windows of the minimum length, sorted by UTC start.

    Minutes count from the Monday 00:00 UTC that opens the week of utc_now. A window starts in
    [earliest, earliest + search_weeks * WEEK), where earliest = utc_now + lead time.
    """
    if search_weeks < 1:
        raise ValueError("search_weeks must be at least 1")
    now, lead, minimum, k = _header(rows)
    groups = _weekly_rows(rows[1:], with_offset=True)
    # Work relative to the week that contains the earliest start, then shift the results back.
    skipped_weeks, earliest = divmod(now + lead, WEEK)
    shift = skipped_weeks * WEEK
    last_start = earliest + search_weeks * WEEK
    # Cover the previous week, the current week and every week of the search.
    stretches = _deployable(groups, range(-1, search_weeks + 1))

    windows: list[list[int]] = []
    for start, end in stretches:
        if len(windows) == k or start >= last_start:
            break
        for left, right in _cut(max(start, earliest), end, minimum, k - len(windows)):
            if left >= last_start:
                break
            windows.append([left + shift, right + shift])
    return windows


def solve(part: str, input_csv: Sequence[str]) -> list[list[int]]:
    """Dispatch to Part 1 or Part 2. Any other part raises ValueError."""
    if part == "part1":
        return deployable_intervals(input_csv)
    if part == "part2":
        return next_deployment_windows(input_csv)
    raise ValueError(f"unknown part: {part!r}")


# --------------------------------------------------------------------------- variants

def next_windows_within_week(rows: Sequence[str]) -> list[list[int]]:
    """Part 2 without crossing the week boundary: everything past WEEK is cut off."""
    now, lead, minimum, k = _header(rows)
    groups = _weekly_rows(rows[1:], with_offset=True)
    earliest = now + lead
    if earliest >= WEEK:
        return []
    windows: list[list[int]] = []
    stretches = _deployable(groups, range(-1, 1))
    for start, end in intersect_intervals(stretches, [(earliest, WEEK)]):
        windows.extend(_cut(start, end, minimum, k - len(windows)))
    return windows


def to_week_coordinates(windows: Iterable[Sequence[int]]) -> list[list[int]]:
    """Move every start into 0..WEEK-1 and keep each window's length."""
    return [[start % WEEK, start % WEEK + (end - start)] for start, end in windows]


# --------------------------------------------------------------------------- interval helpers

def union_intervals(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    """Merge overlapping and touching intervals, drop empty ones, and return them sorted."""
    merged: list[Interval] = []
    for start, end in sorted((s, e) for s, e in intervals):
        if start > end:
            raise ValueError(f"start {start} is after end {end}")
        if start == end:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def subtract_intervals(
    base: Iterable[Sequence[int]], removed: Iterable[Sequence[int]]
) -> list[Interval]:
    """Return the sorted intervals that cover the minutes in base and not in removed."""
    holes = union_intervals(removed)
    result: list[Interval] = []
    for start, end in union_intervals(base):
        cursor = start
        for hole_start, hole_end in holes:
            if hole_end <= cursor:
                continue
            if hole_start >= end:
                break
            if cursor < hole_start:
                result.append((cursor, hole_start))
            cursor = hole_end
        if cursor < end:
            result.append((cursor, end))
    return result


def intersect_intervals(
    left: Iterable[Sequence[int]], right: Iterable[Sequence[int]]
) -> list[Interval]:
    """Return the sorted intervals that cover the minutes found in both inputs."""
    a, b = union_intervals(left), union_intervals(right)
    result: list[Interval] = []
    i = j = 0
    while i < len(a) and j < len(b):
        start, end = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if start < end:
            result.append((start, end))
        if a[i][1] <= b[j][1]:
            i += 1
        else:
            j += 1
    return result
