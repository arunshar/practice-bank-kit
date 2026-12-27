"""Blocking producer and consumer queues for threads.

The module provides three bounded first-in, first-out queues:

* BoundedBlockingQueue: the base queue with put and get.
* ClosableBlockingQueue: adds time limits and an orderly shutdown.
* FairBlockingQueue: serves blocked calls in arrival order with plain locks.

run_pipeline and run_driver connect one producer thread to one consumer thread.
"""

from __future__ import annotations

import json
import math
import threading
import time
from collections import deque
from typing import Any


def _validate_capacity(capacity: int) -> int:
    """Return capacity, or raise ValueError if it is not an integer of at least 1."""
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
        raise ValueError("capacity must be an integer of at least 1")
    return capacity


class BoundedBlockingQueue:
    """Thread-safe first-in, first-out queue that holds at most `capacity` values.

    Both condition variables share one mutex, so every check and the update that
    follows it are atomic. put and get take O(1) time apart from blocking.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _validate_capacity(capacity)
        self._items: deque[Any] = deque()
        mutex = threading.Lock()
        self._not_full = threading.Condition(mutex)
        self._not_empty = threading.Condition(mutex)

    def put(self, value: Any) -> None:
        """Add value at the back, blocking while the queue is full."""
        with self._not_full:
            while len(self._items) >= self._capacity:
                self._not_full.wait()
            was_empty = not self._items
            self._items.append(value)
            if was_empty:
                self._not_empty.notify()

    def get(self) -> Any:
        """Remove and return the front value, blocking while the queue is empty."""
        with self._not_empty:
            while not self._items:
                self._not_empty.wait()
            was_full = len(self._items) == self._capacity
            value = self._items.popleft()
            if was_full:
                self._not_full.notify()
            return value


def run_pipeline(capacity: int, items: list[int]) -> list[int]:
    """Move items from one producer thread to one consumer thread, in order."""
    queue = BoundedBlockingQueue(capacity)
    consumed: list[int] = []

    def producer() -> None:
        for item in items:
            queue.put(item)

    def consumer() -> None:
        for _ in range(len(items)):
            consumed.append(queue.get())

    workers = [threading.Thread(target=producer), threading.Thread(target=consumer)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    return consumed


def run_driver(text: str) -> str:
    """Parse {"capacity": int, "items": [int, ...]} and return the consumed array.

    The output is compact JSON. Raise ValueError if the input has another shape.
    """
    try:
        data = json.loads(text)
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or not {"capacity", "items"} <= data.keys():
        raise ValueError("expected an object with capacity and items")
    items = data["items"]
    if not isinstance(items, list):
        raise ValueError("items must be an array of integers")
    for item in items:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValueError("items must be an array of integers")
    return json.dumps(run_pipeline(data["capacity"], items), separators=(",", ":"))


class QueueClosed(Exception):
    """Raised when a closed queue cannot complete a call."""


def _to_deadline(timeout: float | None) -> float | None:
    """Convert a relative timeout to a deadline on the monotonic clock."""
    if timeout is None:
        return None
    if timeout < 0 or math.isnan(min(timeout, 1e18)):
        raise ValueError("timeout must be None or a number of at least 0")
    return time.monotonic() + min(timeout, 1e18)  # A huge int cannot overflow.


class ClosableBlockingQueue:
    """Bounded first-in, first-out queue with time limits and shutdown.

    A timeout of None waits without a limit, and 0 makes one attempt. After
    close(), put raises QueueClosed, and get drains the remaining values first.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _validate_capacity(capacity)
        self._items: deque[Any] = deque()
        self._closed = False
        mutex = threading.Lock()
        self._not_full = threading.Condition(mutex)
        self._not_empty = threading.Condition(mutex)

    @staticmethod
    def _wait(condition: threading.Condition, deadline: float | None) -> None:
        """Wait for a signal, and raise TimeoutError once the deadline has passed."""
        if deadline is None:
            condition.wait()
            return
        remaining = max(0.0, deadline - time.monotonic())
        condition.wait(min(remaining, threading.TIMEOUT_MAX))
        if time.monotonic() >= deadline:
            raise TimeoutError("the time limit passed")

    def put(self, value: Any, timeout: float | None = None) -> None:
        """Add value at the back, blocking while the queue is full.

        Raise QueueClosed if the queue is closed, TimeoutError if there is no room
        within timeout seconds, and ValueError if timeout is negative or NaN.
        """
        deadline = _to_deadline(timeout)
        with self._not_full:
            while not self._closed and len(self._items) >= self._capacity:
                self._wait(self._not_full, deadline)
            if self._closed:
                raise QueueClosed("put on a closed queue")
            self._items.append(value)
            self._not_empty.notify()

    def get(self, timeout: float | None = None) -> Any:
        """Remove and return the front value, blocking while the queue is empty.

        Raise QueueClosed if the queue is closed and empty, TimeoutError if no value
        arrives within timeout seconds, and ValueError if timeout is negative or NaN.
        """
        deadline = _to_deadline(timeout)
        with self._not_empty:
            while not self._items and not self._closed:
                self._wait(self._not_empty, deadline)
            if not self._items:
                raise QueueClosed("get on a closed and empty queue")
            value = self._items.popleft()
            self._not_full.notify()
            return value

    def close(self) -> None:
        """Refuse new values and release the blocked calls. Safe to call twice."""
        with self._not_empty:
            self._closed = True
            self._not_empty.notify_all()


class FairBlockingQueue:
    """Bounded first-in, first-out queue that serves blocked calls in order.

    Each blocked call sleeps on its own lock, which is created in the held state.
    The call that serves it completes the work and then releases that lock.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = _validate_capacity(capacity)
        self._items: deque[Any] = deque()
        self._mutex = threading.Lock()
        self._waiting_puts: deque[tuple[threading.Lock, Any]] = deque()
        self._waiting_gets: deque[tuple[threading.Lock, list[Any]]] = deque()

    @staticmethod
    def _held_lock() -> threading.Lock:
        lock = threading.Lock()
        lock.acquire()
        return lock

    def put(self, value: Any) -> None:
        """Add value at the back, blocking while the queue is full."""
        with self._mutex:
            if self._waiting_gets:
                signal, box = self._waiting_gets.popleft()
                box.append(value)
                signal.release()
                return
            if len(self._items) < self._capacity:
                self._items.append(value)
                return
            signal = self._held_lock()
            self._waiting_puts.append((signal, value))
        signal.acquire()

    def get(self) -> Any:
        """Remove and return the front value, blocking while the queue is empty."""
        with self._mutex:
            if self._items:
                value = self._items.popleft()
                if self._waiting_puts:
                    signal, pending = self._waiting_puts.popleft()
                    self._items.append(pending)
                    signal.release()
                return value
            signal = self._held_lock()
            box: list[Any] = []
            self._waiting_gets.append((signal, box))
        signal.acquire()
        return box[0]

    def waiting(self) -> tuple[int, int]:
        """Return (number of blocked put calls, number of blocked get calls)."""
        with self._mutex:
            return len(self._waiting_puts), len(self._waiting_gets)
