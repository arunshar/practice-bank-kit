"""Reference solution for f028: a priority task executor with duplicate IDs."""

from __future__ import annotations

import heapq
from itertools import count
from typing import Any, Callable, Hashable, Optional

# (priority key, timestamp key, ticket, task_id). A smaller tuple runs sooner.
# Tickets are unique, so a comparison never reaches task_id.
_Entry = tuple[int, int, int, Hashable]


def _check_int(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _check_request(task_id: Hashable, priority: int, timestamp: int) -> None:
    if task_id is None:
        raise ValueError("task_id must not be None")
    hash(task_id)  # Raises TypeError before anything is stored.
    _check_int("priority", priority)
    _check_int("timestamp", timestamp)


def _pop_fresh(heap: list[_Entry], executed: set[Hashable]) -> Optional[Hashable]:
    """Pop entries until one has an ID outside executed, and return that ID."""
    while heap:
        task_id = heapq.heappop(heap)[3]
        if task_id not in executed:
            return task_id
    return None


class TaskExecutor:
    """Store requests to run tasks and execute each task ID at most once.

    By default the larger priority goes first, then the earlier timestamp, then
    the request that was added first. Set larger_first or earlier_first to False
    to reverse that one direction.
    """

    def __init__(self, *, larger_first: bool = True, earlier_first: bool = True) -> None:
        self._priority_sign = -1 if larger_first else 1
        self._timestamp_sign = 1 if earlier_first else -1
        self._heap: list[_Entry] = []
        self._executed: set[Hashable] = set()
        self._tickets = count()

    def addTask(self, task_id: Hashable, priority: int, timestamp: int) -> None:
        """Record one request. It has no effect if task_id already executed.

        Raise ValueError if task_id is None, or if priority or timestamp is not
        an integer. Raise TypeError if task_id is not hashable.
        """
        _check_request(task_id, priority, timestamp)
        if task_id in self._executed:
            return  # The request could only be skipped later.
        entry = (
            self._priority_sign * priority,
            self._timestamp_sign * timestamp,
            next(self._tickets),
            task_id,
        )
        heapq.heappush(self._heap, entry)

    def executeTask(self) -> Optional[Hashable]:
        """Execute the next task that has not executed yet and return its ID.

        Return None if no such task is left.
        """
        task_id = _pop_fresh(self._heap, self._executed)
        if task_id is not None:
            self._executed.add(task_id)
        return task_id


class CompactTaskExecutor:
    """Return the same answers as a default TaskExecutor, with limited storage."""

    def __init__(self) -> None:
        # The heap holds only the best request of each waiting ID.
        self._heap: list[_Entry] = []
        self._position: dict[Hashable, int] = {}  # task_id -> index in the heap
        self._executed: set[Hashable] = set()
        self._tickets = count()

    def recordCount(self) -> int:
        """Return the number of stored requests.

        This must equal the number of distinct task IDs that are waiting.
        """
        return len(self._heap)

    def addTask(self, task_id: Hashable, priority: int, timestamp: int) -> None:
        """Record one request. It has no effect if task_id already executed.

        Raise ValueError if task_id is None, or if priority or timestamp is not
        an integer. Raise TypeError if task_id is not hashable.
        """
        _check_request(task_id, priority, timestamp)
        if task_id in self._executed:
            return
        entry = (-priority, timestamp, next(self._tickets), task_id)
        index = self._position.get(task_id)
        if index is None:
            self._heap.append(entry)
            self._sift_up(len(self._heap) - 1, entry)
        elif entry < self._heap[index]:
            self._sift_up(index, entry)  # A better request can only move up.

    def executeTask(self) -> Optional[Hashable]:
        """Execute the next task that has not executed yet and return its ID.

        Return None if no such task is left.
        """
        if not self._heap:
            return None
        task_id = self._heap[0][3]
        del self._position[task_id]
        self._executed.add(task_id)
        last = self._heap.pop()
        if self._heap:
            self._sift_down(0, last)  # The last entry fills the hole.
        return task_id

    def _place(self, index: int, entry: _Entry) -> None:
        self._heap[index] = entry
        self._position[entry[3]] = index

    def _sift_up(self, index: int, entry: _Entry) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if self._heap[parent] < entry:
                break
            self._place(index, self._heap[parent])
            index = parent
        self._place(index, entry)

    def _sift_down(self, index: int, entry: _Entry) -> None:
        size = len(self._heap)
        while (child := 2 * index + 1) < size:
            if child + 1 < size and self._heap[child + 1] < self._heap[child]:
                child += 1
            if entry < self._heap[child]:
                break
            self._place(index, self._heap[child])
            index = child
        self._place(index, entry)


class TaskRunner:
    """Store requests in the default order and perform the work itself.

    If consume_on_failure is True, a task ID whose work raised an exception
    never runs again. If it is False, that ID may run again through another
    request. A run that succeeds uses up the ID in both cases.
    """

    def __init__(self, work: Callable[[Hashable], Any], consume_on_failure: bool) -> None:
        self._work = work
        self._consume_on_failure = consume_on_failure
        self._heap: list[_Entry] = []
        self._used: set[Hashable] = set()
        self._tickets = count()
        self._running = False

    def addTask(self, task_id: Hashable, priority: int, timestamp: int) -> None:
        """Record one request. It has no effect if task_id is used up.

        Raise ValueError if task_id is None, or if priority or timestamp is not
        an integer. Raise TypeError if task_id is not hashable.
        """
        _check_request(task_id, priority, timestamp)
        if task_id not in self._used:
            heapq.heappush(
                self._heap, (-priority, timestamp, next(self._tickets), task_id)
            )

    def runTask(self) -> Optional[tuple[Hashable, Any]]:
        """Run work on the next task ID and return (task_id, result of work).

        Return None if nothing is left. An exception from work reaches the
        caller, and the failed request is not kept. Raise RuntimeError if this
        is called from inside work.
        """
        if self._running:
            raise RuntimeError("runTask must not be called from inside work")
        task_id = _pop_fresh(self._heap, self._used)
        if task_id is None:
            return None
        if self._consume_on_failure:
            self._used.add(task_id)  # Commit before the work starts.
        self._running = True
        try:
            result = self._work(task_id)
        finally:
            self._running = False
        self._used.add(task_id)  # Reached only when the work succeeded.
        return task_id, result
