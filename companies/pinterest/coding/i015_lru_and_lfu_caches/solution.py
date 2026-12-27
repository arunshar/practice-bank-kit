"""i015: Add an LRU cache and an LFU cache to a small codebase, then test and measure them.

  Cache, FIFOCache    the code that already exists (modeled for this bank)
  LRUCache, LFUCache  the two caches to add
  make_cache          builds a cache from its policy name
  measure             replays a list of requests and reports hits and seconds
  first_difference    variant 1, checks any cache against the written rules
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections import OrderedDict
from collections.abc import Callable, Hashable, Iterable, Sequence
from typing import Any, NamedTuple

_MISSING = object()  # tells "no such key" apart from a stored None, 0 or ""


# ---------------------------------------------------------------- existing code
class Cache(ABC):
    """The interface that every cache in the project follows."""

    def __init__(self, capacity: int) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0:
            raise ValueError(f"capacity must be a non-negative integer, not {capacity!r}")
        self.capacity = capacity

    @abstractmethod
    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the stored value, or default when the key is not stored."""

    @abstractmethod
    def put(self, key: Hashable, value: Any) -> None:
        """Store or overwrite a value, and evict one key first if a new key does not fit."""

    @abstractmethod
    def __len__(self) -> int:
        """Return the number of stored keys."""

    @abstractmethod
    def __contains__(self, key: Hashable) -> bool:
        """Return whether the key is stored, without counting a use."""


class FIFOCache(Cache):
    """Evicts the key that was stored first. Uses do not matter."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._data: OrderedDict[Hashable, Any] = OrderedDict()

    def get(self, key: Hashable, default: Any = None) -> Any:
        return self._data.get(key, default)

    def put(self, key: Hashable, value: Any) -> None:
        if key not in self._data:
            if self.capacity == 0:
                return
            if len(self._data) == self.capacity:
                self._data.popitem(last=False)
        self._data[key] = value

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._data


# --------------------------------------------------------------------- new code
class LRUCache(Cache):
    """Evicts the key whose latest use is oldest."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._data: OrderedDict[Hashable, Any] = OrderedDict()  # oldest use first

    def get(self, key: Hashable, default: Any = None) -> Any:
        if key not in self._data:
            return default
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key: Hashable, value: Any) -> None:
        if key in self._data:
            self._data.move_to_end(key)
        elif self.capacity == 0:
            return
        elif len(self._data) == self.capacity:
            self._data.popitem(last=False)
        self._data[key] = value  # a new key joins at the newest end

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._data


