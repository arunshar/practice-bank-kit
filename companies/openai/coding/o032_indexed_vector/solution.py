"""o032: a growable sequence of strings with insert-at-index and read-at-index.

SimpleVector   first version: a plain doubly linked list, O(n) reads
Vector         main answer: the same list plus a saved pointer to every k-th node
OneWayVector   Variant 1: next pointers only, with the saved pointers rebuilt lazily
GrowingVector  Variant 2: Vector whose k follows sqrt(n) as the sequence grows
"""
from __future__ import annotations


def _check_index(index: int, limit: int) -> None:
    """Raise ValueError unless index is a real int with 0 <= index < limit."""
    # bool is a subclass of int, so True would otherwise pass as index 1.
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError(f"index must be an int, got {index!r}")
    if not 0 <= index < limit:
        raise ValueError(f"index {index} is outside 0..{limit - 1}")


def _check_value(val: str) -> None:
    if not isinstance(val, str):
        raise ValueError(f"value must be a string, got {val!r}")


def _check_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"k must be a positive int, got {k!r}")


class _Node:
    __slots__ = ("val", "prev", "next")

    def __init__(self, val: str) -> None:
        self.val = val
        self.prev: _Node | None = None
        self.next: _Node | None = None


class SimpleVector:
    """Warm-up: the plain version, with no limit on the work of a read."""

    def __init__(self) -> None:
        self._head: _Node | None = None
        self._tail: _Node | None = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def add(self, index: int, val: str) -> None:
        """Insert val so that it sits at index."""
        _check_index(index, self._size + 1)
        _check_value(val)
        # index == size has no old node there, so None means "append".
        after = None if index == self._size else self._node_at(index)
        self._link_before(after, val)

    def get(self, index: int) -> str:
        """Return the value at index."""
        _check_index(index, self._size)
        return self._node_at(index).val

    def _node_at(self, index: int) -> _Node:
        node = self._head
        for _ in range(index):
            node = node.next
        return node

    def _link_before(self, after: _Node | None, val: str) -> None:
        """Link a new node just before `after`, or at the end when it is None."""
        node = _Node(val)
        before = self._tail if after is None else after.prev
        node.prev, node.next = before, after
        if before is None:
            self._head = node
        else:
            before.next = node
        if after is None:
            self._tail = node
        else:
            after.prev = node
        self._size += 1


class Vector(SimpleVector):
    """Base problem."""

    # Invariant between calls: _marks[c] is the node at index c * k, for every
    # c with c * k < size. So len(_marks) == ceil(size / k).

    def __init__(self, k: int = 32) -> None:
        super().__init__()
        _check_k(k)
        self._k = k
        self._marks: list[_Node] = []
        self._steps = 0

    @property
    def last_read_steps(self) -> int:
        """Return how many moves between neighbours the latest get made, or 0 before any get."""
        return self._steps

    def add(self, index: int, val: str) -> None:
        """Insert val so that it sits at index."""
        super().add(index, val)
        k = self._k
        # Every marked index >= `index` now holds the node that used to be one
        # place to the left. For c * k == index, that node is the new one.
        for c in range((index + k - 1) // k, len(self._marks)):
            self._marks[c] = self._marks[c].prev
        # The largest index is size - 1. When k divides it, it needs a mark.
        if (self._size - 1) % k == 0:
            self._marks.append(self._tail)

    def get(self, index: int) -> str:
        """Return the value at index."""
        _check_index(index, self._size)
        self._steps = index % self._k
        return self._node_at(index).val

    def _node_at(self, index: int) -> _Node:
        mark, steps = divmod(index, self._k)
        node = self._marks[mark]
        for _ in range(steps):
            node = node.next
        return node


class GrowingVector(Vector):
    """Variant 2."""

    # Rule: k doubles when size passes k * k, so sqrt(n) <= k < 2 * sqrt(n) for n >= 1.

    def __init__(self) -> None:
        super().__init__(k=1)

    @property
    def k(self) -> int:
        """Return the current k."""
        return self._k

    def add(self, index: int, val: str) -> None:
        """Insert val so that it sits at index."""
        super().add(index, val)
        if self._size > self._k * self._k:
            self._k *= 2
            # Old marks sat at multiples of k, so every second one is a multiple of 2k.
            self._marks = self._marks[::2]


class _OneWayNode:
    __slots__ = ("val", "next")

    def __init__(self, val: str, next_node: _OneWayNode | None = None) -> None:
        self.val = val
        self.next = next_node


class OneWayVector:
    """Variant 1."""

    # _marks is a correct but possibly short list: _marks[c] is the node at
    # index c * k for every c < len(_marks). Walking past the end extends it.

    def __init__(self, k: int = 32) -> None:
        _check_k(k)
        self._k = k
        self._head: _OneWayNode | None = None
        self._tail: _OneWayNode | None = None
        self._size = 0
        self._marks: list[_OneWayNode] = []
        self._steps = 0

    def __len__(self) -> int:
        return self._size

    @property
    def last_read_steps(self) -> int:
        """Return how many moves between neighbours the latest get made, or 0 before any get."""
        return self._steps

    def add(self, index: int, val: str) -> None:
        """Insert val so that it sits at index."""
        _check_index(index, self._size + 1)
        _check_value(val)
        if index == 0:
            self._head = _OneWayNode(val, self._head)
            if self._tail is None:
                self._tail = self._head
        elif index == self._size:
            self._tail.next = _OneWayNode(val)
            self._tail = self._tail.next
        else:
            before, _ = self._locate(index - 1)
            before.next = _OneWayNode(val, before.next)
        self._size += 1
        # Marks at positions >= index are stale. Those with c * k < index stay.
        del self._marks[(index + self._k - 1) // self._k:]

    def get(self, index: int) -> str:
        """Return the value at index."""
        _check_index(index, self._size)
        node, self._steps = self._locate(index)
        return node.val

    def _locate(self, index: int) -> tuple[_OneWayNode, int]:
        """Return the node at index and the number of steps taken to reach it."""
        if not self._marks:
            self._marks.append(self._head)
        mark = min(index // self._k, len(self._marks) - 1)
        node = self._marks[mark]
        start = mark * self._k
        for position in range(start + 1, index + 1):
            node = node.next
            if position == len(self._marks) * self._k:
                self._marks.append(node)
        return node, index - start
