"""Ring buffer with one producer and several consumers.

SharedRingBuffer is the base problem. Real C++17 versions are in spmc_ring.hpp,
because Python cannot show C++ memory ordering.
"""
from __future__ import annotations

import math
import threading
from typing import Any, Optional


def _check_int(name: str, value: Any, low: int) -> int:
    """Reject bools, non-integers and values below `low`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}")
    return value


def _check_timeout(timeout: Any) -> Optional[float]:
    """Return a wait time that the threading module accepts. None means no limit."""
    if timeout is None:
        return None
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be None or a number of seconds")
    if not timeout >= 0 or timeout == math.inf:  # `not >=` also rejects NaN
        raise ValueError("timeout must be finite and at least 0")
    return min(timeout, threading.TIMEOUT_MAX)


# ------------------------------------------------ base: each item goes to one consumer

class SharedRingBuffer:
    """Fixed-size buffer in which each item goes to exactly one of many consumers."""

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        self._slots: list[Any] = [None] * capacity
        self._head = 0  # items removed so far
        self._tail = 0  # items added so far, so tail - head items are held
        self._closed = False
        # Both conditions share one lock, so every method sees a consistent state.
        lock = threading.Lock()
        self._not_empty = threading.Condition(lock)  # consumers wait here
        self._not_full = threading.Condition(lock)  # the producer waits here

    def __len__(self) -> int:
        """Return the number of items held at this moment."""
        with self._not_empty:
            return self._tail - self._head

    def push(self, item: Any, timeout: Optional[float] = None) -> bool:
        """Wait for a free place and add the item. Return False on timeout or if the buffer is closed."""
        limit = _check_timeout(timeout)
        with self._not_full:
            # wait_for tests the condition again after each wakeup.
            self._not_full.wait_for(
                lambda: self._closed or self._tail - self._head < self._capacity, limit)
            if self._closed or self._tail - self._head >= self._capacity:
                return False
            self._slots[self._tail % self._capacity] = item
            self._tail += 1
            self._not_empty.notify()  # one new item can serve one consumer
            return True

    def try_push(self, item: Any) -> bool:
        """Add the item without waiting. Return False if the buffer is full or closed."""
        return self.push(item, 0)

    def pop(self, timeout: Optional[float] = None) -> tuple[bool, Any]:
        """Wait for an item. Return (True, oldest item), or (False, None) on timeout or if closed and empty."""
        limit = _check_timeout(timeout)
        with self._not_empty:
            self._not_empty.wait_for(
                lambda: self._closed or self._tail > self._head, limit)
            if self._tail == self._head:
                return False, None
            item = self._take()
            self._not_full.notify()
            return True, item

    def try_pop(self) -> tuple[bool, Any]:
        """Return (True, oldest item) without waiting, or (False, None) if the buffer is empty."""
        return self.pop(0)

    def try_pop_many(self, limit: int) -> list[Any]:
        """Follow-up 3: Remove up to `limit` of the oldest items at once and return them, oldest first."""
        _check_int("limit", limit, 1)
        with self._not_empty:
            batch = [self._take() for _ in range(min(limit, self._tail - self._head))]
            if batch:
                self._not_full.notify(len(batch))
            return batch

    def close(self) -> None:
        """Refuse all later pushes and let waiting calls return. Items already held can still be popped."""
        with self._not_empty:
            self._closed = True
            self._not_empty.notify_all()  # every waiting consumer must see the flag
            self._not_full.notify_all()

    def is_closed(self) -> bool:
        """Return True after close() was called."""
        with self._not_empty:
            return self._closed

    def _take(self) -> Any:
        """Remove the oldest item. The caller holds the lock and knows that one exists."""
        slot = self._head % self._capacity
        item = self._slots[slot]
        self._slots[slot] = None  # do not keep a popped object alive
        self._head += 1
        return item


# --------------------------------------------- variant 1: each item goes to every consumer

class BroadcastRingBuffer:
    """Variant 1: Fixed-size buffer in which every consumer reads every item."""

    def __init__(self, capacity: int, consumers: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        _check_int("consumers", consumers, 1)
        self._slots: list[Any] = [None] * capacity
        self._tail = 0
        self._next: list[Optional[int]] = [0] * consumers  # None means detached
        self._slowest = 0  # a lower bound on every attached cursor
        self._lock = threading.Lock()

    def try_push(self, item: Any) -> bool:
        """Add the item without waiting. Return False if an attached consumer still needs the place."""
        with self._lock:
            if self._tail - self._slowest >= self._capacity:
                # The old bound says "full", so look at the real cursors now.
                self._slowest = min((n for n in self._next if n is not None),
                                    default=self._tail)
                if self._tail - self._slowest >= self._capacity:
                    return False
            self._slots[self._tail % self._capacity] = item
            self._tail += 1
            return True

    def try_pop(self, consumer: int) -> tuple[bool, Any]:
        """Return (True, next item for this consumer), or (False, None) if it has read everything."""
        with self._lock:
            position = self._position(consumer)
            if position == self._tail:
                return False, None
            self._next[consumer] = position + 1
            return True, self._slots[position % self._capacity]

    def unread(self, consumer: int) -> int:
        """Return how many items this consumer has not read yet."""
        with self._lock:
            return self._tail - self._position(consumer)

    def detach(self, consumer: int) -> None:
        """Follow-up 4: Remove this consumer for good, so that it no longer holds back the producer."""
        with self._lock:
            self._position(consumer)
            self._next[consumer] = None

    def _position(self, consumer: int) -> int:
        """Return the cursor of an attached consumer. The caller holds the lock."""
        _check_int("consumer", consumer, 0)
        if consumer >= len(self._next):
            raise ValueError("there is no such consumer")
        position = self._next[consumer]
        if position is None:
            raise ValueError("this consumer is detached")
        return position


# --------------------------------------- variant 2: the producer overwrites the oldest item

class OverwritingRingBuffer:
    """Variant 2: Every consumer reads the stream, and a push succeeds in every state."""

    def __init__(self, capacity: int, consumers: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        _check_int("consumers", consumers, 1)
        self._slots: list[Any] = [None] * capacity
        self._tail = 0
        self._next = [0] * consumers
        self._lock = threading.Lock()

    def push(self, item: Any) -> None:
        """Add the item. When the buffer is full, the item replaces the oldest one."""
        with self._lock:
            self._slots[self._tail % self._capacity] = item
            self._tail += 1

    def try_pop(self, consumer: int) -> tuple[bool, Any, int]:
        """Return (True, item, missed) for the oldest unread item still held, or (False, None, 0)."""
        _check_int("consumer", consumer, 0)
        if consumer >= len(self._next):
            raise ValueError("there is no such consumer")
        with self._lock:
            wanted = self._next[consumer]
            if wanted == self._tail:
                return False, None, 0
            position = max(wanted, self._tail - self._capacity)  # skip what was overwritten
            self._next[consumer] = position + 1
            return True, self._slots[position % self._capacity], position - wanted


# ------------------------------------------- variant 3: the circular deque interface

class CircularDeque:
    """Variant 3: Fixed-size double-ended queue for one thread."""

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        self._slots: list[Any] = [None] * capacity
        self._front = 0  # slot of the first item
        self._size = 0

    def __len__(self) -> int:
        """Return the number of items held."""
        return self._size

    def push_front(self, item: Any) -> bool:
        """Add the item at the front. Return False if the deque is full."""
        if self._size == self._capacity:
            return False
        self._front = (self._front - 1) % self._capacity  # C++: add capacity before the %
        self._slots[self._front] = item
        self._size += 1
        return True

    def push_back(self, item: Any) -> bool:
        """Add the item at the back. Return False if the deque is full."""
        if self._size == self._capacity:
            return False
        self._slots[(self._front + self._size) % self._capacity] = item
        self._size += 1
        return True

    def pop_front(self) -> tuple[bool, Any]:
        """Remove the front item and return (True, item), or return (False, None) if empty."""
        found, item = self.peek_front()
        if found:
            self._slots[self._front] = None
            self._front = (self._front + 1) % self._capacity
            self._size -= 1
        return found, item

    def pop_back(self) -> tuple[bool, Any]:
        """Remove the back item and return (True, item), or return (False, None) if empty."""
        found, item = self.peek_back()
        if found:
            self._slots[(self._front + self._size - 1) % self._capacity] = None
            self._size -= 1
        return found, item

    def peek_front(self) -> tuple[bool, Any]:
        """Return (True, front item) and keep the item, or (False, None) if empty."""
        if self._size == 0:
            return False, None
        return True, self._slots[self._front]

    def peek_back(self) -> tuple[bool, Any]:
        """Return (True, back item) and keep the item, or (False, None) if empty."""
        if self._size == 0:
            return False, None
        return True, self._slots[(self._front + self._size - 1) % self._capacity]
