"""Bounded queue shared by producer and consumer threads (p017)."""

from __future__ import annotations

import json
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

    Any number of threads may call put and get at the same time.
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

    def put(self, value: Any) -> None:
        """Add value at the back. Block while the queue is full."""
        with self._not_full:
            while len(self._items) >= self._capacity:
                self._not_full.wait()  # Releases the mutex while asleep.
            self._items.append(value)
            self._not_empty.notify()  # One new item can serve one getter.

    def get(self) -> Any:
        """Remove and return the front value. Block while the queue is empty."""
        with self._not_empty:
            while not self._items:
                self._not_empty.wait()
            value = self._items.popleft()
            self._not_full.notify()  # One free slot can serve one putter.
            return value


def run_pipeline(capacity: int, items: list[int]) -> list[int]:
    """Send items through one bounded queue and return the consumed values.

    One producer thread inserts every item in order. One consumer thread
    removes the same number of items.
    """
    queue = BoundedBlockingQueue(capacity)
    consumed: list[int] = []

    def produce() -> None:
        for item in items:
            queue.put(item)

    def consume() -> None:
        for _ in range(len(items)):
            consumed.append(queue.get())

    threads = [threading.Thread(target=produce), threading.Thread(target=consume)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return consumed


def run_driver(text: str) -> str:
    """Return the consumed array as compact JSON text.

    text is a JSON object with an integer "capacity" and an integer array
    "items". Raise ValueError if the text does not have that shape.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or "capacity" not in data or "items" not in data:
        raise ValueError("expected an object with capacity and items")
    items = data["items"]
    if not isinstance(items, list) or any(
        isinstance(item, bool) or not isinstance(item, int) for item in items
    ):
        raise ValueError("items must be an array of integers")
    return json.dumps(run_pipeline(data["capacity"], items), separators=(",", ":"))


class QueueClosed(Exception):
    """Raised when a closed queue cannot complete a call."""


def _deadline_after(timeout: float | None) -> float | None:
    if timeout is None:
        return None
    if timeout < 0 or math.isnan(min(timeout, 1e18)):
        raise ValueError("timeout must be None or a number of at least 0")
    # The monotonic clock does not jump when the wall clock is adjusted.
    return time.monotonic() + min(timeout, 1e18)  # A huge int cannot overflow.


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

    def put(self, value: Any, timeout: float | None = None) -> None:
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
                raise QueueClosed("put on a closed queue")
            self._items.append(value)
            self._not_empty.notify()

    def get(self, timeout: float | None = None) -> Any:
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
                raise QueueClosed("get on a closed and empty queue")
            value = self._items.popleft()
            self._not_full.notify()
            return value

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

    Blocked put calls finish in the order in which they started to wait, and
    so do blocked get calls.
    Raise ValueError if capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_capacity(capacity)
        self._items: deque[Any] = deque()
        # This class uses plain locks only. Each blocked call sleeps on a private
        # "gate" lock that starts out held, and the call that serves it opens it.
        # threading.Lock may be released by a different thread, so it can do this.
        self._mutex = threading.Lock()
        self._putters: deque[tuple[threading.Lock, Any]] = deque()
        self._getters: deque[tuple[threading.Lock, list[Any]]] = deque()

    @staticmethod
    def _closed_gate() -> threading.Lock:
        gate = threading.Lock()
        gate.acquire()
        return gate

    def put(self, value: Any) -> None:
        """Add value at the back. Block while the queue is full."""
        with self._mutex:
            if self._getters:
                # A waiting getter implies an empty queue, so the value may
                # go straight to the getter that has waited longest.
                gate, slot = self._getters.popleft()
                slot.append(value)
                gate.release()
                return
            if len(self._items) < self._capacity:
                self._items.append(value)
                return
            gate = self._closed_gate()
            self._putters.append((gate, value))
        gate.acquire()  # Sleep outside the mutex until a getter opens it.

    def get(self) -> Any:
        """Remove and return the front value. Block while the queue is empty."""
        with self._mutex:
            if self._items:
                value = self._items.popleft()
                if self._putters:
                    # Fill the free slot for the oldest putter right here, so
                    # that no newcomer can take the slot first.
                    gate, pending = self._putters.popleft()
                    self._items.append(pending)
                    gate.release()
                return value
            gate = self._closed_gate()
            slot: list[Any] = []
            self._getters.append((gate, slot))
        gate.acquire()
        return slot[0]

    def waiting(self) -> tuple[int, int]:
        """Return (number of blocked put calls, number of blocked get calls)."""
        with self._mutex:
            return len(self._putters), len(self._getters)
