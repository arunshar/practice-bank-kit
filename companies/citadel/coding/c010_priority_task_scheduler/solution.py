"""Reference solution for c010: a priority scheduler with cancellation."""

from __future__ import annotations

import heapq
from itertools import count
from typing import Any, Callable, Hashable, Optional


def _check_int(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _check_task(task_id: Hashable, priority: int) -> None:
    if task_id is None:
        raise ValueError("task_id must not be None")
    _check_int("priority", priority)


class TaskScheduler:
    """Hold tasks and hand them out from the highest priority to the lowest.

    Equal priorities are handed out in insertion order.
    """

    # Small heaps are never rebuilt, because the saving would be tiny.
    _SLACK = 64

    def __init__(self) -> None:
        # Heap entries are (-priority, ticket, task_id). Tickets are unique,
        # so a comparison never reaches task_id.
        self._heap: list[tuple[int, int, Hashable]] = []
        # task_id -> (priority, ticket) of its one live heap entry.
        self._active: dict[Hashable, tuple[int, int]] = {}
        self._tickets = count()

    def __len__(self) -> int:
        """Return the number of active tasks."""
        return len(self._active)

    def insert(self, task_id: Hashable, priority: int) -> None:
        """Add an active task.

        Raise ValueError if task_id is None or already active, or if priority
        is not an integer.
        """
        _check_task(task_id, priority)
        if task_id in self._active:
            raise ValueError("task_id is already active")
        self._push(task_id, priority)

    def delete(self, task_id: Hashable) -> bool:
        """Cancel a task. Return True if it was active and False otherwise."""
        if self._active.pop(task_id, None) is None:
            return False
        self._compact_if_needed()
        return True

    def peek(self) -> Optional[Hashable]:
        """Return the id that execute would return now, and keep the task.

        Return None if no task is active.
        """
        self._drop_stale_top()
        return self._heap[0][2] if self._heap else None

    def execute(self) -> Optional[Hashable]:
        """Remove the highest-priority active task and return its id.

        Return None if no task is active.
        """
        self._drop_stale_top()
        if not self._heap:
            return None
        _, _, task_id = heapq.heappop(self._heap)
        del self._active[task_id]
        self._compact_if_needed()
        return task_id

    def change_priority(self, task_id: Hashable, priority: int) -> bool:
        """Give an active task a new priority.

        Return True if the task is active and False otherwise. A task whose
        priority really changes goes behind the tasks that already have the new
        priority. Raise ValueError if priority is not an integer.
        """
        _check_int("priority", priority)
        current = self._active.get(task_id)
        if current is None:
            return False
        if current[0] != priority:
            self._push(task_id, priority)  # The old entry is now stale.
            self._compact_if_needed()
        return True

    def _push(self, task_id: Hashable, priority: int) -> None:
        ticket = next(self._tickets)
        self._active[task_id] = (priority, ticket)
        heapq.heappush(self._heap, (-priority, ticket, task_id))

    def _is_live(self, entry: tuple[int, int, Hashable]) -> bool:
        _, ticket, task_id = entry
        current = self._active.get(task_id)
        return current is not None and current[1] == ticket

    def _drop_stale_top(self) -> None:
        while self._heap and not self._is_live(self._heap[0]):
            heapq.heappop(self._heap)

    def _compact_if_needed(self) -> None:
        # Rebuild once more than half of the entries are stale.
        if len(self._heap) > 2 * len(self._active) + self._SLACK:
            self._heap = [entry for entry in self._heap if self._is_live(entry)]
            heapq.heapify(self._heap)


class StrictTaskScheduler:
    """Behave exactly like TaskScheduler, with a limit on each single call.

    This class answers the follow-up about stricter bounds.
    """

    def __init__(self) -> None:
        self._heap: list[tuple[int, int, Hashable]] = []
        # task_id -> index of its entry in the heap list.
        self._position: dict[Hashable, int] = {}
        self._tickets = count()

    def __len__(self) -> int:
        """Return the number of active tasks."""
        return len(self._heap)

    def insert(self, task_id: Hashable, priority: int) -> None:
        """Add an active task.

        Raise ValueError if task_id is None or already active, or if priority
        is not an integer.
        """
        _check_task(task_id, priority)
        if task_id in self._position:
            raise ValueError("task_id is already active")
        entry = (-priority, next(self._tickets), task_id)
        self._heap.append(entry)
        self._sift_up(len(self._heap) - 1, entry)

    def delete(self, task_id: Hashable) -> bool:
        """Cancel a task. Return True if it was active and False otherwise."""
        index = self._position.get(task_id)
        if index is None:
            return False
        self._remove_at(index)
        return True

    def peek(self) -> Optional[Hashable]:
        """Return the id that execute would return now, and keep the task.

        Return None if no task is active.
        """
        return self._heap[0][2] if self._heap else None

    def execute(self) -> Optional[Hashable]:
        """Remove the highest-priority active task and return its id.

        Return None if no task is active.
        """
        if not self._heap:
            return None
        task_id = self._heap[0][2]
        self._remove_at(0)
        return task_id

    def change_priority(self, task_id: Hashable, priority: int) -> bool:
        """Give an active task a new priority.

        Return True if the task is active and False otherwise. A task whose
        priority really changes goes behind the tasks that already have the new
        priority. Raise ValueError if priority is not an integer.
        """
        _check_int("priority", priority)
        index = self._position.get(task_id)
        if index is None:
            return False
        if self._heap[index][0] != -priority:
            self._settle(index, (-priority, next(self._tickets), task_id))
        return True

    def _remove_at(self, index: int) -> None:
        del self._position[self._heap[index][2]]
        last = self._heap.pop()
        if index < len(self._heap):
            self._settle(index, last)  # The last entry fills the hole.

    def _settle(self, index: int, entry: tuple[int, int, Hashable]) -> None:
        # The entry may belong above or below this index, so try both ways.
        if index > 0 and entry < self._heap[(index - 1) // 2]:
            self._sift_up(index, entry)
        else:
            self._sift_down(index, entry)

    def _place(self, index: int, entry: tuple[int, int, Hashable]) -> None:
        self._heap[index] = entry
        self._position[entry[2]] = index

    def _sift_up(self, index: int, entry: tuple[int, int, Hashable]) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if self._heap[parent] <= entry:
                break
            self._place(index, self._heap[parent])
            index = parent
        self._place(index, entry)

    def _sift_down(self, index: int, entry: tuple[int, int, Hashable]) -> None:
        size = len(self._heap)
        while True:
            child = 2 * index + 1
            if child >= size:
                break
            if child + 1 < size and self._heap[child + 1] < self._heap[child]:
                child += 1
            if entry <= self._heap[child]:
                break
            self._place(index, self._heap[child])
            index = child
        self._place(index, entry)


class CallScheduler:
    """Hold function calls with their arguments and run them one at a time.

    The policy is "priority" (largest priority first), "fifo" (oldest first)
    or "time" (earliest run_at first, and only when it is due). Ties run in the
    order they were added. Any other policy raises ValueError.
    """

    def __init__(self, policy: str = "priority") -> None:
        if policy not in ("priority", "fifo", "time"):
            raise ValueError("unknown policy")
        self._policy = policy
        self._order = TaskScheduler()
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
        """Store function(*args) and return its handle: 1, 2, 3 and so on.

        Raise ValueError if function is not callable, or if priority or run_at
        is not an integer.
        """
        if not callable(function):
            raise ValueError("function must be callable")
        _check_int("priority", priority)
        _check_int("run_at", run_at)
        # Every policy maps to one number where larger means sooner.
        rank = {"priority": priority, "fifo": 0, "time": -run_at}[self._policy]
        handle = next(self._handles)
        self._order.insert(handle, rank)
        self._calls[handle] = (function, args, run_at)
        return handle

    def cancel(self, handle: int) -> bool:
        """Cancel a call. Return True if it was waiting and False otherwise."""
        if not self._order.delete(handle):
            return False
        del self._calls[handle]
        return True

    def run_next(self, now: int = 0) -> Optional[tuple[int, Any]]:
        """Run the next call and return (handle, result of the function).

        Return None if nothing can run. Under the "time" policy a call can run
        only when its run_at is at most now. Other policies ignore now. The call
        is removed before it runs, and its exception reaches the caller. Raise
        ValueError if now is not an integer.
        """
        _check_int("now", now)
        handle = self._order.peek()
        if handle is None:
            return None
        function, args, run_at = self._calls[handle]
        if self._policy == "time" and run_at > now:
            return None
        self._order.execute()
        del self._calls[handle]
        return handle, function(*args)
