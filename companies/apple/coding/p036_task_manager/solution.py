"""Task manager: the base class and two extended versions."""
from __future__ import annotations

import heapq
from collections.abc import Iterable, Sequence

# A record sorts by highest priority first and then by largest task id.
_Record = tuple[int, int]  # (-priority, -taskId)


def _check_int(label: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer, got {value!r}")


def _check_not_negative(label: str, value: object) -> None:
    _check_int(label, value)
    if value < 0:
        raise ValueError(f"{label} must be at least 0, got {value}")


def _check_task(user_id: object, task_id: object, priority: object) -> None:
    _check_not_negative("userId", user_id)
    _check_not_negative("taskId", task_id)
    _check_int("priority", priority)


def _checked_rows(tasks: Iterable[Sequence[int]]) -> list[tuple[int, int, int]]:
    """Return the starting rows as tuples after checking each one."""
    rows: list[tuple[int, int, int]] = []
    seen: set[int] = set()
    for row in tasks:
        if not isinstance(row, Sequence) or len(row) != 3:
            raise ValueError(f"a task needs [userId, taskId, priority], got {row!r}")
        user_id, task_id, priority = row
        _check_task(user_id, task_id, priority)
        if task_id in seen:
            raise ValueError(f"task {task_id} appears twice")
        seen.add(task_id)
        rows.append((user_id, task_id, priority))
    return rows


class TaskManager:
    """Existing tasks, each with a user, a unique task id and a priority."""

    def __init__(self, tasks: Iterable[Sequence[int]] = ()) -> None:
        """Store the starting tasks, each given as [userId, taskId, priority].

        Raise ValueError for a malformed row or a repeated taskId.
        """
        # The map is the truth. A heap record is only a claim to check against it.
        self._tasks: dict[int, tuple[int, int]] = {}  # taskId -> (userId, priority)
        self._heap: list[_Record] = []
        for user_id, task_id, priority in _checked_rows(tasks):
            self._tasks[task_id] = (user_id, priority)
            self._heap.append((-priority, -task_id))
        heapq.heapify(self._heap)  # linear, cheaper than n pushes

    def add(self, userId: int, taskId: int, priority: int) -> None:
        """Add a new task. Raise ValueError if taskId exists or an argument is bad."""
        _check_task(userId, taskId, priority)
        if taskId in self._tasks:
            raise ValueError(f"task {taskId} already exists")
        self._store(userId, taskId, priority)

    def edit(self, taskId: int, newPriority: int) -> None:
        """Set the priority of a task. Raise ValueError if it is missing or an argument is bad."""
        _check_int("priority", newPriority)
        user_id, priority = self._require(taskId)
        if newPriority != priority:  # an unchanged task already has a true record
            self._store(user_id, taskId, newPriority)

    def rmv(self, taskId: int) -> None:
        """Delete a task without running it. Raise ValueError if it is missing."""
        self._require(taskId)
        del self._tasks[taskId]  # its heap records are discarded later

    def execTop(self) -> int:
        """Delete the highest-priority task and return its userId, or -1 if there is no task.

        The larger taskId wins a tie.
        """
        while self._heap:
            negative_priority, negative_id = heapq.heappop(self._heap)
            task = self._tasks.get(-negative_id)
            if task is not None and task[1] == -negative_priority:
                del self._tasks[-negative_id]
                # The user comes from the map, because the id may have been reused.
                return task[0]
        return -1

    def _require(self, task_id: int) -> tuple[int, int]:
        _check_not_negative("taskId", task_id)
        if task_id not in self._tasks:
            raise ValueError(f"task {task_id} does not exist")
        return self._tasks[task_id]

    def _store(self, user_id: int, task_id: int, priority: int) -> None:
        """Write the true state and push a record for it."""
        self._tasks[task_id] = (user_id, priority)
        heapq.heappush(self._heap, (-priority, -task_id))


class CompactTaskManager:
    """The same operations as TaskManager, with exactly one stored record per existing task."""

    def __init__(self, tasks: Iterable[Sequence[int]] = ()) -> None:
        """Store the starting tasks, under the same rules as TaskManager."""
        self._user: dict[int, int] = {}  # taskId -> userId
        self._heap: list[_Record] = []
        self._slot: dict[int, int] = {}  # taskId -> index of its record in _heap
        for user_id, task_id, priority in _checked_rows(tasks):
            self._user[task_id] = user_id
            self._heap.append((-priority, -task_id))
        self._heap.sort()  # a sorted list is already a valid heap
        for index, (_, negative_id) in enumerate(self._heap):
            self._slot[-negative_id] = index

    def add(self, userId: int, taskId: int, priority: int) -> None:
        """Add a new task. Raise ValueError if taskId exists or an argument is bad."""
        _check_task(userId, taskId, priority)
        if taskId in self._user:
            raise ValueError(f"task {taskId} already exists")
        self._user[taskId] = userId
        self._heap.append((-priority, -taskId))
        self._place(len(self._heap) - 1, (-priority, -taskId))

    def edit(self, taskId: int, newPriority: int) -> None:
        """Set the priority of a task. Raise ValueError if it is missing or an argument is bad."""
        _check_int("priority", newPriority)
        self._require(taskId)
        self._place(self._slot[taskId], (-newPriority, -taskId))

    def rmv(self, taskId: int) -> None:
        """Delete a task without running it. Raise ValueError if it is missing."""
        self._require(taskId)
        self._delete(taskId)

    def execTop(self) -> int:
        """Delete the highest-priority task and return its userId, or -1 if there is no task.

        The larger taskId wins a tie.
        """
        if not self._heap:
            return -1
        return self._delete(-self._heap[0][1])

    def recordCount(self) -> int:
        """Return the number of task records that are stored now."""
        return len(self._heap)

    def _require(self, task_id: int) -> None:
        _check_not_negative("taskId", task_id)
        if task_id not in self._user:
            raise ValueError(f"task {task_id} does not exist")

    def _delete(self, task_id: int) -> int:
        """Remove the task from every structure and return its user."""
        index = self._slot.pop(task_id)
        last = self._heap.pop()
        if index < len(self._heap):  # the deleted record was not the last one
            self._place(index, last)
        return self._user.pop(task_id)

    def _place(self, index: int, record: _Record) -> None:
        """Put record at index, then move it up or down until the heap order holds."""
        heap, slot = self._heap, self._slot
        while index > 0:
            parent = (index - 1) // 2
            if heap[parent] <= record:
                break
            heap[index] = heap[parent]
            slot[-heap[index][1]] = index
            index = parent
        # After a move up, both children are larger, so this loop stops at once.
        while True:
            child = 2 * index + 1
            if child >= len(heap):
                break
            if child + 1 < len(heap) and heap[child + 1] < heap[child]:
                child += 1
            if record <= heap[child]:
                break
            heap[index] = heap[child]
            slot[-heap[index][1]] = index
            index = child
        heap[index] = record
        slot[-record[1]] = index


class TaskBoard(TaskManager):
    """A TaskManager that can also look ahead and run the best task of one user."""

    def __init__(self, tasks: Iterable[Sequence[int]] = ()) -> None:
        """Store the starting tasks, under the same rules as TaskManager."""
        super().__init__(tasks)
        self._user_heaps: dict[int, list[_Record]] = {}
        for task_id, (user_id, priority) in self._tasks.items():
            self._user_heaps.setdefault(user_id, []).append((-priority, -task_id))
        for heap in self._user_heaps.values():
            heapq.heapify(heap)

    def peekTop(self, k: int) -> list[tuple[int, int, int]]:
        """Return the next k tasks as (userId, taskId, priority) in running order.

        No task is run or deleted. Return every task if fewer than k exist.
        Raise ValueError if k is not an integer of at least 0.
        """
        _check_not_negative("k", k)
        picked: list[_Record] = []
        while self._heap and len(picked) < k:
            record = heapq.heappop(self._heap)
            task = self._tasks.get(-record[1])
            is_true = task is not None and task[1] == -record[0]
            # Equal records leave the heap one after the other, so one look back is enough.
            if is_true and (not picked or picked[-1] != record):
                picked.append(record)
        for record in picked:
            heapq.heappush(self._heap, record)
        return [(self._tasks[-nid][0], -nid, -npr) for npr, nid in picked]

    def execTopForUser(self, userId: int) -> int:
        """Delete this user's highest-priority task and return its taskId.

        The larger taskId wins a tie. Return -1 if the user has no task.
        Raise ValueError if userId is not an integer of at least 0.
        """
        _check_not_negative("userId", userId)
        heap = self._user_heaps.get(userId, [])
        while heap:
            negative_priority, negative_id = heapq.heappop(heap)
            # The user must match too, because the id may now belong to someone else.
            if self._tasks.get(-negative_id) == (userId, -negative_priority):
                del self._tasks[-negative_id]
                return -negative_id
        self._user_heaps.pop(userId, None)  # do not keep an empty heap
        return -1

    def _store(self, user_id: int, task_id: int, priority: int) -> None:
        super()._store(user_id, task_id, priority)
        heapq.heappush(self._user_heaps.setdefault(user_id, []), (-priority, -task_id))
