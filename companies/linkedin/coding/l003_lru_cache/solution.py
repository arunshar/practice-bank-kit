"""l003: LRU cache with expiry and thread-safety extensions."""

from __future__ import annotations

import heapq
import math
import threading
import time
from typing import Any, Callable, Hashable, Iterator, List, NamedTuple, Optional

MISS = -1  # The value that get returns when the key is absent.


class CacheStats(NamedTuple):
    """Counts of reads that found a key, reads that did not, and evictions."""

    hits: int
    misses: int
    evictions: int


class _Node:
    """One cached pair, linked to its neighbours in recency order."""

    __slots__ = ("key", "value", "newer", "older", "deadline", "ticket")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.newer: _Node = self
        self.older: _Node = self
        self.deadline: float = math.inf  # Used by TTLCache only.
        self.ticket: int = 0  # Used by TTLCache only.


def _require_positive_int(name: str, number: Any) -> int:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return number


class LRUCache:
    """A cache that holds at most capacity keys.

    A new key that arrives when the cache is full replaces the key that has
    gone unused the longest. Raise ValueError unless capacity is a positive int.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _require_positive_int("capacity", capacity)
        self._nodes: dict[Hashable, _Node] = {}
        # One sentinel closes the list into a ring, so no link is ever None.
        # ring.older is the most recent node and ring.newer is the oldest one.
        self._ring = _Node()

    def get(self, key: Hashable) -> Any:
        """Return the value of key and mark it most recently used, or return MISS."""
        node = self._nodes.get(key)
        if node is None:
            return MISS
        self._unlink(node)
        self._link_newest(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key and mark it most recently used."""
        self._store(key, value)

    def __len__(self) -> int:
        """Return the number of keys that are held."""
        return len(self._nodes)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is held, without changing which key is used last."""
        return key in self._nodes

    def keys_by_recency(self) -> List[Any]:
        """Return the held keys from most to least recently used."""
        return [node.key for node in self._walk()]

    # Private helpers.

    def _walk(self) -> Iterator[_Node]:
        node = self._ring.older
        while node is not self._ring:
            yield node
            node = node.older

    @staticmethod
    def _unlink(node: _Node) -> None:
        node.newer.older = node.older
        node.older.newer = node.newer

    def _link_newest(self, node: _Node) -> None:
        ring = self._ring
        node.newer = ring
        node.older = ring.older
        ring.older.newer = node
        ring.older = node

    def _drop(self, node: _Node) -> None:
        # The list and the map change together. Forgetting the map entry is the
        # reported mistake of the AI assistant.
        self._unlink(node)
        del self._nodes[node.key]

    def _evict(self) -> None:
        self._drop(self._ring.newer)

    def _store(self, key: Hashable, value: Any) -> _Node:
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._unlink(node)
        else:
            if len(self._nodes) >= self._capacity:
                self._evict()
            node = _Node(key, value)
            self._nodes[key] = node
        self._link_newest(node)
        return node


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
    """An LRU cache whose entries can expire.

    A put at time t with time to live d makes the entry live for clock times
    before t + d, and expired from t + d on. A get does not extend the life of
    an entry. Expired entries never cause a live entry to be evicted.
    default_ttl applies when put receives no ttl, and None means no expiry.
    clock returns the current time in seconds and must never go backwards.
    Raise ValueError unless each given ttl is a positive finite number.
    """

    def __init__(
        self,
        capacity: int,
        default_ttl: Optional[float] = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(capacity)
        self._default_ttl = self._check_ttl(default_ttl)
        self._clock = clock
        # Heap of (deadline, ticket, key). An entry is stale when the key has
        # gone or carries a newer ticket. Tickets are unique, so two heap
        # entries never compare their keys.
        self._deadlines: List[tuple[float, int, Hashable]] = []
        self._last_ticket = 0

    @staticmethod
    def _check_ttl(ttl: Optional[float]) -> Optional[float]:
        if ttl is None:
            return None
        if isinstance(ttl, bool) or not isinstance(ttl, (int, float)):
            raise ValueError("ttl must be a number")
        try:
            finite = math.isfinite(ttl)
        except OverflowError:  # An int that is too large for a float.
            finite = False
        if not finite or ttl <= 0:
            raise ValueError("ttl must be positive and finite")
        return ttl

    def get(self, key: Hashable) -> Any:
        """Return the live value of key and mark it most recently used, or return MISS."""
        node = self._nodes.get(key)
        if node is not None and node.deadline <= self._clock():
            self._drop(node)
            return MISS
        return super().get(key)

    def put(self, key: Hashable, value: Any, ttl: Optional[float] = None) -> None:
        """Insert or update key, mark it most recently used and restart its life."""
        life = self._check_ttl(ttl)
        if life is None:
            life = self._default_ttl
        now = self._clock()
        self._purge(now)  # Expired entries leave before any live one is evicted.
        node = self._store(key, value)
        self._last_ticket += 1
        node.ticket = self._last_ticket
        node.deadline = math.inf if life is None else now + life
        if life is not None:
            heapq.heappush(self._deadlines, (node.deadline, node.ticket, key))
            self._compact()

    def __len__(self) -> int:
        """Return the number of live keys."""
        self._purge(self._clock())
        return len(self._nodes)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is live, without changing which key is used last."""
        node = self._nodes.get(key)
        return node is not None and node.deadline > self._clock()

    def keys_by_recency(self) -> List[Any]:
        """Return the live keys from most to least recently used."""
        self._purge(self._clock())
        return super().keys_by_recency()

    def _purge(self, now: float) -> None:
        while self._deadlines and self._deadlines[0][0] <= now:
            _, ticket, key = heapq.heappop(self._deadlines)
            node = self._nodes.get(key)
            if node is not None and node.ticket == ticket:
                self._drop(node)

    def _compact(self) -> None:
        # Rewriting one key again and again leaves stale heap entries. A rebuild
        # keeps the heap at O(capacity) and costs O(1) amortized per put.
        if len(self._deadlines) > 2 * self._capacity:
            self._deadlines = [
                (node.deadline, node.ticket, node.key)
                for node in self._nodes.values()
                if node.deadline != math.inf
            ]
            heapq.heapify(self._deadlines)


