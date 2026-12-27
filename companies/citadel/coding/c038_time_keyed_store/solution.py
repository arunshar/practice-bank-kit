"""c038: Key-value store that reads the past.

  TimeKeyedStore           base problem, plus variant 2 (history)
  AnyOrderTimeKeyedStore   variant 1, plus variant 2 (history)
  RetentionTimeKeyedStore  variants 3 and 4 (delete and discard_before)
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple


def _check_time(name: str, value: int) -> None:
    """Reject bools, non-integers and negative numbers."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0, not {value!r}")


def _check_text(name: str, value: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string, not {value!r}")


def _count_at_or_before(times: List[int], timestamp: int) -> int:
    """Count the entries of the sorted list that are <= timestamp.

    This equals bisect.bisect_right(times, timestamp). It is written out because
    an interviewer may ask for the search itself.
    Invariant: times[:low] are all <= timestamp and times[high:] are all > timestamp.
    """
    low, high = 0, len(times)
    while low < high:
        middle = (low + high) // 2
        if times[middle] <= timestamp:
            low = middle + 1
        else:
            high = middle
    return low


class _Track:
    """The records of one key: two parallel lists, sorted by strictly rising time.

    A value of None marks a deletion. Only RetentionTimeKeyedStore writes None.
    """

    __slots__ = ("times", "values")

    def __init__(self) -> None:
        self.times: List[int] = []
        self.values: List[Optional[str]] = []

    def put(self, timestamp: int, value: Optional[str]) -> None:
        """Insert the record, or replace the record that has the same time."""
        position = _count_at_or_before(self.times, timestamp)
        if position > 0 and self.times[position - 1] == timestamp:
            self.values[position - 1] = value
        else:
            # At the end of the list this is a plain append.
            self.times.insert(position, timestamp)
            self.values.insert(position, value)

    def value_at(self, timestamp: int) -> Optional[str]:
        """Return the value in force at the time, or None when there is none."""
        count = _count_at_or_before(self.times, timestamp)
        # Without this check, index -1 would silently return the newest value.
        return self.values[count - 1] if count > 0 else None


def _read_value(tracks: Dict[str, _Track], key: str, timestamp: int, default: str) -> str:
    """Check the input of a get call and answer it. Two store classes share this."""
    _check_text("key", key)
    _check_time("timestamp", timestamp)
    # dict.get does not create an entry, so reads of unknown keys use no memory.
    track = tracks.get(key)
    value = track.value_at(timestamp) if track is not None else None
    return default if value is None else value


def _read_range(tracks: Dict[str, _Track], key: str, start: int, end: int) -> List[Tuple[int, str]]:
    """Check the input of a history call and answer it. Two store classes share this."""
    _check_text("key", key)
    _check_time("start", start)
    _check_time("end", end)
    if start > end:
        raise ValueError("start must not be greater than end")
    track = tracks.get(key)
    if track is None:
        return []
    # Times are integers, so "before start" is the same as "at or before start - 1".
    first = _count_at_or_before(track.times, start - 1)
    stop = _count_at_or_before(track.times, end)
    return list(zip(track.times[first:stop], track.values[first:stop]))


class TimeKeyedStore:
    """A store for writes whose timestamps never go down for one key."""

    def __init__(self) -> None:
        self._tracks: Dict[str, _Track] = {}

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Save the value for the key at the timestamp.

        A second call with the same key and timestamp replaces the value. Raise
        ValueError, and change nothing, for bad input or for a timestamp below
        the last one saved for this key.
        """
        _check_text("key", key)
        _check_text("value", value)
        _check_time("timestamp", timestamp)
        track = self._tracks.get(key)
        if track is None:
            track = self._tracks[key] = _Track()
        elif timestamp < track.times[-1]:
            raise ValueError(f"timestamp {timestamp} is before {track.times[-1]}")
        if track.times and track.times[-1] == timestamp:
            track.values[-1] = value
        else:
            track.times.append(timestamp)
            track.values.append(value)

    def get(self, key: str, timestamp: int, default: str = "") -> str:
        """Return the newest value saved for the key at or before the timestamp.

        Return default when there is no such value. Raise ValueError for bad input.
        """
        return _read_value(self._tracks, key, timestamp, default)

    def history(self, key: str, start: int, end: int) -> List[Tuple[int, str]]:
        """Return the saved (timestamp, value) pairs with start <= timestamp <= end.

        The pairs are in order of time. An unknown key gives an empty list. Raise
        ValueError for bad input or when start is greater than end.
        """
        return _read_range(self._tracks, key, start, end)


class AnyOrderTimeKeyedStore:
    """A store for writes whose timestamps can arrive in any order."""

    def __init__(self) -> None:
        self._tracks: Dict[str, _Track] = {}

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Save the value for the key at the timestamp, in any order of time.

        A second call with the same key and timestamp replaces the value. Raise
        ValueError, and change nothing, for bad input.
        """
        _check_text("key", key)
        _check_text("value", value)
        _check_time("timestamp", timestamp)
        track = self._tracks.get(key)
        if track is None:
            track = self._tracks[key] = _Track()
        track.put(timestamp, value)

    def get(self, key: str, timestamp: int, default: str = "") -> str:
        """Return the newest value saved for the key at or before the timestamp.

        Return default when there is no such value. Raise ValueError for bad input.
        """
        return _read_value(self._tracks, key, timestamp, default)

    def history(self, key: str, start: int, end: int) -> List[Tuple[int, str]]:
        """Return the saved (timestamp, value) pairs with start <= timestamp <= end.

        The pairs are in order of time. An unknown key gives an empty list. Raise
        ValueError for bad input or when start is greater than end.
        """
        return _read_range(self._tracks, key, start, end)


class RetentionTimeKeyedStore:
    """A store with deletes and with a way to free old records.

    Timestamps of set and delete calls never go down for one key.
    """

    def __init__(self) -> None:
        self._tracks: Dict[str, _Track] = {}
        self._horizon = 0

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Save the value for the key at the timestamp.

        A later set or delete at the same key and timestamp replaces this one.
        Raise ValueError, and change nothing, for bad input, for a timestamp below
        the last one used for this key, or for one below the largest horizon.
        """
        _check_text("value", value)
        self._write(key, value, timestamp)

    def delete(self, key: str, timestamp: int) -> None:
        """Make the key have no value from the timestamp until a later set.

        Reads of earlier times are not affected, and an unknown key is allowed.
        The order, replacement and error rules are the same as for set.
        """
        self._write(key, None, timestamp)

    def get(self, key: str, timestamp: int, default: str = "") -> str:
        """Return the value of the key at the timestamp, or default if it has none.

        Raise ValueError for bad input or for a timestamp below the largest horizon.
        """
        _check_text("key", key)
        self._check_allowed(timestamp)
        track = self._tracks.get(key)
        value = track.value_at(timestamp) if track is not None else None
        return default if value is None else value

    def discard_before(self, horizon: int) -> int:
        """Free old records and return how many records were removed.

        For each key, remove the records older than the newest record at or before
        the horizon. Remove that newest record too when it is a deletion. A value
        and a deletion each count as one record. Every get at or after the horizon
        keeps its answer. A horizon that is not above the largest earlier one
        changes nothing and returns 0. Raise ValueError for bad input.
        """
        _check_time("horizon", horizon)
        if horizon <= self._horizon:
            return 0
        self._horizon = horizon
        removed = 0
        for key in list(self._tracks):  # a copy, because empty keys are deleted below
            track = self._tracks[key]
            in_force = _count_at_or_before(track.times, horizon) - 1
            if in_force < 0:
                continue
            # The record in force at the horizon still answers reads, so it stays
            # unless it is a deletion.
            cut = in_force + 1 if track.values[in_force] is None else in_force
            del track.times[:cut]
            del track.values[:cut]
            removed += cut
            if not track.times:
                del self._tracks[key]
        return removed

    def _check_allowed(self, timestamp: int) -> None:
        _check_time("timestamp", timestamp)
        if timestamp < self._horizon:
            raise ValueError(f"timestamp {timestamp} is before the horizon {self._horizon}")

    def _write(self, key: str, value: Optional[str], timestamp: int) -> None:
        _check_text("key", key)
        self._check_allowed(timestamp)
        track = self._tracks.get(key)
        if track is None:
            track = self._tracks[key] = _Track()
        elif timestamp < track.times[-1]:
            raise ValueError(f"timestamp {timestamp} is before {track.times[-1]}")
        track.put(timestamp, value)
