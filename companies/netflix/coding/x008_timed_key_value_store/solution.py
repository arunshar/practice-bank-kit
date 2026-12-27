"""Thread-safe key-value stores: plain, with expiry, in parts, and with a capacity."""

from __future__ import annotations

import heapq
import math
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Hashable, MutableMapping, NamedTuple, Optional


def _check_duration(name: str, seconds: Any) -> float:
    # bool is a subclass of int, so True would otherwise pass as 1 second.
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        raise ValueError(f"{name} must be a number")
    try:
        finite = math.isfinite(seconds)
    except OverflowError:  # An int that is too large for a float.
        finite = False
    if not finite or seconds <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return seconds


def _check_positive_int(name: str, number: Any) -> int:
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValueError(f"{name} must be a positive integer")
    return number


class KeyValueStore:
    """A key-value store without expiry that many threads can share.

    Every call behaves as if the calls had run one at a time in some order.
    """

    def __init__(self) -> None:
        self._data: dict[Hashable, Any] = {}
        self._lock = threading.Lock()

    def set(self, key: Hashable, value: Any) -> None:
        """Store value under key and replace any old value."""
        with self._lock:
            self._data[key] = value

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the value of key, or default when key is absent."""
        with self._lock:
            return self._data.get(key, default)

    def update(
        self, key: Hashable, function: Callable[[Any], Any], default: Any = None
    ) -> Any:
        """Replace the value v of key by function(v) in one step and return the new value.

        function receives default when key is absent. No other write to key
        happens between the read and the write. If function raises, the store
        does not change. function must not call the store.
        """
        with self._lock:
            new_value = function(self._data.get(key, default))
            self._data[key] = new_value
            return new_value


class _Entry(NamedTuple):
    value: Any
    deadline: float  # math.inf means that the entry never expires.
    ticket: int  # Unique per write, so it tells two writes of one key apart.


class TimedKeyValueStore:
    """A key-value store whose entries can expire and that many threads can share.

    An entry written at time t with time to live d is live before t + d, and
    it is expired from t + d on. An expired entry counts as absent in every
    method except stored_count. clock returns the current time in seconds and
    must never go backwards. Every call behaves as if the calls had run one at
    a time in some order.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: MutableMapping[Hashable, _Entry] = {}
        # Min-heap of (deadline, ticket, key). An item is stale when its key is
        # gone or was written again. Tickets are unique, so keys never compare.
        self._deadlines: list[tuple[float, int, Hashable]] = []
        self._last_ticket = 0

    def set(self, key: Hashable, value: Any, ttl: Optional[float] = None) -> None:
        """Store value under key for ttl seconds, or without expiry when ttl is None.

        This replaces the old value and its remaining life. Raise ValueError
        and change nothing unless ttl is None or a positive finite number.
        """
        life = None if ttl is None else _check_duration("ttl", ttl)
        with self._lock:
            # The clock is read under the lock. A time read earlier could be
            # out of date after a long wait for the lock.
            now = self._clock()
            self._write(key, value, math.inf if life is None else now + life, now)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the live value of key, or default when there is none.

        Reading does not extend the life of an entry. A get that finds an
        expired entry also removes it.
        """
        with self._lock:
            entry = self._live_entry(key)
            if entry is None:
                return default
            self._touch(key)
            return entry.value

    def delete(self, key: Hashable) -> bool:
        """Remove key and return whether it was live."""
        with self._lock:
            if self._live_entry(key) is None:
                return False
            self._drop(key)
            return True

    def update(
        self,
        key: Hashable,
        function: Callable[[Any], Any],
        default: Any = None,
        ttl: Optional[float] = None,
    ) -> Any:
        """Replace the live value v of key by function(v) in one step and return the new value.

        function receives default when key has no live value. A given ttl
        starts a new life. Without ttl, a live entry keeps its old expiry time
        and a new entry never expires. The whole call uses the time at which it
        took its turn. No other write to key happens between the read and the
        write. If function raises, no value changes. function must not call the
        store. Raise ValueError and change nothing for a ttl that set rejects.
        """
        life = None if ttl is None else _check_duration("ttl", ttl)
        with self._lock:
            now = self._clock()
            entry = self._entries.get(key)
            if entry is not None and entry.deadline <= now:
                entry = None
            new_value = function(default if entry is None else entry.value)
            if life is not None:
                deadline = now + life
            else:
                deadline = math.inf if entry is None else entry.deadline
            self._write(key, new_value, deadline, now)
            return new_value

    def remove_expired(self, limit: Optional[int] = None) -> int:
        """Free expired entries, at most limit of them, and return how many were freed.

        None means no limit. Raise ValueError unless limit is None or a
        positive int.
        """
        if limit is not None:
            _check_positive_int("limit", limit)
        with self._lock:
            return self._purge(self._clock(), limit)

    def stored_count(self) -> int:
        """Return how many entries are held, including expired ones not yet freed."""
        with self._lock:
            return len(self._entries)

    def __len__(self) -> int:
        """Return the number of live keys. This also frees all expired entries."""
        with self._lock:
            self._purge(self._clock(), None)
            return len(self._entries)

    # The caller of every method below must hold self._lock.

    def _live_entry(self, key: Hashable) -> Optional[_Entry]:
        entry = self._entries.get(key)
        if entry is None:
            return None
        if entry.deadline <= self._clock():
            self._drop(key)
            return None
        return entry

    def _write(self, key: Hashable, value: Any, deadline: float, now: float) -> None:
        self._make_room(key, now)
        self._last_ticket += 1
        self._entries[key] = _Entry(value, deadline, self._last_ticket)
        self._touch(key)
        if deadline != math.inf:
            heapq.heappush(self._deadlines, (deadline, self._last_ticket, key))
        self._compact()

    def _drop(self, key: Hashable) -> None:
        del self._entries[key]  # The heap item stays behind and is now stale.
        self._compact()

    def _purge(self, now: float, limit: Optional[int]) -> int:
        removed = 0
        while self._deadlines and self._deadlines[0][0] <= now:
            if removed == limit:
                break
            _, ticket, key = heapq.heappop(self._deadlines)
            entry = self._entries.get(key)
            if entry is not None and entry.ticket == ticket:
                del self._entries[key]
                removed += 1
        return removed

    def _compact(self) -> None:
        # Rewrites and deletes leave stale heap items. A rebuild runs only when
        # more than half of the heap is stale, so it costs O(1) amortized.
        if len(self._deadlines) > 2 * len(self._entries) + 16:
            self._deadlines = [
                (entry.deadline, entry.ticket, key)
                for key, entry in self._entries.items()
                if entry.deadline != math.inf
            ]
            heapq.heapify(self._deadlines)

    def _touch(self, key: Hashable) -> None:
        """Record a use of key. The store without a capacity has nothing to record."""

    def _make_room(self, key: Hashable, now: float) -> None:
        """Free a slot for key. The store without a capacity never needs to."""


class BoundedTimedStore(TimedKeyValueStore):
    """A TimedKeyValueStore that holds at most capacity entries.

    When a new key arrives and no slot is free, expired entries leave first.
    If none has expired, the live key that has gone unused the longest leaves.
    A set, an update and a get that finds a live value each count as a use.
    Raise ValueError unless capacity is a positive int.
    """

    def __init__(
        self, capacity: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        super().__init__(clock)
        self._capacity = _check_positive_int("capacity", capacity)
        self._recency: OrderedDict[Hashable, _Entry] = OrderedDict()
        self._entries = self._recency  # The first key is the least recently used.

    def _touch(self, key: Hashable) -> None:
        self._recency.move_to_end(key)

    def _make_room(self, key: Hashable, now: float) -> None:
        if key in self._recency or len(self._recency) < self._capacity:
            return
        if self._purge(now, None) == 0:
            self._recency.popitem(last=False)


class PartitionedTimedStore:
    """A TimedKeyValueStore made of independent parts.

    Each key belongs to one part, and equal keys belong to the same part.
    Calls on keys of different parts do not wait for each other. The methods
    mean the same as in TimedKeyValueStore. Counts over all parts can be out
    of date while other threads write. Raise ValueError unless parts is a
    positive int.
    """

    def __init__(
        self, parts: int = 16, clock: Callable[[], float] = time.monotonic
    ) -> None:
        _check_positive_int("parts", parts)
        self._parts = [TimedKeyValueStore(clock) for _ in range(parts)]

    def _part(self, key: Hashable) -> TimedKeyValueStore:
        # hash(n) == n for small ints, so keys 0, 16, 32 would all share one
        # part. Hashing a one-element tuple mixes the bits first.
        return self._parts[hash((key,)) % len(self._parts)]

    def set(self, key: Hashable, value: Any, ttl: Optional[float] = None) -> None:
        """Store value under key for ttl seconds, or without expiry when ttl is None."""
        self._part(key).set(key, value, ttl)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the live value of key, or default when there is none."""
        return self._part(key).get(key, default)

    def delete(self, key: Hashable) -> bool:
        """Remove key and return whether it was live."""
        return self._part(key).delete(key)

    def update(
        self,
        key: Hashable,
        function: Callable[[Any], Any],
        default: Any = None,
        ttl: Optional[float] = None,
    ) -> Any:
        """Replace the live value v of key by function(v) in one step and return the new value."""
        return self._part(key).update(key, function, default, ttl)

    def remove_expired(self, limit: Optional[int] = None) -> int:
        """Free expired entries, at most limit over all parts, and return how many were freed."""
        if limit is not None:
            _check_positive_int("limit", limit)
        removed = 0
        for part in self._parts:  # Only one part is locked at a time.
            if limit is None:
                removed += part.remove_expired()
            elif removed < limit:
                removed += part.remove_expired(limit - removed)
        return removed

    def stored_count(self) -> int:
        """Return how many entries are held, including expired ones not yet freed."""
        return sum(part.stored_count() for part in self._parts)

    def __len__(self) -> int:
        """Return the number of live keys. This also frees all expired entries."""
        return sum(len(part) for part in self._parts)


