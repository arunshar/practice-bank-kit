"""b003: LRU cache, with expiry, LFU, thread-safe and double-ended-list extensions.

The base answer is LRUCache: a hash map from key to node, plus a hand-written doubly
linked list that keeps the nodes in recency order. The variants reuse the same list.
"""
from __future__ import annotations

import heapq
import re
import sys
import threading
import time
from typing import Any, Callable, Iterable, Iterator, Protocol

MISSING = -1  # The value that get returns for an absent key.


# --------------------------------------------------------------------------------------
# Shared building blocks
# --------------------------------------------------------------------------------------
class _Node:
    """One cache entry, and one link of a doubly linked list."""

    __slots__ = ("key", "value", "prev", "next", "count", "expires_at", "twin")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None
        self.count = 1              # Used by LFUCache only.
        self.expires_at = 0.0       # Used by the two expiry caches only.
        self.twin: _Node | None = None  # Used by UniformTTLCache only.


class _LinkedList:
    """Doubly linked list with two dummy nodes. The front is the oldest end.

    The dummies mean that every real node has a neighbor on both sides, so the
    pointer code needs no special case for an empty list or for an end node.
    """

    __slots__ = ("head", "tail")

    def __init__(self) -> None:
        self.head = _Node()
        self.tail = _Node()
        self.head.next = self.tail
        self.tail.prev = self.head

    def append(self, node: _Node) -> None:
        """Link node just before the tail dummy, which is the newest position."""
        last = self.tail.prev
        last.next = node
        node.prev = last
        node.next = self.tail
        self.tail.prev = node

    @staticmethod
    def unlink(node: _Node) -> None:
        """Join the two neighbors of node to each other."""
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None  # A second unlink now fails loudly.

    def move_to_newest(self, node: _Node) -> None:
        self.unlink(node)
        self.append(node)

    def oldest(self) -> _Node | None:
        first = self.head.next
        return None if first is self.tail else first

    def __iter__(self) -> Iterator[_Node]:
        node = self.head.next
        while node is not self.tail:
            yield node
            node = node.next


def _check_capacity(capacity: int) -> int:
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError(f"capacity must be an integer of 0 or more, got {capacity!r}")
    return capacity


def _check_ttl(ttl: float) -> float:
    if not ttl > 0:  # Written this way so that NaN is refused too.
        raise ValueError(f"ttl must be positive, got {ttl!r}")
    return ttl


class _ForwardClock:
    """Wrap a clock so that the readings never go backward."""

    def __init__(self, clock: Callable[[], float]) -> None:
        self._clock = clock
        self._latest = float("-inf")

    def now(self) -> float:
        self._latest = max(self._latest, self._clock())
        return self._latest


