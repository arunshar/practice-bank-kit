"""Priority task scheduler with cancellation.

TaskScheduler uses a binary heap with lazy deletion, so cancelling is cheap and
stale heap entries are skipped later. StrictTaskScheduler uses an indexed binary
heap, so every single call is O(log n). CallScheduler builds on TaskScheduler
and runs stored function calls by priority, in arrival order or by time.
"""

from __future__ import annotations

import heapq
from itertools import count
from typing import Any, Callable, Hashable, Optional

# (negated priority, sequence number, task id)
Entry = tuple[int, int, Hashable]


def _require_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _require_task(task_id: Hashable, priority: int) -> None:
    if task_id is None:
        raise ValueError("task_id must not be None")
    _require_int("priority", priority)


class TaskScheduler:
    """Priority scheduler with lazy deletion and amortized O(log n) calls.

    Larger priorities run first, and equal priorities run in insertion order.
    """

    _MIN_STALE = 64

    def __init__(self) -> None:
        self._heap: list[Entry] = []
        self._active: dict[Hashable, Entry] = {}
        self._sequence = count()
        self._stale = 0

    def __len__(self) -> int:
        """Return the number of active tasks."""
        return len(self._active)

    def insert(self, task_id: Hashable, priority: int) -> None:
        """Add a task. Raise ValueError on bad input or an active duplicate."""
        _require_task(task_id, priority)
        if task_id in self._active:
            raise ValueError("task_id is already active")
        self._push(task_id, priority)

    def delete(self, task_id: Hashable) -> bool:
        """Cancel a task and report whether it was active."""
        if task_id not in self._active:
            return False
        del self._active[task_id]
        self._stale += 1
        self._maybe_rebuild()
        return True

    def peek(self) -> Optional[Hashable]:
        """Return the id of the next task without removing it, or None."""
        self._discard_stale()
        return self._heap[0][2] if self._heap else None

    def execute(self) -> Optional[Hashable]:
        """Remove the next task and return its id, or None if there is none."""
        self._discard_stale()
        if not self._heap:
            return None
        task_id = heapq.heappop(self._heap)[2]
        del self._active[task_id]
        self._maybe_rebuild()
        return task_id

    def change_priority(self, task_id: Hashable, priority: int) -> bool:
        """Move an active task to a new priority and report whether it exists."""
        _require_int("priority", priority)
        entry = self._active.get(task_id)
        if entry is None:
            return False
        if entry[0] != -priority:
            self._push(task_id, priority)
            self._stale += 1
            self._maybe_rebuild()
        return True

    def _push(self, task_id: Hashable, priority: int) -> None:
        entry = (-priority, next(self._sequence), task_id)
        self._active[task_id] = entry
        heapq.heappush(self._heap, entry)

    def _is_current(self, entry: Entry) -> bool:
        """Return True if the entry matches the active record of its task."""
        active = self._active.get(entry[2])
        return active is not None and active[0] == entry[0]

    def _discard_stale(self) -> None:
        while self._heap and not self._is_current(self._heap[0]):
            heapq.heappop(self._heap)
            self._stale -= 1

    def _maybe_rebuild(self) -> None:
        """Drop stale entries once they outnumber the active tasks."""
        if self._stale > len(self._active) + self._MIN_STALE:
            self._heap = [entry for entry in self._heap if self._is_current(entry)]
            heapq.heapify(self._heap)
            self._stale = 0


