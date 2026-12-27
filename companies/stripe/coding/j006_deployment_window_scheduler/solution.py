"""j006: Weekly deployment window scheduler (reference solution).

Time is counted in minutes from Monday 00:00, and all intervals are half open [start, end).
"""
# Plan: parse once, build one weekly calendar, then use three small interval helpers.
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


# --------------------------------------------------------------------------- the two parts

def deployable_intervals(rows: Sequence[str]) -> list[list[int]]:
    """Part 1: return every continuous deployable interval as [start, end], sorted by start.

    Each row is "start,end,type". Results lie inside 0..WEEK. Bad rows raise ValueError.
    """
    groups = _weekly_rows(rows, with_offset=False)
    # Week -1 supplies the Monday part of a row that runs past Sunday midnight.
    stretches = _deployable(groups, range(-1, 1))
    return [[s, e] for s, e in intersect_intervals(stretches, [(0, WEEK)])]


def next_deployment_windows(rows: Sequence[str], search_weeks: int = 1) -> list[list[int]]:
    """Part 2: return the first k windows of exactly the minimum length, sorted by start.

    rows[0] is "utc_now,lead_time_minutes,min_continuous_minutes,k" and the other rows are
    "start,end,type,timezone_offset_minutes". Minutes count from the Monday 00:00 UTC that
    opens the week of utc_now, so a value can exceed WEEK. With earliest = utc_now + lead time,
    a window starts at earliest or later and before earliest + search_weeks * WEEK. Its end may
    lie later. Bad input raises ValueError.
    """
    if search_weeks < 1:
        raise ValueError("search_weeks must be at least 1")
    now, lead, minimum, k = _header(rows)
    groups = _weekly_rows(rows[1:], with_offset=True)
    # Search from inside week 0 and shift back at the end, so a huge lead time costs nothing.
    skipped_weeks, earliest = divmod(now + lead, WEEK)
    shift = skipped_weeks * WEEK
    last_start = earliest + search_weeks * WEEK  # exclusive
    # A window ends before (search_weeks + 2) * WEEK, because minimum <= WEEK.
    stretches = _deployable(groups, range(-1, search_weeks + 2))

    result: list[list[int]] = []
    for start, end in stretches:
        cursor = max(start, earliest)
        while len(result) < k and cursor < last_start and cursor + minimum <= end:
            result.append([cursor + shift, cursor + minimum + shift])
            cursor += minimum
    return result


def solve(part: str, input_csv: Sequence[str]) -> list[list[int]]:
    """Return the answer for part "part1" or "part2". Any other part raises ValueError."""
    if part == "part1":
        return deployable_intervals(input_csv)
    if part == "part2":
        return next_deployment_windows(input_csv)
    raise ValueError(f"unknown part: {part!r}")


# --------------------------------------------------------------------------- variants

def next_windows_within_week(rows: Sequence[str]) -> list[list[int]]:
    """Minority version of Part 2: no window passes WEEK, and the length rule is strict.

    The rows match next_deployment_windows. Each deployable stretch is cut to the minutes from
    utc_now + lead time up to WEEK. A cut stretch counts only when it is strictly longer than
    the minimum. It then gives back-to-back windows of exactly the minimum length. Return the
    first k windows, sorted by start.
    """
    now, lead, minimum, k = _header(rows)
    groups = _weekly_rows(rows[1:], with_offset=True)
    earliest = now + lead
    if earliest >= WEEK:
        return []
    result: list[list[int]] = []
    for start, end in intersect_intervals(_deployable(groups, range(-1, 1)), [(earliest, WEEK)]):
        if end - start <= minimum:
            continue
        cursor = start
        while len(result) < k and cursor + minimum <= end:
            result.append([cursor, cursor + minimum])
            cursor += minimum
    return result


def to_week_coordinates(windows: Iterable[Sequence[int]]) -> list[list[int]]:
    """Return the windows in the same order with each start moved into 0..WEEK-1.

    Every window keeps its length, so an end can be larger than WEEK.
    """
    return [[start % WEEK, start % WEEK + (end - start)] for start, end in windows]


# --------------------------------------------------------------------------- interval helpers

def union_intervals(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    """Return the sorted intervals that cover exactly the minutes covered by the input.

    The input may be unsorted and may overlap. Results neither overlap nor touch, and empty
    intervals disappear. Raise ValueError when a start is after its end.
    """
    result: list[Interval] = []
    for start, end in sorted((s, e) for s, e in intervals):
        if start > end:
            raise ValueError(f"start {start} is after end {end}")
        if start == end:
            continue
        if result and start <= result[-1][1]:  # <= also joins touching intervals
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return result


def subtract_intervals(
    base: Iterable[Sequence[int]], removed: Iterable[Sequence[int]]
) -> list[Interval]:
    """Return the sorted intervals that cover the minutes in base and not in removed.

    Both inputs follow the rules of union_intervals, and so does the result.
    """
    holes = union_intervals(removed)
    result: list[Interval] = []
    first = 0  # first hole that can still matter
    for start, end in union_intervals(base):
        while first < len(holes) and holes[first][1] <= start:
            first += 1
        cursor = start
        i = first
        while i < len(holes) and holes[i][0] < end:
            if cursor < holes[i][0]:
                result.append((cursor, holes[i][0]))
            cursor = holes[i][1]
            i += 1
        if cursor < end:
            result.append((cursor, end))
        # The last hole may reach into the next base interval, so keep it.
        first = max(first, i - 1)
    return result


def intersect_intervals(
    left: Iterable[Sequence[int]], right: Iterable[Sequence[int]]
) -> list[Interval]:
    """Return the sorted intervals that cover the minutes found in both inputs.

    Both inputs follow the rules of union_intervals, and so does the result.
    """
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
