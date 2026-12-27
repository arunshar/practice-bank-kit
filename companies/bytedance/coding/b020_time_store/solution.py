"""b020: a key-value store that answers "what was the value of this key at this time?".

TimeMap             the base problem: write times rise strictly for each key
OutOfOrderTimeMap   writes may arrive in any time order, and an equal time overwrites
HistoryTimeMap      adds deletes, a history range and retention to TimeMap

Rules shared by every class (question.md lists all of them):
- A read at time t returns the write with the largest time <= t.
- get returns "" when there is no such write. find returns None, so a stored "" stays visible.
- Times are integers of any sign. Anything else, including bool, raises ValueError.
"""
from __future__ import annotations

from typing import Optional, Sequence


def count_at_or_before(times: Sequence[int], timestamp: int) -> int:
    """Return how many entries of the ascending list `times` are <= timestamp.

    This is bisect.bisect_right, written out because an interviewer may ask for it.
    Invariant: every entry before `low` is <= timestamp, and every entry from `high` on is later.
    """
    low, high = 0, len(times)
    while low < high:
        middle = (low + high) // 2
        if times[middle] <= timestamp:
            low = middle + 1
        else:
            high = middle
    return low


def _check_time(timestamp: int) -> None:
    # bool is a subclass of int in Python, so it needs its own test.
    if isinstance(timestamp, bool) or not isinstance(timestamp, int):
        raise ValueError("a timestamp must be an integer")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("a value must be a string")


class TimeMap:
    """Base problem. set is O(1) amortized, and get is O(log m) for a key with m versions."""

    def __init__(self) -> None:
        # Two parallel lists per key. The binary search touches only the times.
        self._times: dict[str, list[int]] = {}
        self._values: dict[str, list[Optional[str]]] = {}

    def __contains__(self, key: str) -> bool:
        """Return True when the key holds at least one stored version."""
        return key in self._times

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Store a value. The time must be later than every stored time of the same key."""
        _check_time(timestamp)
        _check_value(value)
        self._append(key, value, timestamp)

    def find(self, key: str, timestamp: int) -> Optional[str]:
        """Return the value as of the given time, or None when there is none."""
        _check_time(timestamp)
        times = self._times.get(key)  # .get does not create an entry for an unknown key
        if times is None:
            return None
        count = count_at_or_before(times, timestamp)
        if count == 0:  # without this test, index -1 would return the newest value
            return None
        return self._values[key][count - 1]

    def get(self, key: str, timestamp: int) -> str:
        """Return the value as of the given time, or "" when there is none."""
        value = self.find(key, timestamp)
        return "" if value is None else value

    def _append(self, key: str, value: Optional[str], timestamp: int) -> None:
        times = self._times.get(key)
        if times is None:
            self._times[key] = [timestamp]
            self._values[key] = [value]
            return
        if timestamp <= times[-1]:
            raise ValueError("write times for one key must rise strictly")
        times.append(timestamp)
        self._values[key].append(value)


class OutOfOrderTimeMap(TimeMap):
    """Accept writes in any time order. A second write at the same time replaces the first.

    set costs O(log m) to find the place, plus O(m) to shift the later entries.
    A write at the end shifts nothing.
    """

    def set(self, key: str, value: str, timestamp: int) -> None:
        _check_time(timestamp)
        _check_value(value)
        times = self._times.setdefault(key, [])
        values = self._values.setdefault(key, [])
        place = count_at_or_before(times, timestamp)
        if place and times[place - 1] == timestamp:
            values[place - 1] = value
        else:
            times.insert(place, timestamp)
            values.insert(place, value)


class HistoryTimeMap(TimeMap):
    """TimeMap with deletes, a history range and retention. Write times still rise strictly."""

    def __init__(self) -> None:
        super().__init__()
        # After prune(key, cutoff), reads of that key before the cutoff can no longer be answered.
        self._floor: dict[str, int] = {}

    def delete(self, key: str, timestamp: int) -> bool:
        """Mark the key as absent from this time on. Return False for a key with no versions."""
        _check_time(timestamp)
        if key not in self._times:
            return False
        self._append(key, None, timestamp)  # None is the delete marker
        return True

    def find(self, key: str, timestamp: int) -> Optional[str]:
        _check_time(timestamp)
        self._check_floor(key, timestamp)
        return super().find(key, timestamp)

    def history(self, key: str, start: int, end: int) -> list[tuple[int, Optional[str]]]:
        """Return the writes with start <= time <= end, oldest first. A delete shows as None."""
        _check_time(start)
        _check_time(end)
        if start > end:
            raise ValueError("start must not be after end")
        self._check_floor(key, start)
        times = self._times.get(key, [])
        # Times are integers, so "before start" means "at or before start - 1".
        first = count_at_or_before(times, start - 1)
        last = count_at_or_before(times, end)
        return list(zip(times[first:last], self._values.get(key, [])[first:last]))

    def prune(self, key: str, cutoff: int) -> int:
        """Drop the versions that no read at time >= cutoff can need. Return how many went.

        The newest version at or before the cutoff stays, because it is still the answer
        for a read exactly at the cutoff.
        """
        _check_time(cutoff)
        times = self._times.get(key)
        if times is None:
            return 0
        self._floor[key] = max(cutoff, self._floor.get(key, cutoff))
        removed = max(0, count_at_or_before(times, cutoff) - 1)
        del times[:removed]
        del self._values[key][:removed]
        return removed

    def _check_floor(self, key: str, timestamp: int) -> None:
        floor = self._floor.get(key)
        if floor is not None and timestamp < floor:
            raise ValueError("this part of the history was pruned")
