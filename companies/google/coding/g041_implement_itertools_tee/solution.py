"""g041: three implementations of itertools.tee.

tee_queues     : simple design, one deque per returned iterator.
tee            : optimal design, one shared singly linked list (CPython style).
SharedBufferTee: optimal design, one shared indexed deque with explicit cursors,
                 which exposes buffered_count() so the memory bound is testable.
"""

from __future__ import annotations

import threading
from collections import deque
from typing import Any, Deque, Dict, Generic, Iterable, Iterator, List, Optional, Tuple, TypeVar

T = TypeVar("T")


def _check_n(n: int) -> None:
    """Validate the number of requested iterators."""
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("n must be an int")
    if n < 0:
        raise ValueError("n must be >= 0")


# ---------------------------------------------------------------------------
# Variant 1: one queue per iterator. Space O(n * g).
# ---------------------------------------------------------------------------
def tee_queues(iterable: Iterable[T], n: int = 2) -> Tuple[Iterator[T], ...]:
    """Return n independent iterators, each backed by its own deque."""
    _check_n(n)
    source = iter(iterable)
    queues: List[Deque[T]] = [deque() for _ in range(n)]
    state = {"done": False}

    def gen(my_queue: Deque[T]) -> Iterator[T]:
        while True:
            if not my_queue:
                if state["done"]:
                    return
                try:
                    value = next(source)
                except StopIteration:
                    state["done"] = True
                    return
                # Every iterator must see this value, so copy it to all queues.
                for q in queues:
                    q.append(value)
            yield my_queue.popleft()

    return tuple(gen(q) for q in queues)


# ---------------------------------------------------------------------------
# Optimal: shared singly linked list. Space O(g + n).
# ---------------------------------------------------------------------------
class _Node:
    """One buffered source value. `next` is None until someone pulls further."""

    __slots__ = ("value", "next", "__weakref__")

    def __init__(self, value: Any = None) -> None:
        self.value = value
        self.next: Optional[_Node] = None


class _Shared:
    """State that all iterators from one tee call share."""

    __slots__ = ("source", "done", "lock")

    def __init__(self, source: Iterator[Any], lock: Optional[threading.Lock]) -> None:
        self.source = source
        self.done = False
        self.lock = lock


class TeeIterator(Generic[T]):
    """An iterator that walks the shared linked list.

    `_node` is the last node this iterator consumed (a sentinel at first).
    Nodes behind every cursor have no references left, so Python frees them.
    """

    __slots__ = ("_shared", "_node")

    def __init__(self, shared: _Shared, node: _Node) -> None:
        self._shared = shared
        self._node = node

    def __iter__(self) -> "TeeIterator[T]":
        return self

    def __next__(self) -> T:
        lock = self._shared.lock
        if lock is None:
            return self._advance()
        with lock:
            return self._advance()

    def _advance(self) -> T:
        node = self._node
        if node.next is None:
            shared = self._shared
            if shared.done:
                raise StopIteration
            try:
                value = next(shared.source)
            except StopIteration:
                shared.done = True
                raise
            # Link the new value so slower iterators can find it later.
            node.next = _Node(value)
        self._node = node.next
        return self._node.value  # type: ignore[no-any-return]

    def __copy__(self) -> "TeeIterator[T]":
        """A copy starts at this iterator's current position (like CPython)."""
        return TeeIterator(self._shared, self._node)


def tee(iterable: Iterable[T], n: int = 2, *, thread_safe: bool = False) -> Tuple[TeeIterator[T], ...]:
    """Return n independent iterators over one shared linked buffer."""
    _check_n(n)
    shared = _Shared(iter(iterable), threading.Lock() if thread_safe else None)
    sentinel = _Node()
    return tuple(TeeIterator(shared, sentinel) for _ in range(n))


# ---------------------------------------------------------------------------
# Optimal, explicit version: indexed deque plus cursors. Space O(g + n).
# ---------------------------------------------------------------------------
class SharedBufferTee(Generic[T]):
    """Shared buffer with explicit cursors and amortized O(1) trimming.

    The buffer holds source positions base .. base + len(buffer) - 1.
    cursor[i] is the next position iterator i will read.
    waiting[p] counts the cursors whose next position is p.
    When no cursor waits at `base`, the head value is dropped.
    """

    def __init__(self, iterable: Iterable[T], n: int = 2) -> None:
        _check_n(n)
        self._source = iter(iterable)
        self._done = False
        self._buffer: Deque[T] = deque()
        self._base = 0
        self._cursor: List[int] = [0] * n
        self._waiting: Dict[int, int] = {0: n} if n else {}

    def iterators(self) -> Tuple[Iterator[T], ...]:
        return tuple(self._gen(i) for i in range(len(self._cursor)))

    def buffered_count(self) -> int:
        """Number of source values currently held in memory."""
        return len(self._buffer)

    def _gen(self, i: int) -> Iterator[T]:
        while True:
            try:
                yield self._next_for(i)
            except StopIteration:
                return

    def _next_for(self, i: int) -> T:
        pos = self._cursor[i]
        offset = pos - self._base
        if offset == len(self._buffer):
            if self._done:
                raise StopIteration
            try:
                value = next(self._source)
            except StopIteration:
                self._done = True
                raise
            self._buffer.append(value)
        value = self._buffer[pos - self._base]
        # Move cursor i from pos to pos + 1.
        self._waiting[pos] -= 1
        if self._waiting[pos] == 0:
            del self._waiting[pos]
        self._waiting[pos + 1] = self._waiting.get(pos + 1, 0) + 1
        self._cursor[i] = pos + 1
        # Drop head values that no cursor still needs.
        while self._buffer and self._base not in self._waiting:
            self._buffer.popleft()
            self._base += 1
        return value


def tee_indexed(iterable: Iterable[T], n: int = 2) -> Tuple[Iterator[T], ...]:
    """Convenience wrapper around SharedBufferTee."""
    return SharedBufferTee(iterable, n).iterators()
