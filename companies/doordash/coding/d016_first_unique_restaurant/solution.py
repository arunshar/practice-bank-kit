"""d016: First unique restaurant in an order stream."""
from __future__ import annotations

import threading
from collections import deque
from typing import Optional

NO_UNIQUE = -1


def _check_id(restaurant_id: int) -> None:
    """Reject anything that is not an integer of 0 or more (bool is a subclass of int)."""
    if (not isinstance(restaurant_id, int) or isinstance(restaurant_id, bool)
            or restaurant_id < 0):
        raise ValueError(f"restaurant_id must be an integer >= 0, got {restaurant_id!r}")


# ---------------------------------------------------------------- base problem

class _Node:
    """One link of the doubly linked list of restaurants that have exactly one order."""

    __slots__ = ("restaurant_id", "prev", "next")

    def __init__(self, restaurant_id: int = NO_UNIQUE) -> None:
        self.restaurant_id = restaurant_id
        # A new node points at itself, so a lone sentinel is an empty circular list.
        self.prev: _Node = self
        self.next: _Node = self


class FirstUniqueRestaurant:
    """Base problem."""

    def __init__(self) -> None:
        # The sentinel sits between the tail and the head, so no link is ever None.
        self._sentinel = _Node()
        # Missing key: no order yet. Node: exactly one order. None: two or more orders.
        self._record: dict[int, Optional[_Node]] = {}

    def add(self, restaurant_id: int) -> None:
        """Record one order for this restaurant."""
        _check_id(restaurant_id)
        if restaurant_id not in self._record:
            node = _Node(restaurant_id)
            self._append(node)
            self._record[restaurant_id] = node
            return
        node = self._record[restaurant_id]
        if node is not None:            # this is the second order
            self._unlink(node)
            self._record[restaurant_id] = None
        # From the third order on, nothing changes.

    def showFirstUnique(self) -> int:
        """Return the earliest restaurant with exactly one order, or NO_UNIQUE if there is none."""
        # The sentinel itself carries NO_UNIQUE, so the empty case needs no branch.
        return self._sentinel.next.restaurant_id

    def _append(self, node: _Node) -> None:
        tail = self._sentinel.prev
        node.prev, node.next = tail, self._sentinel
        tail.next = node
        self._sentinel.prev = node

    @staticmethod
    def _unlink(node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev


# ------------------------------------------------- variant 1: one lock for all

class ThreadSafeFirstUnique:
    """Variant 1."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._inner = FirstUniqueRestaurant()

    def add(self, restaurant_id: int) -> None:
        """Record one order for this restaurant."""
        with self._lock:
            self._inner.add(restaurant_id)

    def showFirstUnique(self) -> int:
        """Return the earliest restaurant with exactly one order, or NO_UNIQUE if there is none."""
        with self._lock:
            return self._inner.showFirstUnique()


# ------------------------------- variant 2: striped locks and lazy removal

_STRIPE_COUNT = 16


class _Entry:
    """A queued restaurant. The flag changes once, from True to False."""

    __slots__ = ("restaurant_id", "is_unique")

    def __init__(self, restaurant_id: int) -> None:
        self.restaurant_id = restaurant_id
        self.is_unique = True


class LowContentionFirstUnique:
    """Variant 2."""

    def __init__(self) -> None:
        # Each stripe owns the records of the IDs that map to it.
        self._stripe_locks = [threading.Lock() for _ in range(_STRIPE_COUNT)]
        self._stripes: list[dict[int, _Entry]] = [{} for _ in range(_STRIPE_COUNT)]
        # Arrival order of first orders. It may hold entries that are no longer unique.
        self._queue_lock = threading.Lock()
        self._queue: deque[_Entry] = deque()

    def add(self, restaurant_id: int) -> None:
        """Record one order for this restaurant."""
        _check_id(restaurant_id)
        stripe = restaurant_id % _STRIPE_COUNT
        with self._stripe_locks[stripe]:
            records = self._stripes[stripe]
            entry = records.get(restaurant_id)
            if entry is not None:
                entry.is_unique = False     # leave it in the queue for a reader to drop
                return
            entry = _Entry(restaurant_id)
            records[restaurant_id] = entry
            # Lock order is stripe, then queue. A reader takes only the queue lock,
            # so the two locks cannot deadlock.
            with self._queue_lock:
                self._queue.append(entry)

    def showFirstUnique(self) -> int:
        """Return the earliest restaurant with exactly one order, or NO_UNIQUE if there is none."""
        with self._queue_lock:
            while self._queue:
                head = self._queue[0]
                if head.is_unique:
                    return head.restaurant_id
                self._queue.popleft()       # a repeated ID never becomes unique again
            return NO_UNIQUE


# ------------------------------------------------ variant 3: freeing records

class ReclaimableFirstUnique(FirstUniqueRestaurant):
    """Variant 3."""

    def retire(self, restaurant_id: int) -> bool:
        """Return True if the record of a repeated restaurant was freed, and False otherwise."""
        _check_id(restaurant_id)
        # The default is a non-None value, so a missing ID differs from a repeated one.
        if self._record.get(restaurant_id, self._sentinel) is not None:
            return False
        del self._record[restaurant_id]
        return True

    def records_held(self) -> int:
        """Return the number of restaurants that this object still has a record for."""
        return len(self._record)


if __name__ == "__main__":
    stream = FirstUniqueRestaurant()
    for rid in (7, 4, 7, 9):
        stream.add(rid)
        print(f"add({rid}) -> first unique is {stream.showFirstUnique()}")
