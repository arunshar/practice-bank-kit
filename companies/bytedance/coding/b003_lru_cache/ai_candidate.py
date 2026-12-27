"""LRU cache and its common extensions: expiry, LFU, an indexed deque and thread safety.

LRUCache pairs a hash map with a hand-written doubly linked list, so get and put both run
in O(1) average time. The other classes build on the same idea.
"""
from __future__ import annotations

import heapq
import re
import sys
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Iterable, Iterator, Protocol

NOT_FOUND = -1

Clock = Callable[[], float]


class _Entry:
    """A cache entry that is also a node of a doubly linked list."""

    __slots__ = ("key", "value", "expires_at", "version", "prev", "next")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.expires_at = 0.0
        self.version = 0
        self.prev: _Entry = self
        self.next: _Entry = self


class _RecencyList:
    """Circular doubly linked list around one sentinel, ordered from oldest to newest."""

    __slots__ = ("_root",)

    def __init__(self) -> None:
        self._root = _Entry()

    def push_newest(self, entry: _Entry) -> None:
        root = self._root
        entry.prev = root.prev
        entry.next = root
        root.prev.next = entry
        root.prev = entry

    def remove(self, entry: _Entry) -> None:
        entry.prev.next = entry.next
        entry.next.prev = entry.prev
        entry.prev = entry.next = entry

    def touch(self, entry: _Entry) -> None:
        self.remove(entry)
        self.push_newest(entry)

    def oldest(self) -> _Entry:
        return self._root.next

    def __iter__(self) -> Iterator[_Entry]:
        entry = self._root.next
        while entry is not self._root:
            yield entry
            entry = entry.next


def _validate_capacity(capacity: int) -> int:
    if type(capacity) is not int or capacity < 0:
        raise ValueError(f"capacity must be a non-negative integer, got {capacity!r}")
    return capacity


def _validate_ttl(ttl: float) -> float:
    if not ttl > 0:
        raise ValueError(f"ttl must be greater than 0, got {ttl!r}")
    return ttl


def _monotonic(clock: Clock) -> Clock:
    """Wrap clock so that its readings never decrease."""
    latest = float("-inf")

    def read() -> float:
        nonlocal latest
        latest = max(latest, clock())
        return latest

    return read


class LRUCache:
    """Fixed-capacity cache that evicts the least recently used key."""

    def __init__(self, capacity: int) -> None:
        self.capacity = _validate_capacity(capacity)
        self._entries: dict[int, _Entry] = {}
        self._recency = _RecencyList()

    def get(self, key: int) -> int:
        entry = self._entries.get(key)
        if entry is None:
            return NOT_FOUND
        self._recency.touch(entry)
        return entry.value

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        entry = self._entries.get(key)
        if entry is not None:
            entry.value = value
            self._recency.touch(entry)
            return
        if len(self._entries) >= self.capacity:
            victim = self._recency.oldest()
            self._recency.remove(victim)
            del self._entries[victim.key]
        entry = _Entry(key, value)
        self._entries[key] = entry
        self._recency.push_newest(entry)

    def __len__(self) -> int:
        return len(self._entries)

    def items(self) -> list[tuple[int, int]]:
        """Return (key, value) pairs from least to most recently used."""
        return [(entry.key, entry.value) for entry in self._recency]


class TTLCache:
    """LRU cache in which every entry carries its own lifetime.

    A min-heap of expiry times lets put reclaim expired entries before it evicts a live
    one. get is O(1) and put is O(log capacity) amortized.
    """

    def __init__(self, capacity: int, default_ttl: float, clock: Clock = time.monotonic) -> None:
        self.capacity = _validate_capacity(capacity)
        self.default_ttl = _validate_ttl(default_ttl)
        self._now = _monotonic(clock)
        self._entries: dict[int, _Entry] = {}
        self._recency = _RecencyList()
        self._heap: list[tuple[float, int, int]] = []  # (expires_at, version, key)
        self._version = 0

    def get(self, key: int) -> int:
        entry = self._entries.get(key)
        if entry is None:
            return NOT_FOUND
        if self._now() >= entry.expires_at:
            self._delete(entry)
            return NOT_FOUND
        self._recency.touch(entry)
        return entry.value

    def put(self, key: int, value: int, ttl: float | None = None) -> None:
        lifetime = self.default_ttl if ttl is None else _validate_ttl(ttl)
        if self.capacity == 0:
            return
        now = self._now()
        entry = self._entries.get(key)
        if entry is None:
            if len(self._entries) >= self.capacity:
                self._remove_expired(now)
            if len(self._entries) >= self.capacity:
                self._delete(self._recency.oldest())
            entry = _Entry(key)
            self._entries[key] = entry
            self._recency.push_newest(entry)
        else:
            self._recency.touch(entry)
        self._version += 1
        entry.value = value
        entry.expires_at = now + lifetime
        entry.version = self._version
        heapq.heappush(self._heap, (entry.expires_at, entry.version, key))
        self._compact_heap()

    def __len__(self) -> int:
        """Return the number of live entries."""
        self._remove_expired(self._now())
        return len(self._entries)

    def items(self) -> list[tuple[int, int]]:
        """Return live (key, value) pairs from least to most recently used."""
        self._remove_expired(self._now())
        return [(entry.key, entry.value) for entry in self._recency]

    def _delete(self, entry: _Entry) -> None:
        self._recency.remove(entry)
        del self._entries[entry.key]

    def _remove_expired(self, now: float) -> None:
        while self._heap and self._heap[0][0] < now:
            _, version, key = heapq.heappop(self._heap)
            entry = self._entries.get(key)
            if entry is not None and entry.version == version:
                self._delete(entry)

    def _compact_heap(self) -> None:
        """Rebuild the heap once records of overwritten or deleted entries dominate it."""
        if len(self._heap) > 2 * len(self._entries) + 16:
            self._heap = [(e.expires_at, e.version, e.key) for e in self._entries.values()]
            heapq.heapify(self._heap)


