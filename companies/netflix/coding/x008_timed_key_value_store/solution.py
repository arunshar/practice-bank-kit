"""A timed cache with its reported variants, a plain concurrent store, and a practice store.

TimedCache answers the main problem. PrintDeduper, SharedExpiryCache, PeriodicTask,
ConcurrentTimedCache and KeyValueStore answer variants 1 to 5. The classes from
TimedKeyValueStore on belong to variant 6, which this bank made up for practice.
"""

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


class TimedCache:
    """A cache in which every entry has its own fixed time to live.

    An entry put at time t with time to live d is live before t + d, and it is
    expired from t + d on. An expired entry is invisible to get, and it stays in
    memory until delete_expired frees it. clock returns the current time in
    seconds and must never go backwards. Every call behaves as if the calls had
    run one at a time in some order.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: dict[Hashable, tuple[Any, float]] = {}  # key -> (value, expiry time)

    def put(self, key: Hashable, value: Any, ttl: float) -> None:
        """Store value under key for ttl seconds, and replace any old value and its life.

        Raise ValueError and change nothing unless ttl is a positive finite number.
        """
        _check_duration("ttl", ttl)
        with self._lock:
            self._entries[key] = (value, self._clock() + ttl)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the live value of key, or default when there is none.

        Reading neither extends a life nor frees an expired entry.
        """
        with self._lock:
            entry = self._entries.get(key)
            if entry is None or entry[1] <= self._clock():
                return default
            return entry[0]

    def delete_expired(self, now: float) -> int:
        """Free every entry whose expiry time is at most now and return how many were freed.

        now must come from the same clock. A later time would also free entries
        that are still live.
        """
        with self._lock:
            expired = [key for key, (_, expiry) in self._entries.items() if expiry <= now]
            for key in expired:
                del self._entries[key]
            return len(expired)

    def stored_count(self) -> int:
        """Return how many entries are held, including expired ones not yet freed."""
        with self._lock:
            return len(self._entries)


