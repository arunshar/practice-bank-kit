"""Cache with a total weight limit (x004)."""

from __future__ import annotations

import heapq
import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any, NamedTuple, Protocol

MISS = -1  # WeightedCache.get returns this for an absent key.


class Entry(NamedTuple):
    """One stored item, as a score function sees it.

    use_count is the number of successful gets and stored puts of the key since
    the key entered the cache. The put that inserted the key counts as one.
    """

    key: Hashable
    value: Any
    weight: int
    use_count: int


def _check_positive(name: str, number: object) -> None:
    """Reject bool, because bool is a subclass of int."""
    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        raise ValueError(f"{name} must be an integer that is at least 1")


def _is_sparse(heap_size: int, live_count: int) -> bool:
    """Tell whether stale items outnumber live ones by enough to clean up."""
    return heap_size > 2 * live_count + 16


# ---------------------------------------------------------------------------
# Version A: the heaviest entry leaves first.
# ---------------------------------------------------------------------------


class WeightedCache:
    """A cache whose stored weights never add up to more than capacity.

    When a put makes the total too large, the entry with the largest weight
    leaves, and this repeats until the total fits. The entry just written can
    leave too. Among equal weights, the entry written last leaves first when
    newest_first is True, and the entry written earliest leaves first when it
    is False. A get does not change the order.
    """

    def __init__(self, capacity: int, newest_first: bool = True) -> None:
        """Raise ValueError unless capacity is an integer of at least 1."""
        _check_positive("capacity", capacity)
        self._capacity = capacity
        self._tie_sign = -1 if newest_first else 1
        self._total = 0
        self._version = 0
        # key -> (value, weight, version). This map is the source of truth.
        self._data: dict[Hashable, tuple[Any, int, int]] = {}
        # Items are (-weight, signed version, key). An item is stale when its
        # version is no longer the version in the map. Versions are unique, so
        # a comparison never reaches the key.
        self._heap: list[tuple[int, int, Hashable]] = []

    def get(self, key: Hashable) -> Any:
        """Return the value of key, or MISS when key is not stored."""
        record = self._data.get(key)
        return MISS if record is None else record[0]

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Store or overwrite key, then evict until the total fits.

        Ignore the call when weight is larger than the capacity. An older entry
        of the same key then stays as it was. Raise ValueError unless weight is
        an integer of at least 1.
        """
        _check_positive("weight", weight)
        if weight > self._capacity:
            return
        old = self._data.get(key)
        if old is not None:
            self._total -= old[1]
        self._version += 1
        self._data[key] = (value, weight, self._version)
        self._total += weight
        heapq.heappush(self._heap, (-weight, self._tie_sign * self._version, key))
        while self._total > self._capacity:
            self._evict_heaviest()
        if _is_sparse(len(self._heap), len(self._data)):
            self._heap = [item for item in self._heap if self._is_live(item)]
            heapq.heapify(self._heap)

    def total_weight(self) -> int:
        """Return the sum of the stored weights."""
        return self._total

    def entries(self) -> dict[Hashable, tuple[Any, int]]:
        """Return a new dict from each stored key to (value, weight)."""
        return {key: (value, weight) for key, (value, weight, _) in self._data.items()}

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        """Tell whether key is stored."""
        return key in self._data

    def _is_live(self, item: tuple[int, int, Hashable]) -> bool:
        record = self._data.get(item[2])
        return record is not None and record[2] == abs(item[1])

    def _evict_heaviest(self) -> None:
        """Remove one live entry. The caller guarantees that one exists."""
        while True:
            item = heapq.heappop(self._heap)
            if self._is_live(item):
                self._total -= self._data.pop(item[2])[1]
                return


# ---------------------------------------------------------------------------
# Version B: a policy that the candidate chooses. LRU is the default answer.
# ---------------------------------------------------------------------------


class WeightedLRUCache:
    """A weight-limited cache that evicts the least recently used entry first.

    A successful get and a stored put both count as a use of the key.
    """

    def __init__(self, max_weight: int) -> None:
        """Raise ValueError unless max_weight is an integer of at least 1."""
        _check_positive("max_weight", max_weight)
        self._max_weight = max_weight
        self._total = 0
        # Oldest use at the front, newest use at the back.
        self._data: OrderedDict[Hashable, tuple[Any, int]] = OrderedDict()

    def get(self, key: Hashable) -> Any:
        """Return the value of key, or None when key is not stored."""
        record = self._data.get(key)
        if record is None:
            return None
        self._data.move_to_end(key)
        return record[0]

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Store or overwrite key, then evict until the total fits.

        The key just written stays. Ignore the call when weight is larger than
        max_weight. An older entry of the same key then stays as it was, and
        the call does not count as a use. Raise ValueError unless weight is an
        integer of at least 1.
        """
        _check_positive("weight", weight)
        if weight > self._max_weight:
            return
        old = self._data.pop(key, None)
        if old is not None:
            self._total -= old[1]
        self._data[key] = (value, weight)
        self._total += weight
        # The new entry is at the back and fits alone, so the loop stops
        # before it reaches that entry.
        while self._total > self._max_weight:
            _, (_, freed) = self._data.popitem(last=False)
            self._total -= freed

    def total_weight(self) -> int:
        """Return the sum of the stored weights."""
        return self._total

    def entries(self) -> dict[Hashable, tuple[Any, int]]:
        """Return a new dict from each stored key to (value, weight)."""
        return dict(self._data)

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        """Tell whether key is stored. This does not count as a use."""
        return key in self._data


def fewest_uses(entry: Entry) -> float:
    """Return a score that makes the entry with the fewest uses leave first."""
    return entry.use_count


