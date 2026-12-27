"""Weight-limited caches: heaviest-first, LRU and score-based eviction.

The heap-based caches use lazy deletion. A dict holds the current entries, and
outdated heap items are skipped when they reach the top. Every operation takes
amortized O(log n) time or better.
"""

from __future__ import annotations

import heapq
import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any, NamedTuple, Protocol

MISS = -1


class Entry(NamedTuple):
    """One stored item, as a score function sees it.

    use_count is the number of successful gets and stored puts of the key since
    the key entered the cache. The put that inserted the key counts as one.
    """

    key: Hashable
    value: Any
    weight: int
    use_count: int


def _require_positive_int(name: str, number: object) -> None:
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValueError(f"{name} must be a positive integer, got {number!r}")


def _needs_compaction(heap_size: int, live_count: int) -> bool:
    return heap_size > 2 * live_count + 16


class WeightedCache:
    """A cache that evicts the heaviest entry first.

    Ties between equal weights are broken by write time: the newest write leaves
    first by default, and the oldest one when newest_first is False.
    """

    def __init__(self, capacity: int, newest_first: bool = True) -> None:
        _require_positive_int("capacity", capacity)
        self._capacity = capacity
        self._tie_sign = -1 if newest_first else 1
        self._total = 0
        self._version = 0
        # key -> (value, weight, version)
        self._data: dict[Hashable, tuple[Any, int, int]] = {}
        # (-weight, signed version, key), so the heaviest entry is on top.
        self._heap: list[tuple[int, int, Hashable]] = []

    def get(self, key: Hashable) -> Any:
        """Return the value of key, or -1 when key is not stored."""
        record = self._data.get(key)
        return record[0] if record is not None else MISS

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Insert or update key, then evict until the total weight fits.

        An item that is heavier than the whole cache is ignored.
        """
        _require_positive_int("weight", weight)
        if weight > self._capacity:
            return

        existing = self._data.get(key)
        if existing is not None:
            _, old_weight, version = existing
            if old_weight == weight:
                self._data[key] = (value, weight, version)
                return
            self._total -= old_weight

        self._version += 1
        self._data[key] = (value, weight, self._version)
        self._total += weight
        heapq.heappush(self._heap, (-weight, self._tie_sign * self._version, key))

        while self._total > self._capacity:
            self._evict_heaviest()
        if _needs_compaction(len(self._heap), len(self._data)):
            self._heap = [item for item in self._heap if self._is_current(item)]
            heapq.heapify(self._heap)

    def total_weight(self) -> int:
        """Return the sum of the stored weights."""
        return self._total

    def entries(self) -> dict[Hashable, tuple[Any, int]]:
        """Return a snapshot that maps each key to (value, weight)."""
        return {key: (value, weight) for key, (value, weight, _) in self._data.items()}

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._data

    def _is_current(self, item: tuple[int, int, Hashable]) -> bool:
        _, signed_version, key = item
        record = self._data.get(key)
        return record is not None and record[2] == abs(signed_version)

    def _evict_heaviest(self) -> None:
        while True:
            item = heapq.heappop(self._heap)
            if self._is_current(item):
                _, weight, _ = self._data.pop(item[2])
                self._total -= weight
                return


class WeightedLRUCache:
    """A weight-limited cache that evicts the least recently used entry first.

    A successful get and a stored put both count as a use of the key.
    """

    def __init__(self, max_weight: int) -> None:
        _require_positive_int("max_weight", max_weight)
        self._max_weight = max_weight
        self._total = 0
        # Least recently used entry first, most recently used entry last.
        self._data: OrderedDict[Hashable, tuple[Any, int]] = OrderedDict()

    def get(self, key: Hashable) -> Any:
        """Return the value of key, or None when key is not stored."""
        value, _ = self._data.get(key, (None, 0))
        if value is None:
            return None
        self._data.move_to_end(key)
        return value

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Insert or update key, then evict old entries until the total fits.

        An item that is heavier than the whole cache is ignored.
        """
        _require_positive_int("weight", weight)
        if weight > self._max_weight:
            return
        if key in self._data:
            _, old_weight = self._data.pop(key)
            self._total -= old_weight
        self._data[key] = (value, weight)
        self._total += weight
        while self._total > self._max_weight:
            _, (_, evicted_weight) = self._data.popitem(last=False)
            self._total -= evicted_weight

    def total_weight(self) -> int:
        """Return the sum of the stored weights."""
        return self._total

    def entries(self) -> dict[Hashable, tuple[Any, int]]:
        """Return a snapshot that maps each key to (value, weight)."""
        return dict(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._data


def fewest_uses(entry: Entry) -> float:
    """Score by use count, so the least used entry leaves first."""
    return entry.use_count


def fewest_uses_per_weight(entry: Entry) -> float:
    """Score by uses per unit of weight."""
    return entry.use_count / entry.weight


class _Slot(NamedTuple):
    entry: Entry
    last_used: int


class ScoredWeightedCache:
    """A weight-limited cache that evicts the entry with the lowest score first.

    Ties between equal scores are broken by recency: the least recently used
    entry leaves first. The key that is being written never leaves.
    """

    def __init__(self, max_weight: int, score: Callable[[Entry], float]) -> None:
        _require_positive_int("max_weight", max_weight)
        self._max_weight = max_weight
        self._score = score
        self._total = 0
        self._clock = 0
        self._data: dict[Hashable, _Slot] = {}
        # (score, last_used, key), so the lowest score is on top.
        self._heap: list[tuple[float, int, Hashable]] = []

    def get(self, key: Hashable) -> Any:
        """Return the value of key, or None when key is not stored."""
        slot = self._data.get(key)
        if slot is None:
            return None
        entry = slot.entry._replace(use_count=slot.entry.use_count + 1)
        self._touch(entry)
        self._push(entry.key, self._compute_score(entry))
        return entry.value

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Evict until the new entry fits, then insert or update key.

        An item that is heavier than the whole cache is ignored. A NaN score
        raises ValueError.
        """
        _require_positive_int("weight", weight)
        if weight > self._max_weight:
            return
        slot = self._data.get(key)
        use_count = slot.entry.use_count + 1 if slot is not None else 1
        entry = Entry(key, value, weight, use_count)
        score = self._compute_score(entry)
        if slot is not None:
            del self._data[key]
            self._total -= slot.entry.weight
        while self._total + weight > self._max_weight:
            self._evict_lowest()
        self._total += weight
        self._touch(entry)
        self._push(key, score)

    def total_weight(self) -> int:
        """Return the sum of the stored weights."""
        return self._total

    def entries(self) -> dict[Hashable, tuple[Any, int]]:
        """Return a snapshot that maps each key to (value, weight)."""
        return {
            key: (slot.entry.value, slot.entry.weight)
            for key, slot in self._data.items()
        }

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._data

    def _compute_score(self, entry: Entry) -> float:
        score = self._score(entry)
        if score != score:
            raise ValueError("score must not be NaN")
        return score

    def _touch(self, entry: Entry) -> None:
        self._clock += 1
        self._data[entry.key] = _Slot(entry, self._clock)

    def _push(self, key: Hashable, score: float) -> None:
        heapq.heappush(self._heap, (score, self._data[key].last_used, key))
        if _needs_compaction(len(self._heap), len(self._data)):
            self._heap = [item for item in self._heap if self._is_current(item)]
            heapq.heapify(self._heap)

    def _is_current(self, item: tuple[float, int, Hashable]) -> bool:
        _, last_used, key = item
        slot = self._data.get(key)
        return slot is not None and slot.last_used == last_used

    def _evict_lowest(self) -> None:
        while True:
            item = heapq.heappop(self._heap)
            if self._is_current(item):
                self._total -= self._data.pop(item[2]).entry.weight
                return


class Cache(Protocol):
    """The two calls that every cache in this file offers."""

    def get(self, key: Hashable) -> Any: ...

    def put(self, key: Hashable, value: Any, weight: int) -> None: ...


class ThreadSafeCache:
    """Share one cache between several threads by locking every call."""

    def __init__(self, cache: Cache) -> None:
        self._cache = cache
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        """Return what the wrapped cache returns for key."""
        with self._lock:
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Pass the call on to the wrapped cache."""
        with self._lock:
            self._cache.put(key, value, weight)


def _parse_int(word: str) -> int:
    """Parse an optional minus sign and ASCII digits, and nothing else."""
    digits = word[1:] if word.startswith("-") else word
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not an integer: {word!r}")
    return int(word)


def run_commands(text: str) -> str:
    """Run a PUT/GET script on a new WeightedCache and return the GET results.

    Line 1 is the capacity and line 2 is the number of commands. Blank lines
    are skipped, and a malformed script raises ValueError.
    """
    lines = [line.split() for line in text.split("\n") if line.strip()]
    if len(lines) < 2 or len(lines[0]) != 1 or len(lines[1]) != 1:
        raise ValueError("expected the capacity and the command count first")
    cache = WeightedCache(_parse_int(lines[0][0]))
    commands = lines[2:]
    if _parse_int(lines[1][0]) != len(commands):
        raise ValueError("the command count does not match the script")

    output: list[str] = []
    for words in commands:
        if words[0] == "GET" and len(words) == 2:
            output.append(str(cache.get(words[1])))
        elif words[0] == "PUT" and len(words) == 4:
            cache.put(words[1], _parse_int(words[2]), _parse_int(words[3]))
        else:
            raise ValueError(f"unknown command: {' '.join(words)}")
    return "\n".join(output)