class SharedExpiryCache:
    """A cache with one time to live for all entries.

    The methods mean the same as in TimedCache, and put takes no ttl. Raise
    ValueError unless ttl is a positive finite number.
    """

    def __init__(self, ttl: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = _check_duration("ttl", ttl)
        self._clock = clock
        self._lock = threading.Lock()
        # Oldest write first. All lives are equally long and the clock never goes
        # backwards, so this is also the order in which the entries expire.
        self._entries: OrderedDict[Hashable, tuple[Any, float]] = OrderedDict()

    def put(self, key: Hashable, value: Any) -> None:
        """Store value under key, and replace any old value and its life."""
        with self._lock:
            self._entries[key] = (value, self._clock() + self._ttl)
            self._entries.move_to_end(key)  # A replaced key would keep its old place.

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the live value of key, or default when there is none."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None or entry[1] <= self._clock():
                return default
            return entry[0]

    def delete_expired(self, now: float) -> int:
        """Free every entry whose expiry time is at most now and return how many were freed."""
        freed = 0
        with self._lock:
            while self._entries and next(iter(self._entries.values()))[1] <= now:
                self._entries.popitem(last=False)
                freed += 1
        return freed

    def stored_count(self) -> int:
        """Return how many entries are held, including expired ones not yet freed."""
        with self._lock:
            return len(self._entries)


class PrintDeduper:
    """Print the value of a key unless that key was already printed within the last window seconds.

    output receives the value. Raise ValueError unless window is a positive
    finite number.
    """

    def __init__(
        self,
        window: float = 10,
        clock: Callable[[], float] = time.monotonic,
        output: Callable[[Any], Any] = print,
    ) -> None:
        self._printed = SharedExpiryCache(_check_duration("window", window), clock)
        self._clock = clock
        self._output = output
        self._lock = threading.Lock()

    def print_value(self, key: Hashable, value: Any) -> bool:
        """Return whether the value was printed.

        The window of key starts when a call decides to print. A call that prints
        nothing does not extend it. An error from output reaches the caller, and
        the window stays.
        """
        with self._lock:  # The check and the mark must be one step.
            self._printed.delete_expired(self._clock())
            if self._printed.get(key, False):
                return False
            self._printed.put(key, True)
        self._output(value)  # Outside the lock, so slow output delays no other call.
        return True


class ConcurrentTimedCache:
    """A TimedCache on which calls for different keys rarely wait for each other.

    concurrency says about how many such calls should be able to run side by
    side. The methods mean the same as in TimedCache, but delete_expired and
    stored_count are not one atomic step. Their results can be out of date
    while other threads write. Raise ValueError unless concurrency is a
    positive int.
    """

    def __init__(
        self, concurrency: int = 16, clock: Callable[[], float] = time.monotonic
    ) -> None:
        _check_positive_int("concurrency", concurrency)
        # Independent caches, each with its own lock. A key belongs to one of them.
        self._parts = [TimedCache(clock) for _ in range(concurrency)]

    def _part(self, key: Hashable) -> TimedCache:
        # hash(n) == n for small ints, so keys 0, 16, 32 would all share one
        # part. Hashing a one-element tuple mixes the bits first.
        return self._parts[hash((key,)) % len(self._parts)]

    def put(self, key: Hashable, value: Any, ttl: float) -> None:
        """Store value under key for ttl seconds, and replace any old value and its life."""
        self._part(key).put(key, value, ttl)

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the live value of key, or default when there is none."""
        return self._part(key).get(key, default)

    def delete_expired(self, now: float) -> int:
        """Free every entry whose expiry time is at most now and return how many were freed."""
        # Only one part is locked at a time.
        return sum(part.delete_expired(now) for part in self._parts)

    def stored_count(self) -> int:
        """Return how many entries are held, including expired ones not yet freed."""
        return sum(part.stored_count() for part in self._parts)


class PeriodicTask:
    """A background thread that calls action() again and again.

    It waits interval seconds before the first call and after the end of each
    call. Use it as a context manager, or call start and stop. action must not
    call stop, because the thread cannot wait for its own end. Raise ValueError
    unless interval is a positive finite number that a thread can wait for.
    """

    def __init__(self, action: Callable[[], Any], interval: float) -> None:
        self._interval = _check_duration("interval", interval)
        if interval > threading.TIMEOUT_MAX:
            raise ValueError("interval is too long to wait for")
        self._action = action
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

    def __enter__(self) -> PeriodicTask:
        """Start the thread and return this task."""
        self.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Stop the thread."""
        self.stop()

    def _run(self) -> None:
        # wait returns False after the interval and True as soon as stop runs.
        while not self._stopping.wait(self._interval):
            self._action()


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


class ConcurrentTimedStore:
    """A TimedKeyValueStore on which calls for different keys rarely wait for each other.

    concurrency says about how many such calls should be able to run side by
    side. The methods mean the same as in TimedKeyValueStore, but
    remove_expired, stored_count and len are not one atomic step. Their results
    can be out of date while other threads write. Raise ValueError unless
    concurrency is a positive int.
    """

    def __init__(
        self, concurrency: int = 16, clock: Callable[[], float] = time.monotonic
    ) -> None:
        _check_positive_int("concurrency", concurrency)
        # Independent stores, each with its own lock. A key belongs to one of them.
        self._parts = [TimedKeyValueStore(clock) for _ in range(concurrency)]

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
        """Free expired entries, at most limit in total, and return how many were freed."""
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


class PeriodicCleaner(PeriodicTask):
    """A background thread that calls store.remove_expired every interval seconds.

    One call frees at most batch entries, and the calls repeat until nothing
    expired is left. Raise ValueError unless batch is a positive int and
    interval is valid for a PeriodicTask.
    """

    def __init__(self, store: Any, interval: float, batch: int = 1000) -> None:
        super().__init__(self._clean, interval)
        self._batch = _check_positive_int("batch", batch)
        self._store = store

    def _clean(self) -> None:
        # Small batches release the lock between calls.
        while self._store.remove_expired(self._batch) == self._batch:
            if self._stopping.is_set():
                return
