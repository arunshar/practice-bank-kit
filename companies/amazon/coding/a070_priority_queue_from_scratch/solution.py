"""Min priority queue for integers, written without a library priority queue."""

from __future__ import annotations

from typing import Hashable, Iterable, Optional

EMPTY = "EMPTY"
INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1
MAX_OPERATIONS = 200_000


def _check_int32(value: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"expected an integer, got {value!r}")
    if not INT32_MIN <= value <= INT32_MAX:
        raise ValueError("the integer does not fit in signed 32 bits")


class MinPriorityQueue:
    """A collection of signed 32-bit integers that gives back the smallest first."""

    def __init__(self) -> None:
        # Invariant: _heap[(i - 1) // 2] <= _heap[i] for every i >= 1.
        self._heap: list[int] = []

    @classmethod
    def from_values(cls, values: Iterable[int]) -> MinPriorityQueue:
        """Return a new queue that holds every value in values.

        Raise ValueError if any value is not a signed 32-bit integer.
        """
        queue = cls()
        items = list(values)
        for value in items:
            _check_int32(value)
        queue._heap = items
        # Leaves are already valid heaps. Fix the parents from last to first.
        for i in range(len(items) // 2 - 1, -1, -1):
            queue._sift_down(i)
        return queue

    def push(self, value: int) -> None:
        """Add value. Raise ValueError if it is not a signed 32-bit integer."""
        _check_int32(value)
        self._heap.append(value)
        self._sift_up(len(self._heap) - 1)

    def peek(self) -> Optional[int]:
        """Return the smallest value without removing it, or None if empty."""
        return self._heap[0] if self._heap else None

    def pop(self) -> Optional[int]:
        """Remove one copy of the smallest value and return it, or None if empty."""
        if not self._heap:
            return None
        smallest = self._heap[0]
        last = self._heap.pop()
        if self._heap:  # When one item was stored, last was the root itself.
            self._heap[0] = last
            self._sift_down(0)
        return smallest

    def size(self) -> int:
        """Return how many values are stored, counting repeats."""
        return len(self._heap)

    def _sift_up(self, i: int) -> None:
        heap = self._heap
        while i > 0:
            parent = (i - 1) // 2
            if heap[parent] <= heap[i]:
                break
            heap[parent], heap[i] = heap[i], heap[parent]
            i = parent

    def _sift_down(self, i: int) -> None:
        heap = self._heap
        n = len(heap)
        while True:
            child = 2 * i + 1
            if child >= n:
                break
            # Use the smaller child, so that it can be the parent of the other.
            if child + 1 < n and heap[child + 1] < heap[child]:
                child += 1
            if heap[i] <= heap[child]:
                break
            heap[i], heap[child] = heap[child], heap[i]
            i = child


def _parse_int(text: str) -> int:
    # int() alone would also accept "+5", "1_000" and non-ASCII digits.
    digits = text[1:] if text.startswith("-") else text
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not an integer: {text!r}")
    return int(text)


def run_operations(lines: Iterable[str]) -> list[str]:
    """Run a text script of queue operations and return its output lines.

    The first line holds the number of operations, and each later line holds
    one of "push x", "peek", "pop" or "size". Every operation except push adds
    one output line. Raise ValueError if the script is malformed.
    """
    rows = [line.split() for line in lines]
    while rows and not rows[-1]:
        rows.pop()
    if not rows or len(rows[0]) != 1:
        raise ValueError("the first line must hold the number of operations")
    count = _parse_int(rows[0][0])
    if not 1 <= count <= MAX_OPERATIONS:
        raise ValueError("the number of operations is out of range")
    if len(rows) - 1 != count:
        raise ValueError("the number of operations does not match the input")

    queue = MinPriorityQueue()
    output: list[str] = []
    for row in rows[1:]:
        if len(row) == 2 and row[0] == "push":
            queue.push(_parse_int(row[1]))
        elif row == ["peek"] or row == ["pop"]:
            value = queue.peek() if row[0] == "peek" else queue.pop()
            # Compare with None, because the stored value 0 is also falsy.
            output.append(EMPTY if value is None else str(value))
        elif row == ["size"]:
            output.append(str(queue.size()))
        else:
            raise ValueError(f"bad operation: {' '.join(row)!r}")
    return output


def k_largest(values: Iterable[int], k: int) -> list[int]:
    """Return the k largest values, largest first, counting repeats.

    Raise ValueError if k is not an integer from 0 to the number of values,
    or if a value is not a signed 32-bit integer.
    """
    items = list(values)
    if isinstance(k, bool) or not isinstance(k, int) or not 0 <= k <= len(items):
        raise ValueError("k must be an integer from 0 to the number of values")
    # The queue holds the best k values so far, and its minimum is the weakest.
    best = MinPriorityQueue()
    for value in items:
        best.push(value)
        if best.size() > k:
            best.pop()
    ascending = [best.pop() for _ in range(best.size())]
    return ascending[::-1]


class TaskPriorityQueue:
    """Named tasks with integer priorities. The smallest priority leaves first.

    Among equal priorities, the task that was added first leaves first.
    """

    def __init__(self) -> None:
        # Each entry is (priority, arrival, name). Arrival numbers are unique,
        # so a comparison never reaches the name.
        self._heap: list[tuple[int, int, Hashable]] = []
        self._index: dict[Hashable, int] = {}
        self._next_arrival = 0

    def set_priority(self, name: Hashable, priority: int) -> None:
        """Add a task, or change the priority of a task that is waiting.

        A changed task keeps its original arrival place. Raise ValueError if
        priority is not a signed 32-bit integer.
        """
        _check_int32(priority)
        i = self._index.get(name)
        if i is None:
            i = len(self._heap)
            self._index[name] = i
            self._heap.append((priority, self._next_arrival, name))
            self._next_arrival += 1
        else:
            _, arrival, old_name = self._heap[i]
            self._heap[i] = (priority, arrival, old_name)
        self._repair(i)

    def cancel(self, name: Hashable) -> bool:
        """Remove a waiting task. Return True if it was there, else False."""
        i = self._index.get(name)
        if i is None:
            return False
        self._remove_at(i)
        return True

    def peek(self) -> Optional[tuple[Hashable, int]]:
        """Return (name, priority) of the next task, or None if empty."""
        if not self._heap:
            return None
        priority, _, name = self._heap[0]
        return name, priority

    def pop(self) -> Optional[tuple[Hashable, int]]:
        """Remove the next task and return (name, priority), or None if empty."""
        result = self.peek()
        if result is not None:
            self._remove_at(0)
        return result

    def size(self) -> int:
        """Return how many tasks are waiting."""
        return len(self._heap)

    def _remove_at(self, i: int) -> None:
        self._swap(i, len(self._heap) - 1)
        _, _, name = self._heap.pop()
        del self._index[name]
        if i < len(self._heap):
            self._repair(i)

    def _repair(self, i: int) -> None:
        # The entry at i may be too small or too large for its place. At most
        # one of the two loops moves it.
        heap = self._heap
        while i > 0 and heap[i][:2] < heap[(i - 1) // 2][:2]:
            self._swap(i, (i - 1) // 2)
            i = (i - 1) // 2
        n = len(heap)
        while 2 * i + 1 < n:
            child = 2 * i + 1
            if child + 1 < n and heap[child + 1][:2] < heap[child][:2]:
                child += 1
            if heap[i][:2] < heap[child][:2]:
                break
            self._swap(i, child)
            i = child

    def _swap(self, i: int, j: int) -> None:
        heap = self._heap
        heap[i], heap[j] = heap[j], heap[i]
        self._index[heap[i][2]] = i
        self._index[heap[j][2]] = j


if __name__ == "__main__":
    import sys

    print("\n".join(run_operations(sys.stdin)))
