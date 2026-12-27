"""u035: Collections of integers with insert, remove and a uniform random pick."""

from __future__ import annotations

import random
import threading
from typing import Dict, List, Optional, Tuple


def _require_int(val: object) -> None:
    # bool is a subclass of int and True == 1, so True would silently match 1.
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError("val must be an integer")


class RandomizedSet:
    """A collection of distinct integers.

    rng supplies the random picks. Without it, a freshly seeded one is used.
    """

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = random.Random() if rng is None else rng
        self._items: List[int] = []           # The values, with no gaps.
        self._index_of: Dict[int, int] = {}   # _items[_index_of[v]] == v

    def insert(self, val: int) -> bool:
        """Add val. Return True if it was added, or False if it was already present.

        Raise ValueError if val is not an integer. A bool does not count as one.
        """
        _require_int(val)
        if val in self._index_of:
            return False
        self._index_of[val] = len(self._items)
        self._items.append(val)
        return True

    def remove(self, val: int) -> bool:
        """Remove val. Return True if it was removed, or False if it was absent.

        Raise ValueError if val is not an integer. A bool does not count as one.
        """
        _require_int(val)
        if val not in self._index_of:
            return False
        # Move the last value into the hole, then drop the last slot. When val
        # is itself last, the two writes are harmless and the deletes finish it.
        hole = self._index_of[val]
        last = self._items[-1]
        self._items[hole] = last
        self._index_of[last] = hole
        self._items.pop()
        del self._index_of[val]  # This must come after the write for last.
        return True

    def getRandom(self) -> int:
        """Return one current value, each with equal probability.

        Raise ValueError if the collection is empty.
        """
        if not self._items:
            raise ValueError("the collection is empty")
        return self._items[self._rng.randrange(len(self._items))]

    def __len__(self) -> int:
        """Return the number of stored values."""
        return len(self._items)


class RandomizedMultiset:
    """A collection of integers that may hold several copies of the same value.

    rng supplies the random picks. Without it, a freshly seeded one is used.
    """

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = random.Random() if rng is None else rng
        # _items[i] is (value, slot), and _indices[value][slot] == i.
        # The two structures point at each other, so either end can be fixed.
        self._items: List[Tuple[int, int]] = []
        self._indices: Dict[int, List[int]] = {}

    def insert(self, val: int) -> bool:
        """Add one copy of val. Return True only if no copy was present before.

        Raise ValueError if val is not an integer. A bool does not count as one.
        """
        _require_int(val)
        slots = self._indices.setdefault(val, [])
        self._items.append((val, len(slots)))
        slots.append(len(self._items) - 1)
        return len(slots) == 1

    def remove(self, val: int) -> bool:
        """Remove one copy of val. Return True if one was removed, or False if none was present.

        Raise ValueError if val is not an integer. A bool does not count as one.
        """
        _require_int(val)
        slots = self._indices.get(val)
        if slots is None:
            return False
        hole = slots.pop()  # The newest slot goes, so no other slot number shifts.
        last_val, last_slot = self._items.pop()
        if hole != len(self._items):  # The removed copy was not the last item.
            self._items[hole] = (last_val, last_slot)
            self._indices[last_val][last_slot] = hole
        if not slots:
            del self._indices[val]
        return True

    def getRandom(self) -> int:
        """Return the value of one stored copy, each copy with equal probability.

        Raise ValueError if the collection is empty.
        """
        if not self._items:
            raise ValueError("the collection is empty")
        return self._items[self._rng.randrange(len(self._items))][0]

    def __len__(self) -> int:
        """Return the number of stored copies."""
        return len(self._items)


class SharedRandomizedSet:
    """A collection of distinct integers that many threads may use at the same time.

    Each call takes effect as one step, as if the calls ran one after another.
    rng supplies the random picks. Without it, a freshly seeded one is used.
    """

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._lock = threading.Lock()
        self._inner = RandomizedSet(rng)

    def insert(self, val: int) -> bool:
        """Add val. Return True if it was added, or False if it was already present.

        Raise ValueError if val is not an integer. A bool does not count as one.
        """
        with self._lock:
            return self._inner.insert(val)

    def remove(self, val: int) -> bool:
        """Remove val. Return True if it was removed, or False if it was absent.

        Raise ValueError if val is not an integer. A bool does not count as one.
        """
        with self._lock:
            return self._inner.remove(val)

    def getRandom(self) -> int:
        """Return one current value, each with equal probability.

        Raise ValueError if the collection is empty.
        """
        with self._lock:  # The size check, the draw and the read belong together.
            return self._inner.getRandom()

    def __len__(self) -> int:
        """Return the number of stored values."""
        with self._lock:
            return len(self._inner)