class PeriodicCleaner:
    """A background thread that calls store.remove_expired every interval seconds.

    One call frees at most batch entries, and the calls repeat until nothing
    expired is left. Use it as a context manager, or call start and stop.
    Raise ValueError unless interval is a positive finite number that a thread
    can wait for, and batch is a positive int.
    """

    def __init__(self, store: Any, interval: float, batch: int = 1000) -> None:
        self._interval = _check_duration("interval", interval)
        if interval > threading.TIMEOUT_MAX:
            raise ValueError("interval is too long to wait for")
        self._batch = _check_positive_int("batch", batch)
        self._store = store
        self._stopping = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        """Start the thread. Raise RuntimeError on a second start."""
        self._thread.start()

    def stop(self) -> None:
        """Stop the thread and wait until it has ended. A second stop does nothing."""
        self._stopping.set()
        if self._thread.ident is not None:  # join fails on an unstarted thread.
            self._thread.join()

    def __enter__(self) -> PeriodicCleaner:
        """Start the thread and return this cleaner."""
        self.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Stop the thread."""
        self.stop()

    def _run(self) -> None:
        # wait returns False after the interval and True as soon as stop runs.
        while not self._stopping.wait(self._interval):
            # Small batches release the lock between calls.
            while self._store.remove_expired(self._batch) == self._batch:
                if self._stopping.is_set():
                    return