class UniformTTLCache:
    """LRU cache with one lifetime for all entries, in O(1) amortized time per call.

    With a single lifetime, entries expire in the order they were written. An OrderedDict
    in write order therefore takes the place of the heap.
    """

    def __init__(self, capacity: int, ttl: float, clock: Clock = time.monotonic) -> None:
        self.capacity = _validate_capacity(capacity)
        self.ttl = _validate_ttl(ttl)
        self._now = _monotonic(clock)
        self._entries: dict[int, _Entry] = {}
        self._recency = _RecencyList()
        self._expiry: OrderedDict[int, float] = OrderedDict()  # key -> expires_at

    def get(self, key: int) -> int:
        self._remove_expired(self._now())
        entry = self._entries.get(key)
        if entry is None:
            return NOT_FOUND
        self._recency.touch(entry)
        return entry.value

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        now = self._now()
        self._remove_expired(now)
        entry = self._entries.get(key)
        if entry is None:
            if len(self._entries) >= self.capacity:
                self._delete(self._recency.oldest())
            entry = _Entry(key)
            self._entries[key] = entry
            self._recency.push_newest(entry)
        else:
            self._recency.touch(entry)
        entry.value = value
        self._expiry[key] = now + self.ttl
        self._expiry.move_to_end(key)

    def __len__(self) -> int:
        """Return the number of live entries."""
        self._remove_expired(self._now())
        return len(self._entries)

    def items(self) -> list[tuple[int, int]]:
        """Return live (key, value) pairs from least to most recently used."""
        self._remove_expired(self._now())
        return [(entry.key, entry.value) for entry in self._recency]

    def _delete(self, entry: _Entry) -> None:
        self._recency.remove(entry)
        del self._entries[entry.key]
        del self._expiry[entry.key]

    def _remove_expired(self, now: float) -> None:
        while self._expiry:
            key = next(iter(self._expiry))
            if self._expiry[key] > now:
                break
            self._delete(self._entries[key])


class LFUCache:
    """Cache that evicts the least frequently used key, oldest use first on a tie.

    Keys are grouped into one recency-ordered bucket per use count, and the lowest count
    is tracked, so get and put are O(1) on average.
    """

    def __init__(self, capacity: int) -> None:
        self.capacity = _validate_capacity(capacity)
        self._values: dict[int, int] = {}
        self._counts: dict[int, int] = {}
        self._buckets: dict[int, OrderedDict[int, None]] = {}
        self._min_count = 0

    def get(self, key: int) -> int:
        if key not in self._values:
            return NOT_FOUND
        self._record_use(key)
        return self._values[key]

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        if key in self._values:
            self._values[key] = value
            self._record_use(key)
            return
        if len(self._values) >= self.capacity:
            self._evict()
        self._values[key] = value
        self._counts[key] = 1
        self._buckets.setdefault(1, OrderedDict())[key] = None
        self._min_count = 1

    def __len__(self) -> int:
        return len(self._values)

    def use_count(self, key: int) -> int:
        """Return the use count of key, or 0 when it is absent."""
        return self._counts.get(key, 0)

    def _record_use(self, key: int) -> None:
        """Move key from its current bucket to the newest end of the next one."""
        count = self._counts[key]
        bucket = self._buckets[count]
        del bucket[key]
        if not bucket:
            del self._buckets[count]
        if count == self._min_count:
            self._min_count = count + 1
        self._counts[key] = count + 1
        self._buckets.setdefault(count + 1, OrderedDict())[key] = None

    def _evict(self) -> None:
        bucket = self._buckets[self._min_count]
        victim, _ = bucket.popitem(last=False)
        if not bucket:
            del self._buckets[self._min_count]
        del self._values[victim]
        del self._counts[victim]