def fewest_uses_per_weight(entry: Entry) -> float:
    """Return the number of uses divided by the weight."""
    return entry.use_count / entry.weight


class _Slot(NamedTuple):
    entry: Entry
    last_used: int


class ScoredWeightedCache:
    """A weight-limited cache that evicts the entry with the lowest score first.

    score receives an Entry and returns a number that depends only on that
    entry. Among equal scores, the least recently used entry leaves first. A
    successful get and a stored put both count as a use of the key.
    """

    def __init__(self, max_weight: int, score: Callable[[Entry], float]) -> None:
        """Raise ValueError unless max_weight is an integer of at least 1."""
        _check_positive("max_weight", max_weight)
        self._max_weight = max_weight
        self._score = score
        self._total = 0
        self._clock = 0
        self._data: dict[Hashable, _Slot] = {}
        # Items are (score, last_used, key). The clock value is unique, so it
        # breaks ties, detects stale items, and hides the key from comparison.
        self._heap: list[tuple[float, int, Hashable]] = []

    def get(self, key: Hashable) -> Any:
        """Return the value of key, or None when key is not stored."""
        slot = self._data.get(key)
        if slot is None:
            return None
        entry = slot.entry._replace(use_count=slot.entry.use_count + 1)
        self._store(entry, self._checked_score(entry))
        return entry.value

    def put(self, key: Hashable, value: Any, weight: int) -> None:
        """Evict until the new entry fits, then store or overwrite key.

        The key being written is never the one that leaves. Ignore the call
        when weight is larger than max_weight. An older entry of the same key
        then stays as it was, and the call does not count as a use. Raise
        ValueError unless weight is an integer of at least 1, and also when the
        score is NaN. A call that raises changes nothing.
        """
        _check_positive("weight", weight)
        if weight > self._max_weight:
            return
        old = self._data.get(key)
        uses = 1 if old is None else old.entry.use_count + 1
        entry = Entry(key, value, weight, uses)
        score = self._checked_score(entry)  # Before any change to the state.
        if old is not None:
            # Taking the key out protects it from its own eviction loop.
            del self._data[key]
            self._total -= old.entry.weight
        while self._total + weight > self._max_weight:
            self._evict_lowest()
        self._total += weight
        self._store(entry, score)

    def total_weight(self) -> int:
        """Return the sum of the stored weights."""
        return self._total

    def entries(self) -> dict[Hashable, tuple[Any, int]]:
        """Return a new dict from each stored key to (value, weight)."""
        return {k: (s.entry.value, s.entry.weight) for k, s in self._data.items()}

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._data)

    def __contains__(self, key: Hashable) -> bool:
        """Tell whether key is stored. This does not count as a use."""
        return key in self._data

    def _checked_score(self, entry: Entry) -> float:
        score = self._score(entry)
        if score != score:  # NaN has no place in an ordering.
            raise ValueError("score must not be NaN")
        return score

    def _store(self, entry: Entry, score: float) -> None:
        self._clock += 1
        self._data[entry.key] = _Slot(entry, self._clock)
        heapq.heappush(self._heap, (score, self._clock, entry.key))
        if _is_sparse(len(self._heap), len(self._data)):
            self._heap = [item for item in self._heap if self._is_live(item)]
            heapq.heapify(self._heap)

    def _is_live(self, item: tuple[float, int, Hashable]) -> bool:
        slot = self._data.get(item[2])
        return slot is not None and slot.last_used == item[1]

    def _evict_lowest(self) -> None:
        """Remove one live entry. The caller guarantees that one exists."""
        while True:
            item = heapq.heappop(self._heap)
            if self._is_live(item):
                self._total -= self._data.pop(item[2]).entry.weight
                return


# ---------------------------------------------------------------------------
# Variants: several threads, and the text format of the test input.
# ---------------------------------------------------------------------------


class Cache(Protocol):
    """The two calls that every cache in this file offers."""

    def get(self, key: Hashable) -> Any: ...

    def put(self, key: Hashable, value: Any, weight: int) -> None: ...


class ThreadSafeCache:
    """Offer get and put of another cache to several threads at once.

    Every call behaves as if the calls ran one after another.
    """

    def __init__(self, cache: Cache) -> None:
        """Wrap cache. Callers must then stop using cache directly."""
        self._cache = cache
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        """Return what the wrapped cache returns for key."""
        with self._lock:  # An LRU read also changes the order.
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
    """Run a command script on a new WeightedCache and return its output.

    Line 1 is the capacity and line 2 is the number of commands. Each later
    line is "PUT key value weight" or "GET key". Keys are strings, and values
    and weights are integers. Blank lines are skipped. The result has one line
    per GET, joined by newlines, with no newline at the end. Raise ValueError
    for a malformed script or a wrong number of commands.
    """
    # str.splitlines would also end a line at rare characters such as U+2028.
    lines = [line.split() for line in text.split("\n") if line.strip()]
    if len(lines) < 2 or len(lines[0]) != 1 or len(lines[1]) != 1:
        raise ValueError("the first two lines must hold one integer each")
    cache = WeightedCache(_parse_int(lines[0][0]))
    if _parse_int(lines[1][0]) != len(lines) - 2:
        raise ValueError("the number of commands does not match line 2")
    output: list[str] = []
    for words in lines[2:]:
        if words[0] == "GET" and len(words) == 2:
            output.append(str(cache.get(words[1])))
        elif words[0] == "PUT" and len(words) == 4:
            cache.put(words[1], _parse_int(words[2]), _parse_int(words[3]))
        else:
            raise ValueError(f"unknown command: {' '.join(words)}")
    return "\n".join(output)