# --------------------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------------------
class LRUCache:
    """Base problem: fixed capacity, and the least recently used key leaves first.

    get and put take O(1) average time. A capacity of 0 stores nothing.
    """

    def __init__(self, capacity: int) -> None:
        self.capacity = _check_capacity(capacity)
        self._nodes: dict[int, _Node] = {}
        self._order = _LinkedList()  # Least recent at the front.

    def get(self, key: int) -> int:
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.move_to_newest(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        node = self._nodes.get(key)
        if node is not None:  # An update never changes the size, so nothing leaves.
            node.value = value
            self._order.move_to_newest(node)
            return
        if self.capacity == 0:
            return
        if len(self._nodes) == self.capacity:
            victim = self._order.oldest()
            self._order.unlink(victim)
            del self._nodes[victim.key]  # This line is why a node stores its key.
        node = _Node(key, value)
        self._nodes[key] = node
        self._order.append(node)

    def __len__(self) -> int:
        return len(self._nodes)

    def items(self) -> list[tuple[int, int]]:
        """Ordered walk: (key, value) pairs from least to most recent.

        It returns a copy, and it does not count as a use of any key.
        """
        return [(node.key, node.value) for node in self._order]


# --------------------------------------------------------------------------------------
# Variant 1: expiry with a separate lifetime for each entry
# --------------------------------------------------------------------------------------
class TTLCache:
    """Variant 1: an LRU cache whose entries expire, each with its own lifetime.

    An entry written at time t with lifetime d is live while now < t + d. A put restarts
    the lifetime, and a get does not. get is O(1). put is O(log capacity) amortized, because a
    min-heap finds the expired entries before any live entry is evicted.
    """

    def __init__(self, capacity: int, default_ttl: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.capacity = _check_capacity(capacity)
        self.default_ttl = _check_ttl(default_ttl)
        self._clock = _ForwardClock(clock)
        self._nodes: dict[int, _Node] = {}
        self._order = _LinkedList()
        # Records are (expires_at, serial, node). A record is stale once its node has
        # left the cache or has a new expiry. The serial stops ties comparing nodes.
        self._heap: list[tuple[float, int, _Node]] = []
        self._serial = 0

    def get(self, key: int) -> int:
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        if node.expires_at <= self._clock.now():
            self._drop(node)  # Lazy expiry.
            return MISSING
        self._order.move_to_newest(node)
        return node.value

    def put(self, key: int, value: int, ttl: float | None = None) -> None:
        ttl = self.default_ttl if ttl is None else _check_ttl(ttl)
        if self.capacity == 0:
            return
        now = self._clock.now()
        node = self._nodes.get(key)
        if node is None:
            if len(self._nodes) == self.capacity:
                self._purge(now)  # Dead entries must leave before any live one does.
            if len(self._nodes) == self.capacity:
                self._drop(self._order.oldest())
            node = _Node(key)
            self._nodes[key] = node
            self._order.append(node)
        else:
            self._order.move_to_newest(node)
        node.value = value
        node.expires_at = now + ttl
        self._push(node)

    def __len__(self) -> int:
        """Number of live entries."""
        self._purge(self._clock.now())
        return len(self._nodes)

    def items(self) -> list[tuple[int, int]]:
        """Live (key, value) pairs from least to most recent."""
        self._purge(self._clock.now())
        return [(node.key, node.value) for node in self._order]

    def _drop(self, node: _Node) -> None:
        self._order.unlink(node)
        del self._nodes[node.key]

    def _is_current(self, expires_at: float, node: _Node) -> bool:
        return self._nodes.get(node.key) is node and node.expires_at == expires_at

    def _purge(self, now: float) -> None:
        """Remove every expired entry, and skip the stale records on the way."""
        while self._heap and self._heap[0][0] <= now:
            expires_at, _, node = heapq.heappop(self._heap)
            if self._is_current(expires_at, node):
                self._drop(node)

    def _push(self, node: _Node) -> None:
        self._serial += 1
        heapq.heappush(self._heap, (node.expires_at, self._serial, node))
        # Many updates of one key leave many stale records. Rebuild when they are the
        # majority, which costs O(1) amortized. Only a push grows the heap, so it never
        # holds more than 2 * capacity + 16 records between calls.
        if len(self._heap) > 2 * len(self._nodes) + 16:
            self._heap = [(n.expires_at, i, n) for i, n in enumerate(self._order)]
            self._serial = len(self._heap)
            heapq.heapify(self._heap)


# --------------------------------------------------------------------------------------
# Variant 2: expiry with one lifetime for the whole cache
# --------------------------------------------------------------------------------------
class UniformTTLCache:
    """Variant 2: every entry has the same lifetime, so both calls stay O(1) amortized.

    With one lifetime, the order of the writes is also the order of the expiries. A
    second linked list in write order therefore replaces the heap.
    """

    def __init__(self, capacity: int, ttl: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.capacity = _check_capacity(capacity)
        self.ttl = _check_ttl(ttl)
        self._clock = _ForwardClock(clock)
        self._nodes: dict[int, _Node] = {}
        self._recency = _LinkedList()
        self._writes = _LinkedList()  # Oldest write, so earliest expiry, at the front.

    def get(self, key: int) -> int:
        self._purge(self._clock.now())
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._recency.move_to_newest(node)  # A read does not touch the write order.
        return node.value

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        now = self._clock.now()
        self._purge(now)
        node = self._nodes.get(key)
        if node is None:
            if len(self._nodes) == self.capacity:
                self._drop(self._recency.oldest())
            node = _Node(key)
            node.twin = _Node(key)  # The link of this entry in the write-order list.
            self._nodes[key] = node
            self._recency.append(node)
            self._writes.append(node.twin)
        else:
            self._recency.move_to_newest(node)
            self._writes.move_to_newest(node.twin)
        node.value = value
        node.twin.expires_at = now + self.ttl

    def __len__(self) -> int:
        """Number of live entries."""
        self._purge(self._clock.now())
        return len(self._nodes)

    def items(self) -> list[tuple[int, int]]:
        """Live (key, value) pairs from least to most recent."""
        self._purge(self._clock.now())
        return [(node.key, node.value) for node in self._recency]

    def _drop(self, node: _Node) -> None:
        self._recency.unlink(node)
        self._writes.unlink(node.twin)
        del self._nodes[node.key]

    def _purge(self, now: float) -> None:
        first = self._writes.oldest()
        while first is not None and first.expires_at <= now:
            self._drop(self._nodes[first.key])
            first = self._writes.oldest()


# --------------------------------------------------------------------------------------
# Variant 3: least frequently used
# --------------------------------------------------------------------------------------
class LFUCache:
    """Variant 3: the key with the lowest use count leaves, and recency breaks a tie.

    A new key starts with count 1. Each successful get and each update adds 1. Both
    calls take O(1) average time.
    """

    def __init__(self, capacity: int) -> None:
        self.capacity = _check_capacity(capacity)
        self._nodes: dict[int, _Node] = {}
        # One recency list for each use count that some key has now.
        self._buckets: dict[int, _LinkedList] = {}
        self._min_count = 0  # Meaningful only while the cache is not empty.

    def get(self, key: int) -> int:
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._add_use(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._add_use(node)
            return
        if self.capacity == 0:
            return
        if len(self._nodes) == self.capacity:  # Evict first, so the new key is safe.
            victim = self._buckets[self._min_count].oldest()
            self._remove_from_bucket(victim)
            del self._nodes[victim.key]
        node = _Node(key, value)
        self._nodes[key] = node
        self._add_to_bucket(node)
        self._min_count = 1

    def __len__(self) -> int:
        return len(self._nodes)

    def use_count(self, key: int) -> int:
        """Return the use count of key, or 0 when it is absent."""
        node = self._nodes.get(key)
        return 0 if node is None else node.count

    def _add_use(self, node: _Node) -> None:
        self._remove_from_bucket(node)
        if node.count == self._min_count and node.count not in self._buckets:
            # The lowest bucket is now empty. This node moves up by one, so the new
            # minimum is known without a search.
            self._min_count += 1
        node.count += 1
        self._add_to_bucket(node)

    def _add_to_bucket(self, node: _Node) -> None:
        if node.count not in self._buckets:
            self._buckets[node.count] = _LinkedList()
        self._buckets[node.count].append(node)

    def _remove_from_bucket(self, node: _Node) -> None:
        bucket = self._buckets[node.count]
        bucket.unlink(node)
        if bucket.oldest() is None:
            del self._buckets[node.count]  # Empty buckets would pile up otherwise.


# --------------------------------------------------------------------------------------
# Variant 4: a list with pushes and pops at both ends and access by index
# --------------------------------------------------------------------------------------
class IndexedDeque:
    """Variant 4: push and pop at both ends, and read by index.

    Pushes and pops are O(1) amortized, and at is O(1) in the worst case. The items sit
    in a ring: item i lives in slot (start + i) mod the ring size.
    """

    _SMALLEST_RING = 4

    def __init__(self) -> None:
        self._slots: list[Any] = [None] * self._SMALLEST_RING
        self._start = 0
        self._size = 0

    def lpush(self, value: Any) -> None:
        self._grow_if_full()
        self._start = (self._start - 1) % len(self._slots)
        self._slots[self._start] = value
        self._size += 1

    def rpush(self, value: Any) -> None:
        self._grow_if_full()
        self._slots[(self._start + self._size) % len(self._slots)] = value
        self._size += 1

    def lpop(self) -> Any:
        if self._size == 0:
            raise ValueError("lpop on an empty list")
        value = self._slots[self._start]
        self._slots[self._start] = None  # Let the item be garbage collected.
        self._start = (self._start + 1) % len(self._slots)
        self._size -= 1
        self._shrink_if_sparse()
        return value

    def rpop(self) -> Any:
        if self._size == 0:
            raise ValueError("rpop on an empty list")
        slot = (self._start + self._size - 1) % len(self._slots)
        value = self._slots[slot]
        self._slots[slot] = None
        self._size -= 1
        self._shrink_if_sparse()
        return value

    def at(self, index: int) -> Any:
        """Return item number index, counted from 0 at the left end."""
        if not 0 <= index < self._size:  # A negative index would silently wrap.
            raise ValueError(f"index {index} is not valid for {self._size} items")
        return self._slots[(self._start + index) % len(self._slots)]

    def __len__(self) -> int:
        return self._size

    def _grow_if_full(self) -> None:
        if self._size == len(self._slots):
            self._resize(2 * len(self._slots))

    def _shrink_if_sparse(self) -> None:
        # Shrink at one quarter, not at one half. Otherwise a push and a pop that
        # alternate at the boundary would copy the whole ring on every call.
        if len(self._slots) > self._SMALLEST_RING and self._size <= len(self._slots) // 4:
            self._resize(len(self._slots) // 2)

    def _resize(self, ring_size: int) -> None:
        items = [self._slots[(self._start + i) % len(self._slots)] for i in range(self._size)]
        self._slots = items + [None] * (ring_size - self._size)
        self._start = 0


# --------------------------------------------------------------------------------------
# Variant 5: many threads
# --------------------------------------------------------------------------------------
class LockedLRUCache:
    """Variant 5: an LRU cache that many threads can share, with one lock.

    get needs the lock too, because it moves a node. A read-write lock does not help.
    """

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
        """(key, value) pairs from least to most recent, as of one moment."""
        with self._lock:
            return self._cache.items()


class StripedLRUCache:
    """Variant 6: independent locked shards, chosen by the hash of the key.

    Threads that touch different shards do not wait for each other. The price is that
    the order is LRU inside one shard only, and a hot shard can evict early.
    """

    def __init__(self, capacity: int, stripes: int) -> None:
        _check_capacity(capacity)
        if type(stripes) is not int or not 1 <= stripes <= capacity:
            raise ValueError("stripes must be an integer between 1 and capacity")
        small, extra = divmod(capacity, stripes)  # The shard sizes sum to capacity.
        self._shards = [LockedLRUCache(small + (1 if i < extra else 0))
                        for i in range(stripes)]

    def get(self, key: int) -> int:
        return self._shard(key).get(key)

    def put(self, key: int, value: int) -> None:
        self._shard(key).put(key, value)

    def __len__(self) -> int:
        """Sum of the shard sizes, which are read one after another."""
        return sum(len(shard) for shard in self._shards)

    def _shard(self, key: int) -> LockedLRUCache:
        return self._shards[hash(key) % len(self._shards)]


# --------------------------------------------------------------------------------------
# Hit-ratio replay and the console form
# --------------------------------------------------------------------------------------
class Cache(Protocol):
    """Anything with the two cache calls."""

    def get(self, key: int) -> int: ...

    def put(self, key: int, value: int) -> None: ...


def hit_ratio(cache: Cache, requests: Iterable[int]) -> float:
    """Extra follow-up: replay a request log, load each missed key, and return hits / requests."""
    hits = total = 0
    for key in requests:
        total += 1
        if cache.get(key) != MISSING:
            hits += 1
        else:
            cache.put(key, 0)
    return hits / total if total else 0.0


_INTEGER = re.compile(r"-?[0-9]+")  # ASCII digits only. int() alone accepts more.


def _parse_int(word: str) -> int:
    if not _INTEGER.fullmatch(word):
        raise ValueError(f"not an integer: {word!r}")
    return int(word)


def run_commands(text: str) -> str:
    """Console form: read "capacity q" and q calls, and return one line for each get."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 2:
        raise ValueError("the first line must hold the capacity and the number of calls")
    capacity, call_count = (_parse_int(word) for word in lines[0])
    if len(lines) - 1 != call_count:
        raise ValueError(f"expected {call_count} calls, got {len(lines) - 1}")
    cache = LRUCache(capacity)
    output: list[str] = []
    for words in lines[1:]:
        if words[0] == "get" and len(words) == 2:
            output.append(str(cache.get(_parse_int(words[1]))))
        elif words[0] == "put" and len(words) == 3:
            cache.put(_parse_int(words[1]), _parse_int(words[2]))
        else:
            raise ValueError(f"unknown call: {' '.join(words)!r}")
    return "\n".join(output)


if __name__ == "__main__":
    print(run_commands(sys.stdin.read()))
