"""LRU cache toolkit: an exact cache, low-write variants and thread-safe variants.

LRUCache pairs a hash map with a doubly linked list, so get and put run in O(1) average
time. The other classes trade eviction accuracy or lock contention against that baseline.
"""
from __future__ import annotations

import json
import threading
from collections import OrderedDict
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager

MISSING = -1


def _require_int(name: str, number: int, minimum: int) -> None:
    """Raise ValueError unless number is a plain integer of at least minimum."""
    if isinstance(number, bool) or not isinstance(number, int) or number < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {number!r}")


class _Node:
    """A doubly linked list node that holds one key and value pair."""

    __slots__ = ("key", "value", "prev", "next", "refreshed_at")

    def __init__(self, key: int = -1, value: int = -1) -> None:
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None
        self.refreshed_at = 0


class LRUCache:
    """A fixed-size cache that evicts the least recently used key."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache for at most capacity pairs."""
        _require_int("capacity", capacity, 1)
        self._capacity = capacity
        self._nodes: dict[int, _Node] = {}
        # Dummy head and tail nodes. The least recently used node follows the head.
        self._head = _Node()
        self._tail = _Node()
        self._head.next = self._tail
        self._tail.prev = self._head

    def get(self, key: int) -> int:
        """Return the value for key and mark it as recently used, or return -1."""
        _require_int("key", key, 0)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._touch(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        """Insert or update a pair, and evict the least recently used key when full."""
        _require_int("key", key, 0)
        _require_int("value", value, 0)
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._touch(node)
            return
        if len(self._nodes) >= self._capacity:
            victim = self._head.next
            self._remove(victim)
            del self._nodes[victim.key]
        node = _Node(key, value)
        self._nodes[key] = node
        self._append(node)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        return len(self._nodes)

    def _touch(self, node: _Node) -> None:
        self._remove(node)
        self._append(node)

    def _remove(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _append(self, node: _Node) -> None:
        last = self._tail.prev
        last.next = node
        node.prev = last
        node.next = self._tail
        self._tail.prev = node


class ExactLowWriteCache(LRUCache):
    """An LRU cache that buffers hits and applies them to the eviction order in batches.

    The buffer is flushed when it is full and before every put, so the answers match
    LRUCache while repeated hits on one key cost a single list update."""

    def __init__(self, capacity: int, max_pending_hits: int) -> None:
        """Create an empty cache that buffers fewer than max_pending_hits hits."""
        super().__init__(capacity)
        _require_int("max_pending_hits", max_pending_hits, 1)
        self._max_pending_hits = max_pending_hits
        self._pending: list[_Node] = []
        self._recency_moves = 0

    @property
    def recency_moves(self) -> int:
        """Return the number of list updates caused by hits."""
        return self._recency_moves

    def get(self, key: int) -> int:
        """Return the value for key and record the hit, or return -1."""
        _require_int("key", key, 0)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._pending.append(node)
        if len(self._pending) >= self._max_pending_hits:
            self._flush()
        return node.value

    def put(self, key: int, value: int) -> None:
        """Apply the buffered hits, then insert or update the pair."""
        self._flush()
        super().put(key, value)

    def _flush(self) -> None:
        """Apply the buffered hits in time order, moving each distinct node once."""
        for node in dict.fromkeys(self._pending):
            self._touch(node)
            self._recency_moves += 1
        self._pending.clear()


class IntervalLowWriteCache(LRUCache):
    """An LRU cache that refreshes a key on a hit only when its last refresh is old.

    Each get and put advances a logical clock by one tick. A put always refreshes its
    key, and a hit refreshes its key once refresh_gap ticks have passed."""

    def __init__(self, capacity: int, refresh_gap: int) -> None:
        """Create an empty cache with the given refresh interval in ticks."""
        super().__init__(capacity)
        _require_int("refresh_gap", refresh_gap, 1)
        self._refresh_gap = refresh_gap
        self._tick = 0
        self._recency_moves = 0

    @property
    def recency_moves(self) -> int:
        """Return the number of hits that refreshed their key."""
        return self._recency_moves

    def get(self, key: int) -> int:
        """Return the value for key, refreshing it when it is due, or return -1."""
        _require_int("key", key, 0)
        self._tick += 1
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        if self._tick - node.refreshed_at >= self._refresh_gap:
            self._touch(node)
            node.refreshed_at = self._tick
            self._recency_moves += 1
        return node.value

    def put(self, key: int, value: int) -> None:
        """Insert or update the pair and refresh its key."""
        self._tick += 1
        super().put(key, value)
        self._nodes[key].refreshed_at = self._tick


class _Entry:
    """A stored value and its reference bit."""

    __slots__ = ("value", "used")

    def __init__(self, value: int) -> None:
        self.value = value
        self.used = False


class RoughOrderCache:
    """A second-chance (CLOCK) cache in which a hit only sets a reference bit."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache for at most capacity pairs."""
        _require_int("capacity", capacity, 1)
        self._capacity = capacity
        self._line: OrderedDict[int, _Entry] = OrderedDict()

    def get(self, key: int) -> int:
        """Return the value for key and set its reference bit, or return -1."""
        _require_int("key", key, 0)
        entry = self._line.get(key)
        if entry is None:
            return MISSING
        entry.used = True
        return entry.value

    def put(self, key: int, value: int) -> None:
        """Insert or update a pair, and evict by the second-chance rule when full."""
        _require_int("key", key, 0)
        _require_int("value", value, 0)
        entry = self._line.get(key)
        if entry is not None:
            entry.value = value
            entry.used = True
            return
        if len(self._line) >= self._capacity:
            self._evict()
        self._line[key] = _Entry(value)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        return len(self._line)

    def _evict(self) -> None:
        while True:
            key, entry = next(iter(self._line.items()))
            if not entry.used:
                del self._line[key]
                return
            entry.used = False
            self._line.move_to_end(key)


class ThreadSafeLRUCache:
    """An exact LRU cache that is safe to share between threads."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache for at most capacity pairs."""
        self._cache = LRUCache(capacity)
        self._lock = threading.Lock()

    def get(self, key: int) -> int:
        """Return the value for key and mark it as recently used, or return -1."""
        with self._lock:
            return self._cache.get(key)

    def put(self, key: int, value: int) -> None:
        """Insert or update a pair, and evict the least recently used key when full."""
        with self._lock:
            self._cache.put(key, value)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        with self._lock:
            return len(self._cache)


class PartitionedCache:
    """A sharded LRU cache in which each part has its own lock and eviction order.

    Key k is stored in part k % parts, so calls on different parts never contend."""

    def __init__(self, capacity: int, parts: int) -> None:
        """Create an empty cache and divide capacity evenly between the parts."""
        _require_int("capacity", capacity, 1)
        _require_int("parts", parts, 1)
        if parts > capacity:
            raise ValueError("parts must not exceed capacity")
        part_capacity = (capacity + parts - 1) // parts
        self._parts = [ThreadSafeLRUCache(part_capacity) for _ in range(parts)]

    def get(self, key: int) -> int:
        """Return the value for key and mark it as recently used, or return -1."""
        return self._part_for(key).get(key)

    def put(self, key: int, value: int) -> None:
        """Insert or update a pair in the part that owns the key."""
        self._part_for(key).put(key, value)

    def __len__(self) -> int:
        """Return the total number of stored pairs."""
        return sum(len(part) for part in self._parts)

    def _part_for(self, key: int) -> ThreadSafeLRUCache:
        _require_int("key", key, 0)
        return self._parts[key % len(self._parts)]


class _ReadWriteLock:
    """A lock for many readers or one writer, with priority for waiting writers."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._active_readers = 0
        self._waiting_writers = 0
        self._writer_active = False

    @contextmanager
    def read(self) -> Iterator[None]:
        """Hold the lock in shared mode."""
        with self._condition:
            self._condition.wait_for(
                lambda: not self._writer_active and self._waiting_writers == 0)
            self._active_readers += 1
        try:
            yield
        finally:
            with self._condition:
                self._active_readers -= 1
                if self._active_readers == 0:
                    self._condition.notify_all()

    @contextmanager
    def write(self) -> Iterator[None]:
        """Hold the lock in exclusive mode."""
        with self._condition:
            self._waiting_writers += 1
            try:
                self._condition.wait_for(
                    lambda: not self._writer_active and self._active_readers == 0)
                self._writer_active = True
            finally:
                self._waiting_writers -= 1
        try:
            yield
        finally:
            with self._condition:
                self._writer_active = False
                self._condition.notify_all()


class OverlappingReadCache:
    """A second-chance cache in which reads run concurrently and writes run alone."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache for at most capacity pairs."""
        self._cache = RoughOrderCache(capacity)
        self._lock = _ReadWriteLock()

    def get(self, key: int) -> int:
        """Return the value for key and set its reference bit, or return -1."""
        with self._lock.read():
            return self._cache.get(key)

    def put(self, key: int, value: int) -> None:
        """Insert or update a pair, and evict by the second-chance rule when full."""
        with self._lock.write():
            self._cache.put(key, value)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        with self._lock.read():
            return len(self._cache)


def run_operations(
    capacity: int,
    operations: Sequence[Sequence[object]],
    make_cache: Callable[[int], object] = LRUCache,
) -> list[int | None]:
    """Run ["get", key] and ["put", key, value] in order on make_cache(capacity).

    Return one result per operation: None for a put and the returned value for a get.
    Raise ValueError for an operation of any other shape."""
    cache = make_cache(capacity)
    results: list[int | None] = []
    for operation in operations:
        match operation:
            case ["get", key]:
                results.append(cache.get(key))
            case ["put", key, value]:
                cache.put(key, value)
                results.append(None)
            case _:
                raise ValueError(f"unknown operation: {operation!r}")
    return results


def run_json(text: str) -> str:
    """Run a JSON object with "capacity" and "operations", and return the JSON result array."""
    payload = json.loads(text)
    return json.dumps(run_operations(payload["capacity"], payload["operations"]))
