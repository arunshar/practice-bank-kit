"""Key-value stores that answer reads about any point in time."""

from bisect import bisect_left, bisect_right
import threading
import time
from typing import Callable, Dict, List, Optional, Tuple

Event = Tuple[int, Optional[str]]


def _check_time(timestamp: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(timestamp, bool) or not isinstance(timestamp, int):
        raise ValueError("timestamp must be an integer")
    if timestamp < 0:
        raise ValueError("timestamp must be at least 0")


def _check_key(key: str) -> None:
    if not isinstance(key, str) or not key:
        raise ValueError("key must be a non-empty string")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("value must be a string")


class TimeMap:
    """A store whose writes for each key arrive in time order."""

    def __init__(self) -> None:
        # Each key maps to two parallel lists: write times and values.
        # The times are strictly increasing, because a tie overwrites.
        self._data: Dict[str, Tuple[List[int], List[str]]] = {}

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Record that key holds value from timestamp onward.

        A write at the same time as the key's last write replaces it.
        Raise ValueError for a bad argument, or when timestamp is earlier
        than the key's last write. A rejected call changes nothing.
        """
        _check_key(key)
        _check_value(value)
        _check_time(timestamp)
        times, values = self._data.setdefault(key, ([], []))
        if times and timestamp < times[-1]:
            raise ValueError("writes for one key must arrive in time order")
        if times and timestamp == times[-1]:
            values[-1] = value
        else:
            times.append(timestamp)
            values.append(value)

    def get(self, key: str, timestamp: int) -> str:
        """Return the value of the key's latest write at or before timestamp.

        Return "" when there is no such write. Raise ValueError for a bad
        argument.
        """
        _check_key(key)
        _check_time(timestamp)
        if key not in self._data:
            return ""
        times, values = self._data[key]
        # count is the number of writes with time <= timestamp.
        count = bisect_right(times, timestamp)
        # Without this guard, index -1 would return the newest value.
        return values[count - 1] if count else ""


class VersionedStore:
    """A store that accepts writes and deletes in any time order."""

    def __init__(self) -> None:
        # Same layout as TimeMap. A value of None marks a delete.
        self._data: Dict[str, Tuple[List[int], List[Optional[str]]]] = {}
        self._cutoff = 0

    def _check_live_time(self, timestamp: int) -> None:
        _check_time(timestamp)
        if timestamp < self._cutoff:
            raise ValueError("timestamp is before the retention cutoff")

    def _record(self, key: str, value: Optional[str], timestamp: int) -> None:
        times, values = self._data.setdefault(key, ([], []))
        index = bisect_left(times, timestamp)
        if index < len(times) and times[index] == timestamp:
            values[index] = value
        else:
            times.insert(index, timestamp)
            values.insert(index, value)

    def _lookup(self, key: str, timestamp: int) -> Optional[str]:
        if key not in self._data:
            return None
        times, values = self._data[key]
        count = bisect_right(times, timestamp)
        return values[count - 1] if count else None

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Record that key holds value from timestamp until its next event.

        An event already stored for key at timestamp is replaced. Raise
        ValueError for a bad argument or a time before the cutoff.
        """
        _check_key(key)
        _check_value(value)
        self._check_live_time(timestamp)
        self._record(key, value, timestamp)

    def delete(self, key: str, timestamp: int) -> None:
        """Record that key is absent from timestamp until its next event.

        An event already stored for key at timestamp is replaced. Raise
        ValueError for a bad argument or a time before the cutoff.
        """
        _check_key(key)
        self._check_live_time(timestamp)
        self._record(key, None, timestamp)

    def get(self, key: str, timestamp: int) -> str:
        """Return the value that key holds at timestamp, or "" if absent.

        Raise ValueError for a bad argument or a time before the cutoff.
        """
        _check_key(key)
        self._check_live_time(timestamp)
        value = self._lookup(key, timestamp)
        return "" if value is None else value

    def history(self, key: str, start: int, end: int) -> List[Event]:
        """Return the key's events with start <= time <= end, in time order.

        Each event is (timestamp, value), and value is None for a delete.
        Raise ValueError for a bad argument, for start > end, or for a time
        before the cutoff.
        """
        _check_key(key)
        self._check_live_time(start)
        self._check_live_time(end)
        if start > end:
            raise ValueError("start must not be greater than end")
        if key not in self._data:
            return []
        times, values = self._data[key]
        low = bisect_left(times, start)
        high = bisect_right(times, end)
        return list(zip(times[low:high], values[low:high]))

    def snapshot(self, timestamp: int) -> Dict[str, str]:
        """Return every key present at timestamp, mapped to its value.

        A key that holds "" is present, and a deleted key is not. Raise
        ValueError for a bad argument or a time before the cutoff.
        """
        self._check_live_time(timestamp)
        view: Dict[str, str] = {}
        for key in self._data:
            value = self._lookup(key, timestamp)
            if value is not None:
                view[key] = value
        return view

    def drop_before(self, cutoff: int) -> int:
        """Remove events that no call at cutoff or later can need.

        Return the number of events removed. Later calls that name a time
        before cutoff raise ValueError. A cutoff at or below an earlier one
        changes nothing and returns 0. Raise ValueError for a bad argument.
        """
        _check_time(cutoff)
        if cutoff <= self._cutoff:
            return 0
        self._cutoff = cutoff
        removed = 0
        for key in list(self._data):
            times, values = self._data[key]
            # The last event at or before the cutoff still answers reads
            # at the cutoff, so only the events in front of it can go.
            drop = max(0, bisect_right(times, cutoff) - 1)
            # An old delete in that position means "absent", and an empty
            # prefix means the same, so the delete can go as well.
            if times[drop] < cutoff and values[drop] is None:
                drop += 1
            del times[:drop]
            del values[:drop]
            removed += drop
            if not times:
                del self._data[key]
        return removed


def _system_millis() -> int:
    return time.time_ns() // 1_000_000


class LiveTimeMap:
    """A store that stamps each write itself and serves many threads."""

    def __init__(self, clock: Optional[Callable[[], int]] = None) -> None:
        """Use clock() as the current time, or the computer's clock in ms."""
        # The clock is passed in, so a test can control time completely.
        self._clock = _system_millis if clock is None else clock
        # One lock guards the last stamp and the store together.
        self._lock = threading.Lock()
        self._store = TimeMap()
        self._last = 0

    def set(self, key: str, value: str) -> int:
        """Record that key holds value from now on, and return the stamp.

        The stamp is the clock's time, or the store's last stamp when that
        is larger. A write with the same stamp as the key's last write
        replaces it. Raise ValueError for a bad argument or a bad clock
        result. A rejected call changes nothing.
        """
        with self._lock:
            now = self._clock()
            _check_time(now)
            # A wall clock can step back. Stamps must not.
            stamp = max(self._last, now)
            self._store.set(key, value, stamp)
            self._last = stamp
            return stamp

    def get(self, key: str) -> str:
        """Return the key's newest value, or "" when it has none.

        Raise ValueError for a bad key.
        """
        with self._lock:
            # Every stamp is at most the last one, so no clock is needed.
            return self._store.get(key, self._last)

    def get_at(self, key: str, timestamp: int) -> str:
        """Return the value of the key's latest write at or before timestamp.

        Return "" when there is no such write. Raise ValueError for a bad
        argument.
        """
        with self._lock:
            return self._store.get(key, timestamp)
