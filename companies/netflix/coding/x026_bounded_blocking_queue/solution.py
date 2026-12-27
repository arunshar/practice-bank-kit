"""Bounded queue shared by producer and consumer threads (x026)."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from typing import Any


def _check_capacity(capacity: int) -> int:
    # bool is a subclass of int, so True would otherwise pass as capacity 1.
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
        raise ValueError("capacity must be an integer of at least 1")
    return capacity


class BoundedBlockingQueue:
    """First-in, first-out queue that holds at most `capacity` values.

    Any number of threads may call the methods at the same time.
    Raise ValueError if capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_capacity(capacity)
        self._items: deque[Any] = deque()
        mutex = threading.Lock()
        # Both conditions share ONE mutex, so a check and the change that
        # follows it form a single atomic step.
        self._not_full = threading.Condition(mutex)
        self._not_empty = threading.Condition(mutex)

    def enqueue(self, value: Any) -> None:
        """Add value at the back. Block while the queue is full."""
        with self._not_full:
            while len(self._items) >= self._capacity:
                self._not_full.wait()  # Releases the mutex while asleep.
            self._items.append(value)
            self._not_empty.notify()  # One new item can serve one consumer.

    def dequeue(self) -> Any:
        """Remove and return the front value. Block while the queue is empty."""
        with self._not_empty:
            while not self._items:
                self._not_empty.wait()
            value = self._items.popleft()
            self._not_full.notify()  # One free slot can serve one producer.
            return value

    def size(self) -> int:
        """Return the number of values that the queue holds right now."""
        with self._not_empty:
            return len(self._items)


class QueueClosed(Exception):
    """Raised when a closed queue cannot complete a call."""


def _deadline_after(timeout: float | None) -> float | None:
    if timeout is None:
        return None
    if math.isnan(timeout) or timeout < 0:
        raise ValueError("timeout must be None or a number of at least 0")
    # The monotonic clock does not jump when the wall clock is adjusted.
    return time.monotonic() + timeout


class ClosableBlockingQueue:
    """Bounded first-in, first-out queue with time limits and shutdown.

    Raise ValueError if capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_capacity(capacity)
        self._items: deque[Any] = deque()
        self._closed = False
        mutex = threading.Lock()
        self._not_full = threading.Condition(mutex)
        self._not_empty = threading.Condition(mutex)

    @staticmethod
    def _wait(condition: threading.Condition, deadline: float | None) -> None:
        """Sleep once. Raise TimeoutError if the deadline has passed."""
        if deadline is None:
            condition.wait()
            return
        # Recompute the time left, so repeated wake-ups cannot extend it.
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("the time limit passed")
        condition.wait(min(remaining, threading.TIMEOUT_MAX))

    def enqueue(self, value: Any, timeout: float | None = None) -> None:
        """Add value at the back, blocking while the queue is full.

        Raise QueueClosed if the queue is closed before the value is added.
        Raise TimeoutError if there is still no room after timeout seconds.
        None means no limit, and 0 means one attempt without blocking.
        Raise ValueError if timeout is negative or NaN.
        """
        deadline = _deadline_after(timeout)
        with self._not_full:
            while not self._closed and len(self._items) >= self._capacity:
                self._wait(self._not_full, deadline)
            if self._closed:
                raise QueueClosed("enqueue on a closed queue")
            self._items.append(value)
            self._not_empty.notify()

    def dequeue(self, timeout: float | None = None) -> Any:
        """Remove and return the front value, blocking while there is none.

        Values that were added before the close can still be removed.
        Raise QueueClosed if the queue is closed and has no values left.
        Raise TimeoutError if there is still no value after timeout seconds.
        None means no limit, and 0 means one attempt without blocking.
        Raise ValueError if timeout is negative or NaN.
        """
        deadline = _deadline_after(timeout)
        with self._not_empty:
            while not self._items and not self._closed:
                self._wait(self._not_empty, deadline)
            if not self._items:
                raise QueueClosed("dequeue on a closed and empty queue")
            value = self._items.popleft()
            self._not_full.notify()
            return value

    def size(self) -> int:
        """Return the number of values that the queue holds right now."""
        with self._not_empty:
            return len(self._items)

    def close(self) -> None:
        """Refuse new values and release every blocked call.

        A second call has no effect.
        """
        with self._not_full:
            self._closed = True
            # The new state concerns every waiter, so wake all of them.
            self._not_full.notify_all()
            self._not_empty.notify_all()


class FairBlockingQueue:
    """Bounded first-in, first-out queue that serves blocked calls in order.

    Blocked enqueue calls finish in the order in which they started to wait, and
    so do blocked dequeue calls.
    Raise ValueError if capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_capacity(capacity)
        self._items: deque[Any] = deque()
        # This class uses plain locks only. Each blocked call sleeps on a private
        # "gate" lock that starts out held, and the call that serves it opens it.
        # threading.Lock may be released by a different thread, so it can do this.
        self._mutex = threading.Lock()
        self._producers: deque[tuple[threading.Lock, Any]] = deque()
        self._consumers: deque[tuple[threading.Lock, list[Any]]] = deque()

    @staticmethod
    def _closed_gate() -> threading.Lock:
        gate = threading.Lock()
        gate.acquire()
        return gate

    def enqueue(self, value: Any) -> None:
        """Add value at the back. Block while the queue is full."""
        with self._mutex:
            if self._consumers:
                # A waiting consumer implies an empty queue, so the value may
                # go straight to the consumer that has waited longest.
                gate, slot = self._consumers.popleft()
                slot.append(value)
                gate.release()
                return
            if len(self._items) < self._capacity:
                self._items.append(value)
                return
            gate = self._closed_gate()
            self._producers.append((gate, value))
        gate.acquire()  # Sleep outside the mutex until a consumer opens it.

    def dequeue(self) -> Any:
        """Remove and return the front value. Block while the queue is empty."""
        with self._mutex:
            if self._items:
                value = self._items.popleft()
                if self._producers:
                    # Fill the free slot for the oldest producer right here, so
                    # that no newcomer can take the slot first.
                    gate, pending = self._producers.popleft()
                    self._items.append(pending)
                    gate.release()
                return value
            gate = self._closed_gate()
            slot: list[Any] = []
            self._consumers.append((gate, slot))
        gate.acquire()
        return slot[0]

    def size(self) -> int:
        """Return the number of values that the queue holds right now.

        The value of a blocked enqueue call does not count.
        """
        with self._mutex:
            return len(self._items)

    def waiting(self) -> tuple[int, int]:
        """Return (number of blocked enqueue calls, number of blocked dequeue calls)."""
        with self._mutex:
            return len(self._producers), len(self._consumers)