class StrictTaskScheduler:
    """Same behavior as TaskScheduler with O(log n) work in every call.

    A map from task id to heap index lets delete and change_priority reach
    their entry directly, so the heap never holds a cancelled task.
    """

    def __init__(self) -> None:
        self._heap: list[Entry] = []
        self._index: dict[Hashable, int] = {}
        self._sequence = count()

    def __len__(self) -> int:
        """Return the number of active tasks."""
        return len(self._heap)

    def insert(self, task_id: Hashable, priority: int) -> None:
        """Add a task. Raise ValueError on bad input or an active duplicate."""
        _require_task(task_id, priority)
        if task_id in self._index:
            raise ValueError("task_id is already active")
        self._heap.append((-priority, next(self._sequence), task_id))
        self._index[task_id] = len(self._heap) - 1
        self._sift_up(len(self._heap) - 1)

    def delete(self, task_id: Hashable) -> bool:
        """Cancel a task and report whether it was active."""
        index = self._index.get(task_id)
        if index is None:
            return False
        self._remove_at(index)
        return True

    def peek(self) -> Optional[Hashable]:
        """Return the id of the next task without removing it, or None."""
        return self._heap[0][2] if self._heap else None

    def execute(self) -> Optional[Hashable]:
        """Remove the next task and return its id, or None if there is none."""
        if not self._heap:
            return None
        task_id = self._heap[0][2]
        self._remove_at(0)
        return task_id

    def change_priority(self, task_id: Hashable, priority: int) -> bool:
        """Move an active task to a new priority and report whether it exists."""
        _require_int("priority", priority)
        index = self._index.get(task_id)
        if index is None:
            return False
        old_key = self._heap[index][0]
        if old_key == -priority:
            return True
        self._heap[index] = (-priority, next(self._sequence), task_id)
        if -priority < old_key:
            self._sift_up(index)
        else:
            self._sift_down(index)
        return True

    def _remove_at(self, index: int) -> None:
        """Remove the entry at index and restore the heap order."""
        self._swap(index, len(self._heap) - 1)
        removed = self._heap.pop()
        del self._index[removed[2]]
        if index < len(self._heap):
            self._sift_down(index)

    def _swap(self, i: int, j: int) -> None:
        heap = self._heap
        heap[i], heap[j] = heap[j], heap[i]
        self._index[heap[i][2]] = i
        self._index[heap[j][2]] = j

    def _sift_up(self, index: int) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if self._heap[parent] < self._heap[index]:
                return
            self._swap(index, parent)
            index = parent

    def _sift_down(self, index: int) -> None:
        size = len(self._heap)
        while True:
            smallest = index
            for child in (2 * index + 1, 2 * index + 2):
                if child < size and self._heap[child] < self._heap[smallest]:
                    smallest = child
            if smallest == index:
                return
            self._swap(index, smallest)
            index = smallest


class CallScheduler:
    """Store function calls with their arguments and run them one at a time.

    The policy is "priority" (largest first), "fifo" (oldest first) or "time"
    (earliest run_at first). Ties run in the order they were added.
    """

    _POLICIES = ("priority", "fifo", "time")

    def __init__(self, policy: str = "priority") -> None:
        if policy not in self._POLICIES:
            raise ValueError("unknown policy")
        self._policy = policy
        self._scheduler = TaskScheduler()
        self._calls: dict[int, tuple[Callable[..., Any], tuple[Any, ...], int]] = {}
        self._handles = count(1)

    def __len__(self) -> int:
        """Return the number of waiting calls."""
        return len(self._calls)

    def add(
        self,
        function: Callable[..., Any],
        *args: Any,
        priority: int = 0,
        run_at: int = 0,
    ) -> int:
        """Store function(*args) and return its handle: 1, 2, 3 and so on."""
        if not callable(function):
            raise ValueError("function must be callable")
        _require_int("priority", priority)
        _require_int("run_at", run_at)
        if self._policy == "priority":
            rank = priority
        elif self._policy == "time":
            rank = -run_at
        else:
            rank = 0
        handle = next(self._handles)
        self._scheduler.insert(handle, rank)
        self._calls[handle] = (function, args, run_at)
        return handle

    def cancel(self, handle: int) -> bool:
        """Cancel a waiting call and report whether it was waiting."""
        if not self._scheduler.delete(handle):
            return False
        del self._calls[handle]
        return True

    def run_next(self, now: int = 0) -> Optional[tuple[int, Any]]:
        """Run the next call that is due and return (handle, result).

        Return None if no call can run. The call is removed before it runs, and
        an exception from the function reaches the caller.
        """
        _require_int("now", now)
        handle = self._scheduler.peek()
        if handle is None:
            return None
        function, args, run_at = self._calls[handle]
        if run_at > now:
            return None
        self._scheduler.execute()
        del self._calls[handle]
        return handle, function(*args)
