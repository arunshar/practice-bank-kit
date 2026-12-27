"""x024: Counter shared by many threads.

AtomicCounter         the reported task
CompareAndSetCounter  the same contract on top of an AtomicCell
WriteHeavyCounter     increment returns nothing, so writers rarely meet
BoundedCounter        never passes a limit
"""

from __future__ import annotations

import threading
from typing import List, Optional


class AtomicCounter:
    """A counter that starts at 0 and may be used by any number of threads."""

    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> int:
        """Add 1 and return the value that this call produced."""
        with self._lock:
            self._value += 1
            # Return inside the lock. A read after release could see the
            # increment of another thread.
            return self._value

    def get(self) -> int:
        """Return the current value."""
        with self._lock:
            return self._value


class AtomicCell:
    """One integer with two operations that each happen at a single moment.

    It stands in for java.util.concurrent.atomic.AtomicLong, which pure Python
    does not have.
    """

    def __init__(self, initial: int = 0) -> None:
        _check_int("initial", initial)
        self._value = initial
        # Real hardware does this without a lock. The lock is only the model.
        self._lock = threading.Lock()

    def get(self) -> int:
        """Return the stored integer."""
        with self._lock:
            return self._value

    def compare_and_set(self, expected: int, new: int) -> bool:
        """If the cell holds expected, store new and return True.

        Otherwise leave the cell unchanged and return False.
        """
        with self._lock:
            if self._value != expected:
                return False
            self._value = new
            return True


class CompareAndSetCounter:
    """Same contract as AtomicCounter, using only the two methods of a cell.

    The counter starts at the integer that the given cell holds. Without a
    cell it makes its own, which holds 0.
    """

    def __init__(self, cell: Optional[AtomicCell] = None) -> None:
        self._cell = AtomicCell() if cell is None else cell

    def increment(self) -> int:
        """Add 1 and return the value that this call produced."""
        while True:
            seen = self._cell.get()
            if self._cell.compare_and_set(seen, seen + 1):
                # Do not read the cell again: it may have moved on already.
                return seen + 1

    def get(self) -> int:
        """Return the current value."""
        return self._cell.get()


class WriteHeavyCounter:
    """A counter for many writers and few readers. It starts at 0.

    The count is kept in the given number of parts. Every thread stays with
    one part. The first `parts` threads that increment get different parts.
    Raise ValueError unless parts is an integer of at least 1.
    """

    def __init__(self, parts: int = 16) -> None:
        _check_int("parts", parts)
        if parts < 1:
            raise ValueError("parts must be at least 1")
        self._values = [0] * parts
        self._locks = [threading.Lock() for _ in range(parts)]
        self._home = threading.local()  # .index is the part of this thread
        self._next_home = 0
        self._assign_lock = threading.Lock()

    def _home_index(self) -> int:
        index = getattr(self._home, "index", None)
        if index is None:
            # Round robin. Do not use get_ident() % parts: thread identifiers
            # can be aligned addresses, and then all of them pick one part.
            with self._assign_lock:
                index = self._next_home
                self._next_home = (index + 1) % len(self._values)
            self._home.index = index
        return index

    def increment(self) -> None:
        """Add 1 and return None."""
        index = self._home_index()
        with self._locks[index]:
            self._values[index] += 1

    def part_values(self) -> List[int]:
        """Return a new list with the count held by each part."""
        snapshot = []
        for index, lock in enumerate(self._locks):
            with lock:  # One lock at a time, so a reader never stops everyone.
                snapshot.append(self._values[index])
        return snapshot

    def get(self) -> int:
        """Return a total that was correct at some moment during this call."""
        return sum(self.part_values())


class BoundedCounter:
    """A counter that starts at 0 and never passes limit.

    Raise ValueError unless limit is an integer of at least 0.
    """

    def __init__(self, limit: int) -> None:
        _check_int("limit", limit)
        if limit < 0:
            raise ValueError("limit must not be negative")
        self._limit = limit
        self._value = 0
        self._lock = threading.Lock()

    def try_increment(self) -> Optional[int]:
        """Add 1 and return the new value, or return None at the limit."""
        with self._lock:  # The check and the update share one lock hold.
            if self._value >= self._limit:
                return None
            self._value += 1
            return self._value

    def get(self) -> int:
        """Return the current value."""
        with self._lock:
            return self._value


def _check_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
