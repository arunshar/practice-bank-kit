"""Key-value stores in which the caller supplies the time of every write."""

from bisect import bisect_left, bisect_right
from typing import Any, Dict, Hashable, List, Tuple


def _check_timestamp(timestamp: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(timestamp, bool) or not isinstance(timestamp, int):
        raise ValueError("timestamp must be an integer")


class LatestStore:
    """A store whose reads return the value with the largest timestamp."""

    def __init__(self, replace_on_tie: bool = True) -> None:
        """Create an empty store.

        When two writes to one key have equal timestamps, the later call wins
        if replace_on_tie is True, and the earlier call wins if it is False.
        """
        self._replace_on_tie = replace_on_tie
        # key -> (largest timestamp so far, its value)
        self._latest: Dict[Hashable, Tuple[int, Any]] = {}

    def set(self, timestamp: int, key: Hashable, value: Any) -> None:
        """Record that key had value at timestamp.

        Raise ValueError when timestamp is not an integer.
        """
        _check_timestamp(timestamp)
        current = self._latest.get(key)
        if current is not None:
            if timestamp < current[0]:
                return  # a late write that is already out of date
            if timestamp == current[0] and not self._replace_on_tie:
                return
        self._latest[key] = (timestamp, value)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the value of key with the largest timestamp, or default."""
        current = self._latest.get(key)
        return default if current is None else current[1]

    def __contains__(self, key: Hashable) -> bool:
        """Return True when key has a value."""
        return key in self._latest

    def __len__(self) -> int:
        """Return the number of keys that have a value."""
        return len(self._latest)


class HistoryStore:
    """A store that can also answer reads about a past time."""

    def __init__(self) -> None:
        """Create an empty store."""
        # key -> (sorted distinct timestamps, values in the same order)
        self._versions: Dict[Hashable, Tuple[List[int], List[Any]]] = {}

    def set(self, timestamp: int, key: Hashable, value: Any) -> None:
        """Record that key had value at timestamp.

        A later call with an equal timestamp replaces the earlier value.
        Raise ValueError when timestamp is not an integer.
        """
        _check_timestamp(timestamp)
        times, values = self._versions.setdefault(key, ([], []))
        i = bisect_left(times, timestamp)
        if i < len(times) and times[i] == timestamp:
            values[i] = value
        else:
            # At the end of the list this is a cheap append.
            times.insert(i, timestamp)
            values.insert(i, value)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the value of key with the largest timestamp, or default."""
        entry = self._versions.get(key)
        return default if entry is None else entry[1][-1]

    def get_at(self, key: Hashable, timestamp: int, default: Any = None) -> Any:
        """Return the value of key with the largest timestamp <= timestamp.

        Return default when no such write exists. Raise ValueError when
        timestamp is not an integer.
        """
        _check_timestamp(timestamp)
        entry = self._versions.get(key)
        if entry is None:
            return default
        times, values = entry
        i = bisect_right(times, timestamp)  # number of writes at or before it
        # Without this test, i - 1 == -1 would read the newest value.
        return default if i == 0 else values[i - 1]


class DeletableStore:
    """A store whose reads honor both timestamped writes and deletes."""

    def __init__(self) -> None:
        """Create an empty store."""
        # key -> (largest timestamp, is it a write?, value or None)
        self._latest: Dict[Hashable, Tuple[int, bool, Any]] = {}
        self._live = 0

    def _apply(self, timestamp: int, key: Hashable, live: bool, value: Any) -> None:
        _check_timestamp(timestamp)
        current = self._latest.get(key)
        if current is not None and timestamp < current[0]:
            return
        was_live = current is not None and current[1]
        self._latest[key] = (timestamp, live, value)
        self._live += int(live) - int(was_live)

    def set(self, timestamp: int, key: Hashable, value: Any) -> None:
        """Record that key had value at timestamp.

        When a write and a delete of one key have equal timestamps, the later
        call wins. Raise ValueError when timestamp is not an integer.
        """
        self._apply(timestamp, key, True, value)

    def delete(self, timestamp: int, key: Hashable) -> None:
        """Record that key was deleted at timestamp.

        The key may be unknown. Raise ValueError when timestamp is not an
        integer.
        """
        self._apply(timestamp, key, False, None)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the current value of key, or default when it has none."""
        current = self._latest.get(key)
        return default if current is None or not current[1] else current[2]

    def __contains__(self, key: Hashable) -> bool:
        """Return True when key currently has a value."""
        current = self._latest.get(key)
        return current is not None and current[1]

    def __len__(self) -> int:
        """Return the number of keys that currently have a value."""
        return self._live
