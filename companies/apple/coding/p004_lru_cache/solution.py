"""Fixed-capacity caches: the exact base version, low-write versions and thread-safe versions."""
from __future__ import annotations

import json
import threading
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager

MISSING = -1  # get returns this for an absent key


def _check_at_least(name: str, number: int, low: int) -> None:
    """Reject bools, non-integers and integers below `low`."""
    if isinstance(number, bool) or not isinstance(number, int) or number < low:
        raise ValueError(f"{name} must be an integer of at least {low}, got {number!r}")


class _Node:
    __slots__ = ("key", "value", "prev", "next", "refreshed_at")

    def __init__(self, key: int = -1, value: int = -1) -> None:
        self.key = key
        self.value = value
        self.prev: _Node = self
        self.next: _Node = self
        self.refreshed_at = 0  # used only by IntervalLowWriteCache


class LRUCache:
    """A cache of at most `capacity` pairs that evicts the least recently used key."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache. Raise ValueError unless capacity is a positive integer."""
        _check_at_least("capacity", capacity, 1)
        self._capacity = capacity
        self._nodes: dict[int, _Node] = {}
        # One sentinel closes the list into a ring, so no link is ever None.
        # sentinel.next is the least recently used node, sentinel.prev the most recent.
        self._sentinel = _Node()

    def get(self, key: int) -> int:
        """Return the value and count the call as a use, or return -1 if key is absent."""
        _check_at_least("key", key, 0)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._move_to_recent(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        """Insert or update the pair as a use of key. Evict one key if the size passes capacity."""
        _check_at_least("key", key, 0)
        _check_at_least("value", value, 0)
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._move_to_recent(node)
            return
        if len(self._nodes) == self._capacity:
            oldest = self._sentinel.next
            self._unlink(oldest)
            del self._nodes[oldest.key]
        node = _Node(key, value)
        self._nodes[key] = node
        self._link_as_recent(node)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        return len(self._nodes)

    def _move_to_recent(self, node: _Node) -> None:
        self._unlink(node)
        self._link_as_recent(node)

    @staticmethod
    def _unlink(node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _link_as_recent(self, node: _Node) -> None:
        last = self._sentinel.prev
        last.next = node
        node.prev = last
        node.next = self._sentinel
        self._sentinel.prev = node


# ---------------------------------------------------------------- fewer writes

class ExactLowWriteCache(LRUCache):
    """A cache with the same answers as LRUCache and fewer changes to the eviction order."""

    def __init__(self, capacity: int, max_pending_hits: int) -> None:
        """Create an empty cache in which fewer than max_pending_hits hits may be unapplied
        when a call returns. Raise ValueError unless both numbers are positive integers."""
        super().__init__(capacity)
        _check_at_least("max_pending_hits", max_pending_hits, 1)
        self._max_pending = max_pending_hits
        self._pending: list[_Node] = []
        self._moves = 0

    @property
    def recency_moves(self) -> int:
        """Return how many single-entry updates to the eviction order hits have caused."""
        return self._moves

    def get(self, key: int) -> int:
        """Return the value and count the call as a use, or return -1 if key is absent."""
        _check_at_least("key", key, 0)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._pending.append(node)
        if len(self._pending) >= self._max_pending:
            self._apply_pending()
        return node.value

    def put(self, key: int, value: int) -> None:
        """Insert or update the pair with the same result as LRUCache.put."""
        # A put changes the order and may evict, so the order must be exact first.
        self._apply_pending()
        super().put(key, value)

    def _apply_pending(self) -> None:
        # Only the last use of each node matters. The first fromkeys pass runs from the
        # newest use to the oldest, and the second reversal restores time order.
        newest_first = dict.fromkeys(reversed(self._pending))
        for node in reversed(newest_first):
            self._move_to_recent(node)
            self._moves += 1
        self._pending.clear()


class IntervalLowWriteCache(LRUCache):
    """A cache in which a hit refreshes a key only if its last refresh is old enough.

    Every get and put is one tick, and misses count too. Every put refreshes its key.
    A hit refreshes its key only when at least refresh_gap ticks have passed since the
    last refresh of that key. The key with the oldest refresh is evicted."""

    def __init__(self, capacity: int, refresh_gap: int) -> None:
        """Create an empty cache. Raise ValueError unless both numbers are positive integers."""
        super().__init__(capacity)
        _check_at_least("refresh_gap", refresh_gap, 1)
        self._gap = refresh_gap
        self._tick = 0
        self._moves = 0

    @property
    def recency_moves(self) -> int:
        """Return how many hits refreshed their key."""
        return self._moves

    def get(self, key: int) -> int:
        """Return the value, or -1 if key is absent. Refresh key only as the class rule says."""
        _check_at_least("key", key, 0)
        self._tick += 1
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        if self._tick - node.refreshed_at >= self._gap:
            self._move_to_recent(node)
            node.refreshed_at = self._tick
            self._moves += 1
        return node.value

    def put(self, key: int, value: int) -> None:
        """Insert or update the pair and refresh key. Evict one key if the size passes capacity."""
        _check_at_least("key", key, 0)
        _check_at_least("value", value, 0)
        self._tick += 1
        super().put(key, value)
        self._nodes[key].refreshed_at = self._tick


class RoughOrderCache:
    """A cache in which a hit never changes the eviction order.

    Entries wait in a line, and a new entry joins at the back as not used. A hit or an
    update records that the entry was used. When room is needed, the front entry is
    judged. If it was used, that record is cleared and the entry goes to the back.
    Otherwise it is evicted. Judging repeats until one entry is evicted."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache. Raise ValueError unless capacity is a positive integer."""
        _check_at_least("capacity", capacity, 1)
        self._capacity = capacity
        self._slot_of: dict[int, int] = {}
        # Parallel arrays form a ring. The hand points at the front of the line.
        self._keys: list[int] = []
        self._values: list[int] = []
        self._used: list[bool] = []
        self._hand = 0

    def get(self, key: int) -> int:
        """Return the value and record the use, or return -1 if key is absent."""
        _check_at_least("key", key, 0)
        slot = self._slot_of.get(key)
        if slot is None:
            return MISSING
        if not self._used[slot]:  # a hot entry is written once, then only read
            self._used[slot] = True
        return self._values[slot]

    def put(self, key: int, value: int) -> None:
        """Insert the pair, or update it and record the use. Evict one entry if needed."""
        _check_at_least("key", key, 0)
        _check_at_least("value", value, 0)
        slot = self._slot_of.get(key)
        if slot is not None:
            self._values[slot] = value
            self._used[slot] = True
            return
        if len(self._keys) < self._capacity:
            self._slot_of[key] = len(self._keys)
            self._keys.append(key)
            self._values.append(value)
            self._used.append(False)
            return
        while self._used[self._hand]:
            self._used[self._hand] = False
            self._advance()
        slot = self._hand
        del self._slot_of[self._keys[slot]]
        self._slot_of[key] = slot
        self._keys[slot] = key
        self._values[slot] = value
        self._advance()  # the new entry is now the last one the hand will reach

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        return len(self._slot_of)

    def _advance(self) -> None:
        self._hand = (self._hand + 1) % self._capacity


# ---------------------------------------------------------------- many threads

class ThreadSafeLRUCache:
    """A cache that many threads may share, with the exact eviction order of LRUCache.

    Every call takes effect as if the calls ran one at a time."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache. Raise ValueError unless capacity is a positive integer."""
        self._cache = LRUCache(capacity)
        self._lock = threading.Lock()

    def get(self, key: int) -> int:
        """Return the value and count the call as a use, or return -1 if key is absent."""
        with self._lock:  # a hit changes the order, so a read needs the lock too
            return self._cache.get(key)

    def put(self, key: int, value: int) -> None:
        """Insert or update the pair as a use of key. Evict one key if the size passes capacity."""
        with self._lock:
            self._cache.put(key, value)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        with self._lock:
            return len(self._cache)


class PartitionedCache:
    """A cache that many threads may share, split into independent parts.

    Key k belongs to part k % parts. Part i holds capacity // parts pairs, plus one more
    when i < capacity % parts. Each part evicts its own least recently used key. A call on
    one part never waits for a call on another part."""

    def __init__(self, capacity: int, parts: int) -> None:
        """Create an empty cache. Raise ValueError unless 1 <= parts <= capacity."""
        _check_at_least("capacity", capacity, 1)
        _check_at_least("parts", parts, 1)
        if parts > capacity:
            raise ValueError("parts must not exceed capacity, or a part could hold nothing")
        share, extra = divmod(capacity, parts)
        self._parts = [ThreadSafeLRUCache(share + (i < extra)) for i in range(parts)]

    def get(self, key: int) -> int:
        """Return the value and count the call as a use, or return -1 if key is absent."""
        return self._part(key).get(key)

    def put(self, key: int, value: int) -> None:
        """Insert or update the pair. Evict one key of the same part if that part is too full."""
        self._part(key).put(key, value)

    def __len__(self) -> int:
        """Return the number of stored pairs. The count is exact when no put is running."""
        return sum(len(part) for part in self._parts)

    def _part(self, key: int) -> ThreadSafeLRUCache:
        _check_at_least("key", key, 0)
        return self._parts[key % len(self._parts)]


class _ReadWriteLock:
    """Many readers or one writer. A waiting writer holds back new readers."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._readers = 0
        self._writing = False
        self._writers_waiting = 0

    @contextmanager
    def read(self) -> Iterator[None]:
        with self._condition:
            while self._writing or self._writers_waiting:
                self._condition.wait()
            self._readers += 1
        try:
            yield
        finally:
            with self._condition:
                self._readers -= 1
                if self._readers == 0:
                    self._condition.notify_all()

    @contextmanager
    def write(self) -> Iterator[None]:
        with self._condition:
            self._writers_waiting += 1
            try:
                while self._writing or self._readers:
                    self._condition.wait()
                self._writing = True
            finally:
                self._writers_waiting -= 1
        try:
            yield
        finally:
            with self._condition:
                self._writing = False
                self._condition.notify_all()


class OverlappingReadCache:
    """A cache that many threads may share, with the eviction rule of RoughOrderCache.

    Any number of get calls may run at the same time. A put never overlaps another call."""

    def __init__(self, capacity: int) -> None:
        """Create an empty cache. Raise ValueError unless capacity is a positive integer."""
        self._cache = RoughOrderCache(capacity)
        self._lock = _ReadWriteLock()

    def get(self, key: int) -> int:
        """Return the value and record the use, or return -1 if key is absent."""
        # Readers only store True in a flag, so two readers cannot undo each other.
        # Only a put clears flags, and a put runs alone.
        with self._lock.read():
            return self._cache.get(key)

    def put(self, key: int, value: int) -> None:
        """Insert the pair, or update it and record the use. Evict one entry if needed."""
        with self._lock.write():
            self._cache.put(key, value)

    def __len__(self) -> int:
        """Return the number of stored pairs."""
        with self._lock.read():
            return len(self._cache)


# ---------------------------------------------------------------- test format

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
