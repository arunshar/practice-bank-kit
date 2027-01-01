"""u135: key-value stores that answer reads about any point in time."""

from typing import Optional

Event = tuple[int, Optional[str]]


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


def _count_up_to(times: list[int], timestamp: int) -> int:
    """Count the entries of a strictly increasing list that are <= timestamp."""
    # Invariant: every entry before low is <= timestamp, and every entry from
    # high onward is > timestamp.
    low, high = 0, len(times)
    while low < high:
        middle = (low + high) // 2
        if times[middle] <= timestamp:
            low = middle + 1
        else:
            high = middle
    return low


class TimeMap:
    """A store whose write times for each key are strictly increasing."""

    def __init__(self) -> None:
        # Each key maps to two parallel lists: write times and values.
        self._data: dict[str, tuple[list[int], list[str]]] = {}

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Record that key holds value from timestamp onward.

        Raise ValueError for a bad argument, or when timestamp is not later
        than the key's last write. A rejected call changes nothing.
        """
        _check_key(key)
        _check_value(value)
        _check_time(timestamp)
        times, values = self._data.setdefault(key, ([], []))
        if times and timestamp <= times[-1]:
            raise ValueError("write times for one key must strictly increase")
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
        count = _count_up_to(times, timestamp)
        # Without this guard, index -1 would return the newest value.
        return values[count - 1] if count else ""


class VersionedStore:
    """Variants 1 to 4: a store whose writes and deletes come in any order."""

    def __init__(self) -> None:
        # Same layout as TimeMap. A value of None marks a delete.
        self._data: dict[str, tuple[list[int], list[Optional[str]]]] = {}
        self._cutoff = 0

    def _check_live_time(self, timestamp: int) -> None:
        _check_time(timestamp)
        if timestamp < self._cutoff:
            raise ValueError("timestamp is before the retention cutoff")

    def _record(self, key: str, value: Optional[str], timestamp: int) -> None:
        times, values = self._data.setdefault(key, ([], []))
        count = _count_up_to(times, timestamp)
        if count and times[count - 1] == timestamp:
            values[count - 1] = value
        else:
            times.insert(count, timestamp)
            values.insert(count, value)

    def _lookup(self, key: str, timestamp: int) -> Optional[str]:
        if key not in self._data:
            return None
        times, values = self._data[key]
        count = _count_up_to(times, timestamp)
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

    def history(self, key: str, start: int, end: int) -> list[Event]:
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
        # Times are integers, so "before start" means "up to start - 1".
        first = _count_up_to(times, start - 1)
        last = _count_up_to(times, end)
        return list(zip(times[first:last], values[first:last]))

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
            drop = max(0, _count_up_to(times, cutoff) - 1)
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