class IndexedDeque:
    """Double-ended queue with O(1) access by index, stored in a circular buffer.

    The buffer doubles when it is full and halves when it is sparse, which keeps pushes
    and pops at O(1) amortized time and memory proportional to the number of items.
    """

    _MIN_SLOTS = 8

    def __init__(self) -> None:
        self._buffer: list[Any] = [None] * self._MIN_SLOTS
        self._head = 0
        self._size = 0

    def lpush(self, value: Any) -> None:
        self._reserve_slot()
        self._head = (self._head - 1) % len(self._buffer)
        self._buffer[self._head] = value
        self._size += 1

    def rpush(self, value: Any) -> None:
        self._reserve_slot()
        self._buffer[self._slot(self._size)] = value
        self._size += 1

    def lpop(self) -> Any:
        if self._size == 0:
            raise ValueError("lpop from an empty list")
        value = self._buffer[self._head]
        self._buffer[self._head] = None
        self._head = self._slot(1)
        self._size -= 1
        self._release_slots()
        return value

    def rpop(self) -> Any:
        if self._size == 0:
            raise ValueError("rpop from an empty list")
        slot = self._slot(self._size - 1)
        value = self._buffer[slot]
        self._buffer[slot] = None
        self._size -= 1
        self._release_slots()
        return value

    def at(self, index: int) -> Any:
        """Return the item at index, counted from 0 at the left end."""
        if index < 0 or index >= self._size:
            raise ValueError(f"index {index} is out of range for {self._size} items")
        return self._buffer[self._slot(index)]

    def __len__(self) -> int:
        return self._size

    def _slot(self, offset: int) -> int:
        return (self._head + offset) % len(self._buffer)

    def _reserve_slot(self) -> None:
        if self._size == len(self._buffer):
            self._resize(len(self._buffer) * 2)

    def _release_slots(self) -> None:
        half = len(self._buffer) // 2
        if half >= self._MIN_SLOTS and self._size <= half:
            self._resize(half)

    def _resize(self, slots: int) -> None:
        items = [self._buffer[self._slot(i)] for i in range(self._size)]
        self._buffer = items + [None] * (slots - self._size)
        self._head = 0


class LockedLRUCache:
    """LRU cache that is safe to share between threads, guarded by a single lock."""

    def __init__(self, capacity: int) -> None:
        self._cache = LRUCache(capacity)
        self._lock = threading.Lock()

    def get(self, key: int) -> int:
        with self._lock:
            return self._cache.get(key)

    def put(self, key: int, value: int) -> None:
        with self._lock:
            self._cache.put(key, value)

    def __len__(self) -> int:
        with self._lock:
            return len(self._cache)

    def items(self) -> list[tuple[int, int]]:
        """Return a consistent snapshot from least to most recently used."""
        with self._lock:
            return self._cache.items()


class StripedLRUCache:
    """LRU cache split into independently locked shards to reduce contention."""

    def __init__(self, capacity: int, stripes: int) -> None:
        _validate_capacity(capacity)
        if type(stripes) is not int or not 1 <= stripes <= capacity:
            raise ValueError("stripes must be an integer between 1 and capacity")
        base, remainder = divmod(capacity, stripes)
        self._shards = [LockedLRUCache(base + (i < remainder)) for i in range(stripes)]

    def get(self, key: int) -> int:
        return self._shard_for(key).get(key)

    def put(self, key: int, value: int) -> None:
        self._shard_for(key).put(key, value)

    def __len__(self) -> int:
        return sum(len(shard) for shard in self._shards)

    def _shard_for(self, key: int) -> LockedLRUCache:
        return self._shards[hash(key) % len(self._shards)]


class Cache(Protocol):
    """The two calls that hit_ratio needs."""

    def get(self, key: int) -> int: ...

    def put(self, key: int, value: int) -> None: ...


def hit_ratio(cache: Cache, requests: Iterable[int]) -> float:
    """Replay requests, load every missed key, and return the fraction of hits."""
    hits = 0
    total = 0
    for key in requests:
        total += 1
        if cache.get(key) == NOT_FOUND:
            cache.put(key, 0)
        else:
            hits += 1
    return hits / total if total else 0.0


_INTEGER = re.compile(r"-?[0-9]+")


def _parse_int(word: str) -> int:
    if _INTEGER.fullmatch(word) is None:
        raise ValueError(f"expected an integer, got {word!r}")
    return int(word)


def run_commands(text: str) -> str:
    """Run the console form and return the output of each get on its own line."""
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or len(rows[0]) != 2:
        raise ValueError("the first line must be: capacity number_of_calls")
    capacity, expected = map(_parse_int, rows[0])
    calls = rows[1:]
    if len(calls) != expected:
        raise ValueError(f"expected {expected} calls, got {len(calls)}")
    cache = LRUCache(capacity)
    output: list[str] = []
    for name, *arguments in calls:
        numbers = [_parse_int(word) for word in arguments]
        if name == "get" and len(numbers) == 1:
            output.append(str(cache.get(numbers[0])))
        elif name == "put" and len(numbers) == 2:
            cache.put(numbers[0], numbers[1])
        else:
            raise ValueError(f"unknown call: {name} with {len(numbers)} arguments")
    return "\n".join(output)


if __name__ == "__main__":
    print(run_commands(sys.stdin.read()))