class LFUCache(Cache):
    """Evicts the key with the fewest uses. A tie goes to the key whose latest use is oldest."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._count: dict[Hashable, int] = {}  # key -> number of uses
        # number of uses -> {key: value}, oldest use first. No level is ever empty.
        self._levels: dict[int, OrderedDict[Hashable, Any]] = {}
        self._lowest = 0  # smallest number of uses among the stored keys

    def get(self, key: Hashable, default: Any = None) -> Any:
        if key not in self._count:
            return default
        value = self._take(key)
        self._place(key, value, self._count[key] + 1)
        return value

    def put(self, key: Hashable, value: Any) -> None:
        if key in self._count:
            self._take(key)
            self._place(key, value, self._count[key] + 1)
            return
        if self.capacity == 0:
            return
        if len(self._count) == self.capacity:  # evict before the new key joins
            victim = next(iter(self._levels[self._lowest]))
            self._take(victim)
            del self._count[victim]
        self._place(key, value, 1)
        self._lowest = 1  # no stored key can have fewer uses than a new one

    def _take(self, key: Hashable) -> Any:
        """Remove the key from its level and return its value."""
        count = self._count[key]
        level = self._levels[count]
        value = level.pop(key)
        if not level:
            del self._levels[count]
            if count == self._lowest:
                # Right after a use, the key goes to count + 1, so that is the new lowest.
                # Right after an eviction, put sets the lowest to 1 instead.
                self._lowest = count + 1
        return value

    def _place(self, key: Hashable, value: Any, count: int) -> None:
        """Add the key at the newest end of the level for this count."""
        self._count[key] = count
        self._levels.setdefault(count, OrderedDict())[key] = value

    def __len__(self) -> int:
        return len(self._count)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._count


_POLICIES: dict[str, type[Cache]] = {"fifo": FIFOCache, "lru": LRUCache, "lfu": LFUCache}


def make_cache(policy: str, capacity: int) -> Cache:
    """Return an empty cache for the policy name "fifo", "lru" or "lfu"."""
    if policy not in _POLICIES:
        raise ValueError(f"unknown policy {policy!r}, expected one of {sorted(_POLICIES)}")
    return _POLICIES[policy](capacity)


# ------------------------------------------------------------------ measurement
class Measurement(NamedTuple):
    """The result of one replay."""

    requests: int
    hits: int
    seconds: float

    @property
    def hit_rate(self) -> float:
        """Return hits divided by requests, or 0.0 when there were no requests."""
        return self.hits / self.requests if self.requests else 0.0


def measure(cache: Cache, keys: Iterable[Hashable],
            clock: Callable[[], float] = time.perf_counter) -> Measurement:
    """Return the request count, the hit count and the elapsed seconds of one replay."""
    requests = list(keys)  # build the input before the clock starts
    hits = 0
    start = clock()
    for key in requests:
        if cache.get(key, _MISSING) is _MISSING:
            cache.put(key, key)
        else:
            hits += 1
    return Measurement(len(requests), hits, clock() - start)


# ------------------------------------------------ variant 1: check a cache draft
class _SlowModel:
    """The rules written as directly as possible: one record per key and a full scan."""

    def __init__(self, policy: str, capacity: int) -> None:
        self.policy = policy
        self.capacity = capacity
        self.records: dict[Hashable, list] = {}  # key -> [value, uses, time of latest use]
        self.now = 0

    def _rank(self, key: Hashable) -> tuple[int, int]:
        _, uses, last = self.records[key]
        return (uses if self.policy == "lfu" else 0, last)

    def get(self, key: Hashable, default: Any) -> Any:
        if key not in self.records:
            return default
        self.put(key, self.records[key][0])  # a hit is a use that keeps the value
        return self.records[key][0]

    def put(self, key: Hashable, value: Any) -> None:
        if key not in self.records:
            if self.capacity == 0:
                return
            if len(self.records) == self.capacity:
                del self.records[min(self.records, key=self._rank)]
        uses = self.records[key][1] if key in self.records else 0
        self.now += 1
        self.records[key] = [value, uses + 1, self.now]


def first_difference(cache: Any, policy: str, capacity: int, calls: Sequence[tuple]) -> int | None:
    """Variant 1: Return the index of the first call where the cache breaks the rules, or None."""
    if policy not in ("lru", "lfu"):
        raise ValueError(f"policy must be 'lru' or 'lfu', not {policy!r}")
    make_cache(policy, capacity)  # raises ValueError for a bad capacity
    for call in calls:
        if not call or (call[0], len(call)) not in (("get", 2), ("put", 3)):
            raise ValueError(f"bad call {call!r}")
    model = _SlowModel(policy, capacity)
    seen: set[Hashable] = set()
    for index, (name, key, *rest) in enumerate(calls):
        seen.add(key)
        try:
            if name == "get":
                expected = model.get(key, _MISSING)
                actual = cache.get(key, _MISSING)
                if not (actual is expected or actual == expected):
                    return index
            else:
                model.put(key, *rest)
                cache.put(key, *rest)
            # Compare the stored keys too, so a wrong eviction shows at once and not at a later get.
            if len(cache) != len(model.records):
                return index
            if any((k in cache) != (k in model.records) for k in seen):
                return index
        except Exception:  # a crash in the draft is also a broken rule
            return index
    return None
