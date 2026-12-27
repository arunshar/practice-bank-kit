"""LRU cache family: basic, expiring, counting, thread-safe and partitioned.

Every cache keeps a hash map from key to node and a doubly linked list in
recency order, so a lookup, a move and an eviction each touch a fixed number of
links. The expiring cache adds a min-heap of deadlines.
"""

from __future__ import annotations

import heapq
import math
import threading
import time
from typing import Any, Callable, Dict, Hashable, List, NamedTuple, Optional, Tuple

MISS = -1  # The value that get returns when the key is absent.


class CacheStats(NamedTuple):
    """Counts of reads that found a key, reads that did not, and evictions."""

    hits: int
    misses: int
    evictions: int


class _Entry:
    """A node of the recency list."""

    __slots__ = ("key", "value", "prev", "next", "expires_at", "version")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.prev: Optional[_Entry] = None
        self.next: Optional[_Entry] = None
        self.expires_at: float = math.inf
        self.version: int = 0


def _validate_positive_int(name: str, value: Any) -> int:
    """Return value unchanged, or raise ValueError if it is not a positive int."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    return value


class LRUCache:
    """A fixed-size cache that evicts the least recently used key."""

    def __init__(self, capacity: int) -> None:
        self._capacity = _validate_positive_int("capacity", capacity)
        self._entries: Dict[Hashable, _Entry] = {}
        # Sentinels: head.next is the most recent entry, tail.prev the oldest.
        self._head = _Entry()
        self._tail = _Entry()
        self._head.next = self._tail
        self._tail.prev = self._head

    def get(self, key: Hashable) -> Any:
        """Return the value of key and mark it most recently used, or return MISS."""
        entry = self._entries.get(key)
        if entry is None:
            return MISS
        self._detach(entry)
        self._attach_front(entry)
        return entry.value

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key and mark it most recently used."""
        self._write(key, value)

    def __len__(self) -> int:
        """Return the number of keys that are held."""
        return len(self._entries)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is held, without marking it as used."""
        return key in self._entries

    def keys_by_recency(self) -> List[Any]:
        """Return the held keys from most to least recently used."""
        keys: List[Any] = []
        entry = self._head.next
        while entry is not self._tail:
            keys.append(entry.key)
            entry = entry.next
        return keys

    def _detach(self, entry: _Entry) -> None:
        entry.prev.next = entry.next
        entry.next.prev = entry.prev

    def _attach_front(self, entry: _Entry) -> None:
        entry.prev = self._head
        entry.next = self._head.next
        self._head.next.prev = entry
        self._head.next = entry

    def _remove(self, entry: _Entry) -> None:
        self._detach(entry)
        del self._entries[entry.key]

    def _evict_oldest(self) -> None:
        self._remove(self._tail.prev)

    def _write(self, key: Hashable, value: Any) -> _Entry:
        entry = self._entries.get(key)
        if entry is None:
            if len(self._entries) >= self._capacity:
                self._evict_oldest()
            entry = _Entry(key, value)
            self._entries[key] = entry
        else:
            entry.value = value
            self._detach(entry)
        self._attach_front(entry)
        return entry


def run_commands(text: str) -> str:
    """Run the text form of the problem and return one output line per GET.

    Line 1 is the capacity, line 2 is the operation count n, and n lines of
    "GET key" or "PUT key value" follow. Blank lines are ignored. Raise
    ValueError on malformed input.
    """
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if len(rows) < 2 or len(rows[0]) != 1 or len(rows[1]) != 1:
        raise ValueError("the first two lines must be the capacity and the count")
    cache = LRUCache(_parse_int(rows[0][0]))
    if _parse_int(rows[1][0]) != len(rows) - 2:
        raise ValueError("the operation count does not match the operation lines")
    output: List[str] = []
    for row in rows[2:]:
        if row[0] == "GET" and len(row) == 2:
            output.append(str(cache.get(_parse_int(row[1]))))
        elif row[0] == "PUT" and len(row) == 3:
            cache.put(_parse_int(row[1]), _parse_int(row[2]))
        else:
            raise ValueError("an operation must be 'GET key' or 'PUT key value'")
    return "\n".join(output)


def _parse_int(token: str) -> int:
    # int() alone also accepts "1_0" and digits from other scripts.
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


class TTLCache(LRUCache):
    """An LRU cache whose entries expire after a time to live in seconds.

    Each put may pass its own ttl. Without one, default_ttl applies, and None
    means that the entry never expires. Reads do not extend the life of an
    entry. Expired entries are removed before any live entry is evicted.
    """

    def __init__(
        self,
        capacity: int,
        default_ttl: Optional[float] = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(capacity)
        self._default_ttl = self._validate_ttl(default_ttl)
        self._clock = clock
        # Records are (expires_at, version, key). A record is current only while
        # the entry of its key still carries the same version.
        self._expiry_heap: List[Tuple[float, int, Hashable]] = []
        self._version = 0

    @staticmethod
    def _validate_ttl(ttl: Optional[float]) -> Optional[float]:
        if ttl is None:
            return None
        if isinstance(ttl, bool) or not isinstance(ttl, (int, float)):
            raise ValueError(f"ttl must be a number, got {ttl!r}")
        try:
            valid = math.isfinite(ttl) and ttl > 0
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError("ttl must be a positive finite number")
        return ttl

    @staticmethod
    def _is_expired(expires_at: float, now: float) -> bool:
        return now > expires_at

    def get(self, key: Hashable) -> Any:
        """Return the live value of key and mark it most recently used, or return MISS."""
        entry = self._entries.get(key)
        if entry is not None and self._is_expired(entry.expires_at, self._clock()):
            self._remove(entry)
            return MISS
        return super().get(key)

    def put(self, key: Hashable, value: Any, ttl: Optional[float] = None) -> None:
        """Insert or update key, mark it most recently used and restart its life."""
        ttl = self._validate_ttl(ttl)
        if ttl is None:
            ttl = self._default_ttl
        now = self._clock()
        self._remove_expired(now)
        entry = self._write(key, value)
        self._version += 1
        entry.version = self._version
        if ttl is None:
            entry.expires_at = math.inf
            return
        entry.expires_at = now + ttl
        heapq.heappush(self._expiry_heap, (entry.expires_at, entry.version, key))
        self._trim_heap()

    def __len__(self) -> int:
        """Return the number of live keys."""
        self._remove_expired(self._clock())
        return super().__len__()

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is live, without marking it as used."""
        entry = self._entries.get(key)
        return entry is not None and not self._is_expired(
            entry.expires_at, self._clock()
        )

    def keys_by_recency(self) -> List[Any]:
        """Return the live keys from most to least recently used."""
        self._remove_expired(self._clock())
        return super().keys_by_recency()

    def _remove_expired(self, now: float) -> None:
        heap = self._expiry_heap
        while heap and self._is_expired(heap[0][0], now):
            _, version, key = heapq.heappop(heap)
            entry = self._entries.get(key)
            if entry is not None and entry.version == version:
                self._remove(entry)

    def _trim_heap(self) -> None:
        """Rebuild the heap from the held entries to discard outdated records."""
        if len(self._expiry_heap) > self._capacity:
            self._expiry_heap = [
                (entry.expires_at, entry.version, entry.key)
                for entry in self._entries.values()
                if entry.expires_at != math.inf
            ]
            heapq.heapify(self._expiry_heap)


