"""o042: key-value stores that answer reads about any point in time.

Parts 1 and 2: TimeMap, which takes float seconds and a clock function.
Part 3: StrictTimeMap, CounterTimeMap and NudgedTimeMap.
Part 4: LockedTimeMap, KeyLockedTimeMap, ReadWriteLock and ReadWriteLockedTimeMap.
The bank's own practice versions: VersionedStore (Variants 1 to 4) and LiveTimeMap (Variant 5).
"""

from bisect import bisect_left, bisect_right
from contextlib import contextmanager
import math
import threading
import time
from typing import Callable, Dict, Iterator, List, Optional, Tuple

Event = Tuple[int, Optional[str]]


def _check_key(key: str) -> None:
    if not isinstance(key, str) or not key:
        raise ValueError("key must be a non-empty string")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("value must be a string")


def _checked_seconds(timestamp: float) -> float:
    """Return timestamp unchanged, or raise ValueError unless it is a finite real number."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
        raise ValueError("timestamp must be a number of seconds")
    try:
        finite = math.isfinite(timestamp)
    except OverflowError as error:  # for example the int 10**400
        raise ValueError("timestamp is too large") from error
    if not finite:
        raise ValueError("timestamp must be finite")
    return timestamp


# ----------------------------------------------------------------------
# Parts 1 and 2: the store, with a clock that a test can replace
# ----------------------------------------------------------------------
class _History:
    """The writes of one key, as two parallel lists. The times are strictly increasing."""

    def __init__(self) -> None:
        self.times: List[float] = []
        self.values: List[str] = []

    def put(self, when: float, value: str) -> None:
        """Insert one write. A write at a time that exists already replaces the old value."""
        if not self.times or when > self.times[-1]:  # the usual case: the newest write
            self.times.append(when)
            self.values.append(value)
            return
        index = bisect_left(self.times, when)  # a valid index, because when <= the last time
        if self.times[index] == when:
            self.values[index] = value
        else:
            self.times.insert(index, when)
            self.values.insert(index, value)

    def at(self, when: float) -> str:
        # count is the number of writes with time <= when.
        count = bisect_right(self.times, when)
        # Without this guard, index -1 would return the newest value.
        return self.values[count - 1] if count else ""


class TimeMap:
    """A store that remembers every value of a key. Times are seconds, and may be floats."""

    def __init__(self, time_provider: Optional[Callable[[], float]] = None) -> None:
        """Use time_provider() as the current time, or time.time when it is None."""
        self._now = time.time if time_provider is None else time_provider
        self._histories: Dict[str, _History] = {}

    def _stamp(self, timestamp: Optional[float]) -> float:
        return _checked_seconds(self._now() if timestamp is None else timestamp)

    def _accept(self, key: str, stamp: float) -> float:
        """Return the time to store for this write. Part 3 overrides this rule."""
        return stamp

    def set(self, key: str, value: str, timestamp: Optional[float] = None) -> float:
        """Record that key holds value from timestamp onward, and return the stored time.

        Without a timestamp, use the clock. Writes may arrive in any time order. A write at
        the same time as an earlier write of the key replaces it. Raise ValueError for a bad
        argument or a bad clock result. A rejected call changes nothing.
        """
        _check_key(key)
        _check_value(value)
        stamp = self._accept(key, self._stamp(timestamp))
        if key not in self._histories:
            self._histories[key] = _History()
        self._histories[key].put(stamp, value)
        return stamp

    def get(self, key: str, timestamp: Optional[float] = None) -> str:
        """Return the value of the key's latest write at or before timestamp.

        Without a timestamp, use the clock. Return "" when there is no such write. Raise
        ValueError for a bad argument or a bad clock result.
        """
        _check_key(key)
        stamp = self._stamp(timestamp)
        history = self._histories.get(key)
        return "" if history is None else history.at(stamp)


# ----------------------------------------------------------------------
# Part 3: three ways to keep the times of a key strictly increasing
# ----------------------------------------------------------------------
class StrictTimeMap(TimeMap):
    """A TimeMap that rejects a write unless its time is after the key's last write."""

    def _accept(self, key: str, stamp: float) -> float:
        history = self._histories.get(key)
        if history is not None and stamp <= history.times[-1]:
            raise ValueError(f"time {stamp} must be greater than {history.times[-1]}")
        return stamp


class NudgedTimeMap(TimeMap):
    """A TimeMap that moves a late or equal write to just after the key's last write."""

    def __init__(
        self, epsilon: float = 0.001, time_provider: Optional[Callable[[], float]] = None
    ) -> None:
        """Move a write to epsilon seconds after the last one when it is not later.

        Raise ValueError unless epsilon is a finite number above 0.
        """
        super().__init__(time_provider)
        if _checked_seconds(epsilon) <= 0:
            raise ValueError("epsilon must be above 0")
        self._epsilon = epsilon

    def _accept(self, key: str, stamp: float) -> float:
        history = self._histories.get(key)
        if history is None or stamp > history.times[-1]:
            return stamp
        last = history.times[-1]
        # A tiny epsilon can vanish in rounding. The next float is always larger than last.
        return _checked_seconds(max(last + self._epsilon, math.nextafter(last, math.inf)))


