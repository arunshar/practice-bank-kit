"""p118: a cache in which every entry has its own lifetime, and two variants."""

import heapq
import threading
import time
from collections import OrderedDict
from collections.abc import Callable


def _require_int(name: str, value: object, least: int) -> None:
    """Raise ValueError unless value is an integer (no boolean) of at least `least`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be an integer of at least {least}")


class TTLCache:
    """Cache whose entries can be read from their put time up to put time + ttl.

    Call times must never decrease. Every method raises ValueError, and changes
    nothing, for an earlier time or an argument outside its range.
    """

    def __init__(self) -> None:
        """Start with no entries."""
        self._entries: dict[str, tuple[int, int]] = {}  # key -> (value, expiry)
        # Every stored key is in _unqueued, or its current (expiry, key) is in the
        # heap. The heap may also hold items of entries that were replaced or removed.
        self._unqueued: set[str] = set()
        self._by_expiry: list[tuple[int, str]] = []
        self._now = 0

    def put(self, current_time: int, key: str, value: int, ttl: int) -> None:
        """Store value under key until current_time + ttl, replacing any old entry."""
        self._check_put(current_time, key, value, ttl)
        self._now = current_time
        self._entries[key] = (value, current_time + ttl)
        # Queue it later, in size(), so that this method takes constant time.
        self._unqueued.add(key)

    def get(self, current_time: int, key: str) -> int:
        """Return the value of key, or -1 if it is absent or expired."""
        self._check_call(current_time, key)
        self._now = current_time
        entry = self._entries.get(key)
        if entry is None:
            return -1
        value, expiry = entry
        if current_time >= expiry:
            del self._entries[key]
            self._unqueued.discard(key)
            return -1
        return value

    def size(self, current_time: int) -> int:
        """Return the number of entries that are alive at current_time."""
        self._check_time(current_time)
        self._now = current_time
        self._remove_expired()
        return len(self._entries)

    def _remove_expired(self) -> None:
        """Drop every entry that has expired at the current time."""
        heap = self._by_expiry
        for key in self._unqueued:
            heapq.heappush(heap, (self._entries[key][1], key))
        self._unqueued.clear()
        while heap and heap[0][0] <= self._now:
            _, key = heapq.heappop(heap)
            entry = self._entries.get(key)
            # The item may be old, and the key may have a newer and later expiry.
            if entry is not None and entry[1] <= self._now:
                del self._entries[key]
        # Rebuild when most items are old, so that the heap cannot grow without limit.
        if len(heap) > 2 * len(self._entries) + 16:
            heap[:] = [(expiry, key) for key, (_, expiry) in self._entries.items()]
            heapq.heapify(heap)

    def _check_time(self, current_time: int) -> None:
        _require_int("current_time", current_time, 0)
        if current_time < self._now:
            raise ValueError("current_time must not decrease")

    def _check_call(self, current_time: int, key: str) -> None:
        self._check_time(current_time)
        if not isinstance(key, str) or not key:
            raise ValueError("key must be a nonempty string")

    def _check_put(self, current_time: int, key: str, value: int, ttl: int) -> None:
        self._check_call(current_time, key)
        _require_int("value", value, 0)  # -1 means "no value" in get
        _require_int("ttl", ttl, 1)


class BoundedTTLCache(TTLCache):
    """Variant 1: a TTLCache that holds at most `capacity` live entries."""

    def __init__(self, capacity: int) -> None:
        """Start with no entries. Raise ValueError if capacity is not at least 1."""
        _require_int("capacity", capacity, 1)
        super().__init__()
        self._capacity = capacity
        self._entries: OrderedDict[str, tuple[int, int]] = OrderedDict()  # oldest use first

    def put(self, current_time: int, key: str, value: int, ttl: int) -> None:
        """Store an entry. If the cache is full, drop the least recently used one."""
        self._check_put(current_time, key, value, ttl)
        self._now = current_time
        if key not in self._entries and len(self._entries) >= self._capacity:
            self._remove_expired()
            if len(self._entries) >= self._capacity:
                self._entries.popitem(last=False)
        super().put(current_time, key, value, ttl)
        self._entries.move_to_end(key)

    def get(self, current_time: int, key: str) -> int:
        """Return the value of key, or -1 if it is absent or expired."""
        value = super().get(current_time, key)
        if value != -1:
            self._entries.move_to_end(key)
        return value


class SharedTTLCache:
    """Variant 2: a cache for many threads that reads the time by itself."""

    def __init__(self, clock: Callable[[], int] | None = None) -> None:
        """Start with no entries.

        clock() returns the current time as an integer that never decreases.
        Without it, the time and every ttl are in milliseconds.
        """
        self._clock = clock if clock is not None else lambda: time.monotonic_ns() // 1_000_000
        self._cache = TTLCache()
        self._lock = threading.Lock()

    def put(self, key: str, value: int, ttl: int) -> None:
        """Store value under key for ttl time units, replacing any old entry."""
        # Read the clock under the lock, so that times reach the cache in order.
        with self._lock:
            self._cache.put(self._clock(), key, value, ttl)

    def get(self, key: str) -> int:
        """Return the value of key, or -1 if it is absent or expired."""
        with self._lock:
            return self._cache.get(self._clock(), key)

    def size(self) -> int:
        """Return the number of entries that are alive now."""
        with self._lock:
            return self._cache.size(self._clock())
