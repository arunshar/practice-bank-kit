"""s001: LRU cache, with thread safety, expiry, LFU and sharding extensions."""
from __future__ import annotations

import bisect
import hashlib
import heapq
import threading
import time
from typing import Any, Callable, Iterable, Iterator

MISSING = -1  # The value that get returns for an absent key.


# --------------------------------------------------------------------------------------
# Shared building blocks
# --------------------------------------------------------------------------------------
class _Node:
    """One cache entry, and one link of a doubly linked list."""

    __slots__ = ("key", "value", "prev", "next", "count", "expires_at")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None
        self.count = 1              # Used by LFUCache only.
        self.expires_at = 0.0       # Used by TTLCache only.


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
    """Base problem: a bounded cache in which the least recently used key leaves first.

    A successful get and every put count as a use. A capacity of 0 stores nothing.
    """

    def __init__(self, capacity: int) -> None:
        self.capacity = _check_capacity(capacity)
        self._nodes: dict[int, _Node] = {}
        self._order = _LinkedList()  # Least recent at the front.

    def get(self, key: int) -> int:
        """Return the value of key, or -1 when the key is absent."""
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.move_to_newest(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        """Store or replace the value of key."""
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

    def delete(self, key: int) -> bool:
        """Return True when key was present and is now removed, and False otherwise."""
        node = self._nodes.pop(key, None)
        if node is None:
            return False
        self._order.unlink(node)
        return True

    def __len__(self) -> int:
        return len(self._nodes)

    def items(self) -> list[tuple[int, int]]:
        """Return a copy of the (key, value) pairs from least to most recent.

        This does not count as a use of any key.
        """
        return [(node.key, node.value) for node in self._order]


# --------------------------------------------------------------------------------------
# Variant 1: expiry, checked on use and also swept in the background
# --------------------------------------------------------------------------------------
class TTLCache:
    """Variant 1: an LRU cache whose entries expire, each with its own lifetime.

    An entry written at time t with lifetime d is live while now < t + d. A put restarts
    the lifetime, and a get does not. An expired entry never causes a live one to leave.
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

    def sweep(self) -> int:
        """Return the number of expired entries that this call removed."""
        before = len(self._nodes)
        self._purge(self._clock.now())
        return before - len(self._nodes)

    def stored(self) -> int:
        """Return the number of entries held now, with expired ones that nobody removed yet."""
        return len(self._nodes)

    def __len__(self) -> int:
        """Return the number of live entries."""
        self._purge(self._clock.now())
        return len(self._nodes)

    def items(self) -> list[tuple[int, int]]:
        """Return the live (key, value) pairs from least to most recent."""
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


class SweptTTLCache:
    """Variant 2: a TTLCache for many threads that also removes expired entries by itself.

    A background thread wakes every interval seconds. Call close, or use a with block,
    to stop that thread. The cache still answers calls after close.
    """

    def __init__(self, capacity: int, default_ttl: float, interval: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if not 0 < interval < float("inf"):
            raise ValueError(f"interval must be positive and finite, got {interval!r}")
        self._cache = TTLCache(capacity, default_ttl, clock)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._interval = interval
        # A daemon thread does not keep the process alive if close is forgotten.
        self._sweeper = threading.Thread(target=self._run, daemon=True)
        self._sweeper.start()

    def get(self, key: int) -> int:
        """Return the live value of key, or -1."""
        with self._lock:
            return self._cache.get(key)

    def put(self, key: int, value: int, ttl: float | None = None) -> None:
        """Store or replace the value of key and restart its lifetime."""
        with self._lock:
            self._cache.put(key, value, ttl)

    def stored(self) -> int:
        """Return the number of entries held now, with expired ones that nobody removed yet."""
        with self._lock:
            return self._cache.stored()

    def close(self) -> None:
        """Stop the background thread and wait for it. A second call does nothing."""
        self._stop.set()
        self._sweeper.join()

    def __enter__(self) -> SweptTTLCache:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _run(self) -> None:
        # wait returns True as soon as close is called, so close never sleeps an interval.
        while not self._stop.wait(self._interval):
            with self._lock:
                self._cache.sweep()


# --------------------------------------------------------------------------------------
# Variant 3: least frequently used
# --------------------------------------------------------------------------------------
class LFUCache:
    """Variant 3: the key with the lowest use count leaves, and recency breaks a tie.

    A new key starts with count 1. Each successful get and each update adds 1.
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
# Variants 4 and 5: many threads
# --------------------------------------------------------------------------------------
class LockedLRUCache:
    """Variant 4: an LRU cache that many threads can share.

    Every call behaves as if the calls had run one at a time in some order.
    """

    def __init__(self, capacity: int) -> None:
        self._cache = LRUCache(capacity)
        # The lock is reentrant because put_if_absent calls get and put while holding it.
        # A plain Lock would block the thread on itself there.
        self._lock = threading.RLock()

    def get(self, key: int) -> int:
        """Return the value of key, or -1 when the key is absent."""
        with self._lock:  # A get moves a node, so it is a write too.
            return self._cache.get(key)

    def put(self, key: int, value: int) -> None:
        """Store or replace the value of key."""
        with self._lock:
            self._cache.put(key, value)

    def put_if_absent(self, key: int, value: int) -> int:
        """Return the value already stored under key, or store value and return it."""
        with self._lock:  # The check and the write must not be separated.
            present = self.get(key)
            if present != MISSING:
                return present
            self.put(key, value)
            return value

    def __len__(self) -> int:
        with self._lock:
            return len(self._cache)

    def items(self) -> list[tuple[int, int]]:
        """Return the (key, value) pairs from least to most recent, as of one moment."""
        with self._lock:
            return self._cache.items()


class StripedLRUCache:
    """Variant 5: a thread-safe cache made of independent parts.

    Key k belongs to part hash(k) % stripes. Calls on different parts do not wait for each
    other, and the least recently used key is chosen inside one part only.
    """

    def __init__(self, capacity: int, stripes: int) -> None:
        _check_capacity(capacity)
        if type(stripes) is not int or not 1 <= stripes <= capacity:
            raise ValueError("stripes must be an integer between 1 and capacity")
        small, extra = divmod(capacity, stripes)  # The part sizes sum to capacity.
        self._parts = [LockedLRUCache(small + (1 if i < extra else 0))
                       for i in range(stripes)]

    def get(self, key: int) -> int:
        """Return the value of key, or -1 when the key is absent."""
        return self._part(key).get(key)

    def put(self, key: int, value: int) -> None:
        """Store or replace the value of key."""
        self._part(key).put(key, value)

    def __len__(self) -> int:
        """Return the number of stored keys.

        The parts are read one after another, so other threads may change some in between.
        """
        return sum(len(part) for part in self._parts)

    def _part(self, key: int) -> LockedLRUCache:
        return self._parts[hash(key) % len(self._parts)]


# --------------------------------------------------------------------------------------
# Variant 6: many machines, modeled in one process
# --------------------------------------------------------------------------------------
_POINTS_PER_SERVER = 100  # More points make the shares of the servers more even.


def _point(text: str) -> int:
    """Place text on a circle of 2**64 points.

    Every client must compute the same place, so the built-in hash does not work here.
    Python salts it for strings, and the salt differs from one process to the next.
    """
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


class ClusterCache:
    """Variant 6: a cache spread over named servers, each with its own LRU cache.

    The owner of a key depends only on the key and on the set of server names. When a
    server joins, a key keeps its owner or moves to the new server. When a server leaves,
    only its own keys get a new owner. A moved key is a miss until it is stored again.
    """

    def __init__(self, servers: Iterable[str], capacity_per_server: int) -> None:
        self._capacity = _check_capacity(capacity_per_server)
        self._caches: dict[str, LRUCache] = {}
        self._ring: list[tuple[int, str]] = []  # Sorted (point, server name) pairs.
        for name in servers:
            self.add_server(name)
        if not self._caches:
            raise ValueError("at least one server is needed")

    def owner(self, key: int) -> str:
        """Return the name of the server that is responsible for key."""
        # The owner is the first server point at or after the point of the key.
        index = bisect.bisect_left(self._ring, (_point(f"key:{key}"),))
        return self._ring[index % len(self._ring)][1]  # Past the end means wrap around.

    def get(self, key: int) -> int:
        """Return the value of key from its owner, or -1."""
        return self._caches[self.owner(key)].get(key)

    def put(self, key: int, value: int) -> None:
        """Store or replace the value of key on its owner."""
        self._caches[self.owner(key)].put(key, value)

    def add_server(self, name: str) -> None:
        """Add an empty server. Raise ValueError when name is empty or already used."""
        if not isinstance(name, str) or not name or name in self._caches:
            raise ValueError(f"server name must be new and not empty, got {name!r}")
        self._caches[name] = LRUCache(self._capacity)
        self._ring += [(_point(f"server:{name}#{i}"), name)
                       for i in range(_POINTS_PER_SERVER)]
        self._ring.sort()
        # Drop the copies that just lost their owner. Otherwise an old value could come
        # back to life when the new server leaves again.
        for holder, cache in self._caches.items():
            for key, _ in cache.items():
                if self.owner(key) != holder:
                    cache.delete(key)

    def remove_server(self, name: str) -> None:
        """Remove a server and its data. Raise ValueError if it is unknown or the last one."""
        if name not in self._caches:
            raise ValueError(f"unknown server {name!r}")
        if len(self._caches) == 1:
            raise ValueError("the last server cannot be removed")
        del self._caches[name]
        self._ring = [pair for pair in self._ring if pair[1] != name]

    def sizes(self) -> dict[str, int]:
        """Return the number of keys that each server holds, by server name."""
        return {name: len(cache) for name, cache in self._caches.items()}