class CountingLRUCache(LRUCache):
    """An LRU cache that also counts its hits, misses and evictions."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count a hit, or return MISS and count a miss."""
        # Test the key and not the result, because -1 can be a stored value.
        if key in self._nodes:
            self._hits += 1
        else:
            self._misses += 1
        return super().get(key)

    def stats(self) -> CacheStats:
        """Return the counts since the cache was built."""
        return CacheStats(self._hits, self._misses, self._evictions)

    def _evict(self) -> None:
        super()._evict()
        self._evictions += 1


class ThreadSafeCache:
    """A wrapper that makes any cache of this module safe for many threads.

    Every call behaves as if the calls had run one at a time in some order.
    The caller must stop using the wrapped cache directly.
    """

    def __init__(self, cache: LRUCache) -> None:
        self._cache = cache
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        """Return what get returns on the wrapped cache."""
        with self._lock:  # A get reorders the list, so it is a write as well.
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any, **options: Any) -> None:
        """Call put on the wrapped cache and pass on options such as ttl."""
        with self._lock:
            self._cache.put(key, value, **options)

    def __len__(self) -> int:
        """Return the number of keys in the wrapped cache."""
        with self._lock:
            return len(self._cache)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether the wrapped cache holds key."""
        with self._lock:
            return key in self._cache


class PartitionedLRUCache:
    """A thread-safe cache made of independent LRU parts.

    Key k belongs to part hash(k) % parts, and each part evicts by its own
    recency order. The part sizes add up to capacity, and the first
    capacity % parts parts hold one key more than the others. Calls on
    different parts do not wait for each other. Raise ValueError unless
    1 <= parts <= capacity and both are ints.
    """

    def __init__(self, capacity: int, parts: int) -> None:
        _require_positive_int("capacity", capacity)
        _require_positive_int("parts", parts)
        if parts > capacity:
            raise ValueError("parts must not exceed capacity")
        base, extra = divmod(capacity, parts)
        self._parts = [
            ThreadSafeCache(LRUCache(base + (1 if index < extra else 0)))
            for index in range(parts)
        ]

    def _part(self, key: Hashable) -> ThreadSafeCache:
        # Python's % with a positive divisor is never negative.
        return self._parts[hash(key) % len(self._parts)]

    def get(self, key: Hashable) -> Any:
        """Return the value of key and mark it most recently used in its part, or MISS."""
        return self._part(key).get(key)

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key and mark it most recently used in its part."""
        self._part(key).put(key, value)

    def __len__(self) -> int:
        """Return the number of keys. It can be out of date while others write."""
        return sum(len(part) for part in self._parts)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is held, without changing which key is used last."""
        return key in self._part(key)
