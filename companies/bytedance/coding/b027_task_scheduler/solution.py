"""b027: task scheduler ordered by start time. Python 3 standard library only.

TaskScheduler            heap with lazy deletion (the base answer)
CompactingTaskScheduler  the same heap, rebuilt when old records are the majority
IndexedTaskScheduler     heap plus a position map, so it never holds an old record

All three follow the same rules:
  * Equal timestamps leave in the order in which they were added.
  * Adding a stored ID replaces its timestamp and counts as a new addition.
  * Removing a missing ID returns False and changes nothing.
  * popTask returns fewer IDs when fewer tasks are stored.
"""
from __future__ import annotations

import heapq
import math
from collections.abc import Hashable

Timestamp = int | float
# (timestamp, sequence, task ID). The sequence number is unique, so comparing two
# records never reaches the task ID, and IDs of different types can be mixed.
Record = tuple[Timestamp, int, Hashable]


def _check_timestamp(timestamp: Timestamp) -> None:
    """Refuse values that have no place in the order, such as NaN."""
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
        raise ValueError("timestamp must be an integer or a float")
    # Only floats need this check. math.isfinite overflows on a huge integer.
    if isinstance(timestamp, float) and not math.isfinite(timestamp):
        raise ValueError("timestamp must be finite")


def _check_count(num: int) -> None:
    if isinstance(num, bool) or not isinstance(num, int):
        raise ValueError("num must be an integer")
    if num < 0:
        raise ValueError("num must not be negative")


class TaskScheduler:
    """Min-heap of records plus a map from each stored ID to its current record.

    Invariant: every stored task has exactly one live record in the heap. A record is
    live when its sequence number equals the number in the map. Any other record is
    stale, and popTask throws it away when it reaches the top.
    """

    def __init__(self) -> None:
        self._heap: list[Record] = []
        self._live: dict[Hashable, int] = {}  # task ID -> sequence number
        self._next_sequence = 0

    def __len__(self) -> int:
        """Number of stored tasks. Stale records do not count."""
        return len(self._live)

    def stored_entries(self) -> int:
        """Number of heap records, stale ones included."""
        return len(self._heap)

    def addTask(self, taskID: Hashable, timestamp: Timestamp) -> None:
        """Store a task, or give a stored task a new timestamp."""
        _check_timestamp(timestamp)
        sequence = self._next_sequence
        # Overwriting the number makes an older record of this ID stale.
        self._live[taskID] = sequence
        self._next_sequence += 1
        heapq.heappush(self._heap, (timestamp, sequence, taskID))

    def removeTask(self, taskID: Hashable) -> bool:
        """Delete a task. Return True when it was stored and False otherwise."""
        hash(taskID)  # dict.pop on an empty dict would accept an unhashable ID
        # Compare with None, because the first sequence number is 0.
        return self._live.pop(taskID, None) is not None

    def popTask(self, num: int) -> list[Hashable]:
        """Remove up to num tasks with the earliest timestamps and return their IDs."""
        _check_count(num)
        result: list[Hashable] = []
        # While the map is not empty, the heap holds a live record, so heappop is safe.
        while self._live and len(result) < num:
            _, sequence, task_id = heapq.heappop(self._heap)
            if self._live.get(task_id) == sequence:
                del self._live[task_id]
                result.append(task_id)
        return result


class CompactingTaskScheduler(TaskScheduler):
    """TaskScheduler whose heap never keeps more stale records than live ones.

    After every call, stored_entries() is at most 2 * len(self).
    """

    def addTask(self, taskID: Hashable, timestamp: Timestamp) -> None:
        super().addTask(taskID, timestamp)
        self._compact()

    def removeTask(self, taskID: Hashable) -> bool:
        removed = super().removeTask(taskID)
        self._compact()
        return removed

    def popTask(self, num: int) -> list[Hashable]:
        result = super().popTask(num)
        self._compact()  # a pop lowers the live count, so it can also break the bound
        return result

    def _compact(self) -> None:
        """Rebuild the heap from its live records when stale records are the majority."""
        if len(self._heap) <= 2 * len(self._live):
            return
        self._heap = [r for r in self._heap if self._live.get(r[2]) == r[1]]
        heapq.heapify(self._heap)


class IndexedTaskScheduler:
    """Binary min-heap that knows the slot of each task, so deletion is direct.

    Invariant: self._slot[task_id] == i exactly when self._heap[i] belongs to task_id.
    """

    def __init__(self) -> None:
        self._heap: list[Record] = []
        self._slot: dict[Hashable, int] = {}
        self._next_sequence = 0

    def __len__(self) -> int:
        return len(self._heap)

    def stored_entries(self) -> int:
        """Number of heap records, which equals the number of stored tasks."""
        return len(self._heap)

    def addTask(self, taskID: Hashable, timestamp: Timestamp) -> None:
        _check_timestamp(timestamp)
        record = (timestamp, self._next_sequence, taskID)
        slot = self._slot.get(taskID)
        if slot is None:
            slot = len(self._heap)
            self._slot[taskID] = slot
            self._heap.append(record)
        else:
            self._heap[slot] = record
        self._next_sequence += 1
        self._restore(slot)

    def removeTask(self, taskID: Hashable) -> bool:
        slot = self._slot.get(taskID)
        if slot is None:
            return False
        self._delete_slot(slot)
        return True

    def popTask(self, num: int) -> list[Hashable]:
        _check_count(num)
        result: list[Hashable] = []
        while self._heap and len(result) < num:
            result.append(self._heap[0][2])
            self._delete_slot(0)
        return result

    def _delete_slot(self, slot: int) -> None:
        """Fill the slot with the last record, then repair the heap around it."""
        del self._slot[self._heap[slot][2]]
        last = self._heap.pop()
        if slot < len(self._heap):  # false when the deleted record was the last one
            self._heap[slot] = last
            self._slot[last[2]] = slot
            self._restore(slot)

    def _restore(self, slot: int) -> None:
        """Move one changed record up or down. At most one of the two loops moves it."""
        heap, record = self._heap, self._heap[slot]
        while slot > 0:
            parent = (slot - 1) // 2
            if heap[parent] < record:
                break
            self._place(heap[parent], slot)
            slot = parent
        size = len(heap)
        while 2 * slot + 1 < size:
            child = 2 * slot + 1
            if child + 1 < size and heap[child + 1] < heap[child]:
                child += 1
            if record < heap[child]:
                break
            self._place(heap[child], slot)
            slot = child
        self._place(record, slot)

    def _place(self, record: Record, slot: int) -> None:
        self._heap[slot] = record
        self._slot[record[2]] = slot