class CounterTimeMap:
    """A store that numbers the writes of each key 1, 2, 3, ... and does not use a clock."""

    def __init__(self) -> None:
        self._values: Dict[str, List[str]] = {}

    def set(self, key: str, value: str) -> int:
        """Store the next version of key and return its number.

        Raise ValueError for a bad argument, and then change nothing.
        """
        _check_key(key)
        _check_value(value)
        versions = self._values.setdefault(key, [])
        versions.append(value)
        return len(versions)

    def get(self, key: str, version: Optional[int] = None) -> str:
        """Return the key's value at a version number, or its newest value without one.

        A number above the newest version also gives the newest value. Return "" for an
        unknown key and for version 0. Raise ValueError for a bad key, and unless version is
        an integer of at least 0.
        """
        _check_key(key)
        versions = self._values.get(key, [])
        if version is None:
            version = len(versions)
        _check_time(version)
        count = min(version, len(versions))
        return versions[count - 1] if count else ""


# ----------------------------------------------------------------------
# Part 4: three ways to serve many threads
# ----------------------------------------------------------------------
class LockedTimeMap(TimeMap):
    """A TimeMap for many threads, with one lock around every call."""

    def __init__(self, time_provider: Optional[Callable[[], float]] = None) -> None:
        super().__init__(time_provider)
        self._lock = threading.Lock()

    def set(self, key: str, value: str, timestamp: Optional[float] = None) -> float:
        """Do the same as TimeMap.set, as one single step."""
        with self._lock:
            return super().set(key, value, timestamp)

    def get(self, key: str, timestamp: Optional[float] = None) -> str:
        """Do the same as TimeMap.get, as one single step."""
        with self._lock:
            return super().get(key, timestamp)


class KeyLockedTimeMap(TimeMap):
    """A TimeMap for many threads, in which calls for different keys do not wait for each other."""

    def __init__(self, time_provider: Optional[Callable[[], float]] = None) -> None:
        super().__init__(time_provider)
        self._guard = threading.Lock()  # protects the two dictionaries, and only briefly
        self._locks: Dict[str, threading.Lock] = {}  # one lock for each history

    def set(self, key: str, value: str, timestamp: Optional[float] = None) -> float:
        """Do the same as TimeMap.set, as one single step for this key."""
        _check_key(key)
        _check_value(value)
        stamp = self._stamp(timestamp)
        with self._guard:
            if key not in self._locks:
                self._locks[key] = threading.Lock()
                self._histories[key] = _History()
            lock, history = self._locks[key], self._histories[key]
        with lock:
            history.put(stamp, value)
        return stamp

    def get(self, key: str, timestamp: Optional[float] = None) -> str:
        """Do the same as TimeMap.get, as one single step for this key."""
        _check_key(key)
        stamp = self._stamp(timestamp)
        with self._guard:
            if key not in self._locks:  # a read must not create a lock
                return ""
            lock, history = self._locks[key], self._histories[key]
        with lock:
            return history.at(stamp)


class ReadWriteLock:
    """A lock that admits many readers or one writer.

    New readers wait while a writer waits, so a steady stream of readers cannot hold back a
    writer for ever. A thread must not take the lock again while it holds it.
    """

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._readers = 0
        self._writing = False
        self._waiting_writers = 0

    @property
    def waiting_writers(self) -> int:
        """Return how many writers wait for the lock now."""
        with self._changed:
            return self._waiting_writers

    @contextmanager
    def reading(self) -> Iterator[None]:
        """Hold the lock together with other readers, as in "with lock.reading():"."""
        with self._changed:
            self._changed.wait_for(lambda: not self._writing and not self._waiting_writers)
            self._readers += 1
        try:
            yield
        finally:
            with self._changed:
                self._readers -= 1
                self._changed.notify_all()

    @contextmanager
    def writing(self) -> Iterator[None]:
        """Hold the lock alone, as in "with lock.writing():"."""
        with self._changed:
            self._waiting_writers += 1
            self._changed.wait_for(lambda: not self._writing and not self._readers)
            self._waiting_writers -= 1
            self._writing = True
        try:
            yield
        finally:
            with self._changed:
                self._writing = False
                self._changed.notify_all()


class ReadWriteLockedTimeMap(TimeMap):
    """A TimeMap for many threads, in which reads can run at the same time."""

    def __init__(self, time_provider: Optional[Callable[[], float]] = None) -> None:
        super().__init__(time_provider)
        self._lock = ReadWriteLock()

    def set(self, key: str, value: str, timestamp: Optional[float] = None) -> float:
        """Do the same as TimeMap.set, while no other call runs."""
        with self._lock.writing():
            return super().set(key, value, timestamp)

    def get(self, key: str, timestamp: Optional[float] = None) -> str:
        """Do the same as TimeMap.get, while no write runs."""
        with self._lock.reading():
            return super().get(key, timestamp)


# ----------------------------------------------------------------------
# The bank's own practice versions. Their times are integers from 0 up.
# ----------------------------------------------------------------------
def _check_time(timestamp: int) -> None:
    if isinstance(timestamp, bool) or not isinstance(timestamp, int):
        raise ValueError("timestamp must be an integer")
    if timestamp < 0:
        raise ValueError("timestamp must be at least 0")


class VersionedStore:
    """Variants 1 to 4: a store that accepts writes and deletes in any time order."""

    def __init__(self) -> None:
        # Each key maps to two parallel lists: event times and values.
        # A value of None marks a delete.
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
    """Variant 5: a store that stamps each write itself and serves many threads."""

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
        _check_time(timestamp)
        with self._lock:
            return self._store.get(key, timestamp)
