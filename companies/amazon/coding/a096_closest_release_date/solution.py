"""a096: find the version whose release date is closest to a target date.

Dates are "YYYY-MM-DD" strings. Distance is the absolute number of calendar
days. On a tie, the earlier date is returned.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from datetime import date
from typing import Iterable, Sequence

_ASCII_DIGITS = frozenset("0123456789")


def _day_number(text: str) -> int:
    """Turn a strict YYYY-MM-DD string into a count of days."""
    # date.fromisoformat accepts other ISO forms in newer Python versions, and
    # int() accepts non-ASCII digits, so the shape is checked here first.
    if not isinstance(text, str) or len(text) != 10 or text[4] != "-" or text[7] != "-":
        raise ValueError(f"expected YYYY-MM-DD, got {text!r}")
    year, month, day = text[:4], text[5:7], text[8:]
    if not all(char in _ASCII_DIGITS for char in year + month + day):
        raise ValueError(f"expected YYYY-MM-DD, got {text!r}")
    # date() raises ValueError for a day that does not exist, such as 02-30.
    return date(int(year), int(month), int(day)).toordinal()


def _to_text(day_number: int) -> str:
    return date.fromordinal(day_number).isoformat()


def _closest_day(target_day: int, days: Sequence[int]) -> int:
    """Return the closest value in a non-empty ascending list of day numbers."""
    right = bisect_left(days, target_day)  # first day at or after the target
    if right == 0:
        return days[0]
    if right == len(days):
        return days[-1]
    before, after = days[right - 1], days[right]
    # "<=" sends a tie to the earlier date.
    return before if target_day - before <= after - target_day else after


def closest_version(target: str, versions: Sequence[str]) -> str:
    """Return the date in versions that is closest to target, in calendar days.

    The versions may be in any order. On a tie, return the earlier date.
    Raise ValueError for an empty list or a malformed date.
    """
    if not versions:
        raise ValueError("versions must not be empty")
    target_day = _day_number(target)
    best_key: tuple[int, int] | None = None
    best_version = ""
    for version in versions:
        day = _day_number(version)
        key = (abs(day - target_day), day)  # distance first, then earlier date
        if best_key is None or key < best_key:
            best_key, best_version = key, version
    return best_version


def closest_version_in_order(target: str, versions: Sequence[str]) -> str:
    """Return the date in versions that is closest to target, in calendar days.

    The caller promises that versions is in ascending order. On a tie, return
    the earlier date. Raise ValueError for an empty list, a malformed target,
    or a malformed version that the function reads.
    """
    if not versions:
        raise ValueError("versions must not be empty")
    target_day = _day_number(target)
    # Find the first index whose date is at or after the target. Only the
    # dates that are probed get parsed, so the list is never fully scanned.
    low, high = 0, len(versions)
    while low < high:
        middle = (low + high) // 2
        if _day_number(versions[middle]) < target_day:
            low = middle + 1
        else:
            high = middle
    if low == 0:
        return versions[0]
    if low == len(versions):
        return versions[-1]
    before_gap = target_day - _day_number(versions[low - 1])
    after_gap = _day_number(versions[low]) - target_day
    return versions[low - 1] if before_gap <= after_gap else versions[low]


def closest_versions(targets: Sequence[str], versions: Sequence[str]) -> list[str]:
    """Return the closest version for each target, in the order of targets.

    The versions may be in any order. On a tie, return the earlier date.
    Raise ValueError for an empty versions list or a malformed date.
    """
    if not versions:
        raise ValueError("versions must not be empty")
    days = sorted(_day_number(version) for version in versions)
    return [_to_text(_closest_day(_day_number(target), days)) for target in targets]


class VersionCatalog:
    """A set of release dates that can grow between lookups."""

    def __init__(self, versions: Iterable[str] = ()) -> None:
        """Start with the given release dates, in any order.

        Raise ValueError for a malformed date.
        """
        self._days = sorted({_day_number(version) for version in versions})

    def add(self, version: str) -> None:
        """Record a release date. A date that is already present changes nothing.

        Raise ValueError for a malformed date.
        """
        day = _day_number(version)
        index = bisect_left(self._days, day)
        if index == len(self._days) or self._days[index] != day:
            self._days.insert(index, day)

    def closest(self, target: str) -> str:
        """Return the release date closest to target, and the earlier on a tie.

        Raise ValueError for a malformed target or an empty catalog.
        """
        target_day = _day_number(target)
        if not self._days:
            raise ValueError("the catalog has no versions")
        return _to_text(_closest_day(target_day, self._days))

    def latest_on_or_before(self, target: str) -> str | None:
        """Return the latest release date that is not after target.

        Return None when there is no such date. Raise ValueError for a
        malformed target.
        """
        index = bisect_right(self._days, _day_number(target))
        return _to_text(self._days[index - 1]) if index else None