class CountingLRUCache(LRUCache):
    """An LRU cache that also counts its hits, misses and evictions."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count a hit, or return MISS and count a miss."""
        if key in self._entries:
            self._hits += 1
        else:
            self._misses += 1
        return super().get(key)

    def stats(self) -> CacheStats:
        """Return the counts since the cache was built."""
        return CacheStats(self._hits, self._misses, self._evictions)

    def _evict_oldest(self) -> None:
        super()._evict_oldest()
        self._evictions += 1


class ThreadSafeCache:
    """A wrapper that makes any cache of this module safe for many threads."""

    def __init__(self, cache: LRUCache) -> None:
        self._cache = cache
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        """Return what get returns on the wrapped cache."""
        with self._lock:
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any, **options: Any) -> None:
        """Call put on the wrapped cache and pass on options such as ttl."""
        with self._lock:
            self._cache.put(key, value, **options)

    def __len__(self) -> int:
        """Return the number of keys in the wrapped cache."""
        return len(self._cache)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether the wrapped cache holds key."""
        return key in self._cache


class PartitionedLRUCache:
    """A thread-safe cache split into independent LRU parts.

    Key k belongs to part hash(k) % parts. Each part has its own lock and its own
    recency order, and the part sizes add up to capacity.
    """

    def __init__(self, capacity: int, parts: int) -> None:
        _validate_positive_int("capacity", capacity)
        _validate_positive_int("parts", parts)
        if parts > capacity:
            raise ValueError("parts must not exceed capacity")
        base, extra = divmod(capacity, parts)
        self._parts = [
            ThreadSafeCache(LRUCache(base + 1 if index < extra else base))
            for index in range(parts)
        ]

    def _part_for(self, key: Hashable) -> ThreadSafeCache:
        return self._parts[hash(key) % len(self._parts)]

    def get(self, key: Hashable) -> Any:
        """Return the value of key and mark it most recently used in its part, or MISS."""
        return self._part_for(key).get(key)

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key and mark it most recently used in its part."""
        self._part_for(key).put(key, value)

    def __len__(self) -> int:
        """Return the total number of keys over all parts."""
        return sum(len(part) for part in self._parts)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is held, without marking it as used."""
        return key in self._part_for(key)
