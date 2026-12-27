"""t009: a set whose iterators keep showing the contents from when they were created.

SnapshotSet                 the base problem
SingleIteratorSnapshotSet   variant 1, at most one unfinished iterator
SnapshotMap                 variant 2, keys with values and numbered snapshots
OriginalPlaceSnapshotSet    variant 3, a returning element gets its first place back
SparseSnapshotSet           variant 4, few elements left after many removals
ReclaimingSnapshotSet       follow-up 1, removed elements are freed
"""

from __future__ import annotations

import weakref
from bisect import bisect_right
from collections import OrderedDict, deque
from collections.abc import Hashable, Iterable, Iterator
from typing import Any, Generic, TypeVar

T = TypeVar("T", bound=Hashable)

_ABSENT: Any = object()  # marks "no value", so that None stays a legal element and value


class SnapshotIterator(Generic[T]):
    """A read-only iterator with hasNext() and next(). It also works in a for loop."""

    def __init__(self, source: Iterable[T]) -> None:
        self._source: Iterator[T] | None = iter(source)
        self._ahead: Any = _ABSENT  # one item that was read early by hasNext()

    def hasNext(self) -> bool:
        """Return whether another item is left. Calling it again changes nothing."""
        if self._ahead is _ABSENT and self._source is not None:
            try:
                self._ahead = next(self._source)
            except StopIteration:
                self._source = None
        return self._ahead is not _ABSENT

    def next(self) -> T:
        """Return the next item, or raise StopIteration when none is left."""
        if not self.hasNext():
            raise StopIteration("no more elements")
        item, self._ahead = self._ahead, _ABSENT
        return item

    def close(self) -> None:
        """End the iteration now. hasNext() is False afterward. A second call is harmless."""
        self._source = None
        self._ahead = _ABSENT

    def __iter__(self) -> SnapshotIterator[T]:
        return self

    def __next__(self) -> T:
        return self.next()

    def _finished(self) -> bool:
        return self._source is None and self._ahead is _ABSENT


# ---------- base problem ----------

class _Record:
    """One stay of one element in the set, from an add to the matching remove."""

    __slots__ = ("value", "removed")

    def __init__(self, value: Any) -> None:
        self.value = value
        self.removed: int | None = None  # number of iterators that existed at the removal


class SnapshotSet(Generic[T]):
    """A set whose iterators show the elements as they were when each iterator was created."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._log: list[_Record] = []         # every stay, in order of its add, never shortened
        self._live: dict[T, _Record] = {}     # element -> its open record
        self._created = 0                     # iterators created so far, also the next version
        for x in items:
            self.add(x)

    def add(self, x: T) -> None:
        """Insert x as the newest element. Do nothing when x is present."""
        if x not in self._live:
            record = _Record(x)
            self._live[x] = record
            self._log.append(record)

    def remove(self, x: T) -> None:
        """Delete x. Do nothing when x is absent."""
        if x in self._live:  # this test also rejects an unhashable x, even in an empty set
            self._live.pop(x).removed = self._created

    def contains(self, x: T) -> bool:
        """Return whether x is in the set right now."""
        return x in self._live

    def iterator(self) -> SnapshotIterator[T]:
        """Return an iterator over the current elements, in the order they were added."""
        version = self._created
        self._created += 1
        return SnapshotIterator(self._walk(version, len(self._log)))

    def _walk(self, version: int, end: int) -> Iterator[T]:
        # Records before `end` were added before this iterator existed, so only the
        # removal needs a check. The log only grows, so index i never changes meaning.
        for i in range(end):
            record = self._log[i]
            if record.removed is None or record.removed > version:
                yield record.value


# ---------- variant 1: one unfinished iterator at a time ----------

class SingleIteratorSnapshotSet(Generic[T]):
    """The same set, but only one iterator may be unfinished at any moment."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        # OrderedDict keeps a linked list, so finding its first key stays cheap after
        # many deletions. A plain dict would scan over the deleted slots.
        self._main: OrderedDict[T, None] = OrderedDict()
        self._added: OrderedDict[T, None] = OrderedDict()  # waiting to join the main part
        self._removed: set[T] = set()                      # main elements waiting to leave
        self._active: weakref.ref[SnapshotIterator[T]] | None = None
        for x in items:
            self.add(x)

    def _busy(self) -> bool:
        """Return whether an iterator is unfinished. Apply the waiting changes if none is."""
        if self._active is None:
            return False
        iterator = self._active()  # None when the caller dropped the iterator
        if iterator is not None and iterator.hasNext():
            return True
        self._active = None
        for x in self._removed:
            del self._main[x]
        self._main.update(self._added)  # after the removals, so a returning element goes last
        self._removed.clear()
        self._added.clear()
        return False

    def add(self, x: T) -> None:
        """Insert x as the newest element. Do nothing when x is present."""
        busy = self._busy()
        if not self.contains(x):
            (self._added if busy else self._main)[x] = None

    def remove(self, x: T) -> None:
        """Delete x. Do nothing when x is absent."""
        busy = self._busy()
        if not self.contains(x):
            return
        if not busy:
            del self._main[x]
        elif x in self._added:
            del self._added[x]
        else:
            self._removed.add(x)

    def contains(self, x: T) -> bool:
        """Return whether x is in the set right now."""
        return x in self._added or (x in self._main and x not in self._removed)

    def iterator(self) -> SnapshotIterator[T]:
        """Return an iterator over the current elements, in the order they were added.

        Raise RuntimeError while an earlier iterator still has items to give. An iterator
        that was closed or dropped by the caller does not count.
        """
        if self._busy():
            raise RuntimeError("the previous iterator is not finished")
        result = SnapshotIterator(self._main)  # no copy: the main part is frozen while busy
        self._active = weakref.ref(result)
        return result


# ---------- variant 2: key-value form ----------

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


class SnapshotMap(Generic[K, V]):
    """A key-value store whose numbered snapshots stay readable."""

    def __init__(self) -> None:
        # key -> (versions, values). A change made after s snapshots has version s, because
        # snapshot s is the first one that sees it. A deletion stores _ABSENT.
        self._history: dict[K, tuple[list[int], list[Any]]] = {}
        self._log: list[_Record] = []      # one record per stay of a key, for the order
        self._live: dict[K, _Record] = {}
        self._ends: list[int] = []         # per snapshot: length of the log at that moment

    def _write(self, key: K, value: Any) -> None:
        versions, values = self._history.setdefault(key, ([], []))
        version = len(self._ends)
        if versions and versions[-1] == version:
            values[-1] = value  # no snapshot saw the previous value
        else:
            versions.append(version)
            values.append(value)

    def put(self, key: K, value: V) -> None:
        """Store value under key. A present key keeps its place, and an absent key goes last."""
        self._write(key, value)
        if key not in self._live:
            self._live[key] = record = _Record(key)
            self._log.append(record)

    def delete(self, key: K) -> None:
        """Delete key. Do nothing when key is absent."""
        if key in self._live:
            self._live.pop(key).removed = len(self._ends)
            self._write(key, _ABSENT)

    def snapshot(self) -> int:
        """Freeze the current contents and return the snapshot id. Ids are 0, 1, 2, ..."""
        self._ends.append(len(self._log))
        return len(self._ends) - 1

    def get(self, key: K, default: Any = None) -> Any:
        """Return the current value of key, or default when key is absent."""
        return self._history[key][1][-1] if key in self._live else default

    def get_at(self, sid: int, key: K, default: Any = None) -> Any:
        """Return the value of key in snapshot sid, or default when key was absent.

        Raise ValueError when snapshot sid does not exist.
        """
        self._check(sid)
        value = self._read(sid, key)
        return default if value is _ABSENT else value

    def iterator(self, sid: int) -> SnapshotIterator[tuple[K, V]]:
        """Return an iterator over the (key, value) pairs of snapshot sid, in key order of adding.

        Raise ValueError when snapshot sid does not exist.
        """
        self._check(sid)  # here and not in _walk, so that a bad id fails at the call
        return SnapshotIterator(self._walk(sid))

    def _check(self, sid: int) -> None:
        # A negative id would silently read from the end of the list.
        if not isinstance(sid, int) or isinstance(sid, bool) or not 0 <= sid < len(self._ends):
            raise ValueError(f"no such snapshot: {sid!r}")

    def _read(self, sid: int, key: K) -> Any:
        versions, values = self._history.get(key, ((), ()))
        i = bisect_right(versions, sid)
        return values[i - 1] if i else _ABSENT

    def _walk(self, sid: int) -> Iterator[tuple[K, V]]:
        for i in range(self._ends[sid]):
            record = self._log[i]
            if record.removed is None or record.removed > sid:
                yield record.value, self._read(sid, record.value)


# ---------- variant 3: a returning element gets its first place back ----------

class OriginalPlaceSnapshotSet(Generic[T]):
    """A SnapshotSet in which an element that comes back returns to its first place."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        # element -> increasing versions at which it enters or leaves. It starts absent,
        # so it is present at version v exactly when an odd number of entries are <= v.
        self._flips: dict[T, list[int]] = {}
        self._order: list[T] = []  # every element ever added, by first add
        self._created = 0
        for x in items:
            self.add(x)

    def _flip(self, flips: list[int]) -> None:
        if flips and flips[-1] == self._created:
            flips.pop()  # two changes with no iterator between them cancel
        else:
            flips.append(self._created)

    def add(self, x: T) -> None:
        """Insert x at the place of its first add ever. Do nothing when x is present."""
        if x not in self._flips:
            self._flips[x] = []
            self._order.append(x)
        if not self.contains(x):
            self._flip(self._flips[x])

    def remove(self, x: T) -> None:
        """Delete x. Do nothing when x is absent."""
        if self.contains(x):
            self._flip(self._flips[x])

    def contains(self, x: T) -> bool:
        """Return whether x is in the set right now."""
        return len(self._flips.get(x, ())) % 2 == 1

    def iterator(self) -> SnapshotIterator[T]:
        """Return an iterator over the current elements, ordered by their first add ever."""
        version = self._created
        self._created += 1
        return SnapshotIterator(self._walk(version, len(self._order)))

    def _walk(self, version: int, end: int) -> Iterator[T]:
        for i in range(end):
            x = self._order[i]
            if bisect_right(self._flips[x], version) % 2 == 1:
                yield x


# ---------- variant 4: iteration that never meets a removed element ----------

class _Link:
    """A list node that remembers every successor it has had."""

    __slots__ = ("value", "prev", "versions", "nexts")

    def __init__(self, value: Any, prev: _Link | None) -> None:
        self.value = value
        self.prev = prev                       # current predecessor, used by remove()
        self.versions: list[int] = []          # when each successor was set
        self.nexts: list[_Link | None] = []

    def set_next(self, version: int, node: _Link | None) -> None:
        if self.versions and self.versions[-1] == version:
            self.nexts[-1] = node  # no iterator saw the previous successor
        else:
            self.versions.append(version)
            self.nexts.append(node)

    def next_at(self, version: int) -> _Link | None:
        i = bisect_right(self.versions, version)
        return self.nexts[i - 1] if i else None


class SparseSnapshotSet(Generic[T]):
    """A SnapshotSet that iterates fast even when almost every element was removed."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._head = _Link(None, None)  # holds no element
        self._tail = self._head
        self._live: dict[T, _Link] = {}
        self._created = 0
        for x in items:
            self.add(x)

    def add(self, x: T) -> None:
        """Insert x as the newest element. Do nothing when x is present."""
        if x not in self._live:
            node = _Link(x, self._tail)
            self._live[x] = node
            self._tail.set_next(self._created, node)
            self._tail = node

    def remove(self, x: T) -> None:
        """Delete x. Do nothing when x is absent."""
        if x not in self._live:
            return
        node = self._live.pop(x)
        before, after = node.prev, node.next_at(self._created)
        assert before is not None  # only the head has no predecessor
        before.set_next(self._created, after)
        if after is None:
            self._tail = before
        else:
            after.prev = before
        # node keeps its own successors, because an older iterator may be standing on it.

    def contains(self, x: T) -> bool:
        """Return whether x is in the set right now."""
        return x in self._live

    def iterator(self) -> SnapshotIterator[T]:
        """Return an iterator over the current elements, in the order they were added."""
        version = self._created
        self._created += 1
        return SnapshotIterator(self._walk(version))

    def _walk(self, version: int) -> Iterator[T]:
        node = self._head.next_at(version)
        while node is not None:
            yield node.value
            node = node.next_at(version)


# ---------- follow-up 1: free the removed elements ----------

class _Node:
    """A record in a doubly linked list, so that it can be unlinked in constant time."""

    __slots__ = ("value", "added", "removed", "prev", "next")

    def __init__(self, value: Any, added: int) -> None:
        self.value = value
        self.added = added
        self.removed: int | None = None
        self.prev: _Node = self
        self.next: _Node = self


class ReclaimingSnapshotSet(Generic[T]):
    """A SnapshotSet that frees a removed element once no unfinished iterator can need it."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._ring = _Node(None, -1)  # sentinel: ring.next is the oldest, ring.prev the newest
        self._live: dict[T, _Node] = {}
        self._dead: deque[_Node] = deque()  # removed but still linked, by time of removal
        self._open: deque[tuple[int, weakref.ref[SnapshotIterator[T]]]] = deque()
        self._created = 0
        for x in items:
            self.add(x)

    def _collect(self) -> None:
        # A weak reference lets a dropped iterator count as finished.
        while self._open:
            iterator = self._open[0][1]()
            if iterator is not None and not iterator._finished():
                break
            self._open.popleft()
        oldest = self._open[0][0] if self._open else self._created
        # Iterator v needs a removed node only when v < node.removed.
        while self._dead and self._dead[0].removed <= oldest:
            node = self._dead.popleft()
            node.prev.next = node.next
            node.next.prev = node.prev

    def add(self, x: T) -> None:
        """Insert x as the newest element. Do nothing when x is present."""
        self._collect()
        if x not in self._live:
            node = _Node(x, self._created)
            self._live[x] = node
            node.prev, node.next = self._ring.prev, self._ring
            node.prev.next = node
            self._ring.prev = node

    def remove(self, x: T) -> None:
        """Delete x. Do nothing when x is absent."""
        if x in self._live:
            node = self._live.pop(x)
            node.removed = self._created
            self._dead.append(node)
        self._collect()

    def contains(self, x: T) -> bool:
        """Return whether x is in the set right now."""
        return x in self._live

    def iterator(self) -> SnapshotIterator[T]:
        """Return an iterator over the current elements, in the order they were added."""
        self._collect()
        version = self._created
        self._created += 1
        result = SnapshotIterator(self._walk(version))
        self._open.append((version, weakref.ref(result)))
        return result

    def stored_count(self) -> int:
        """Return how many elements are held in memory: present ones plus removed ones not yet freed."""
        self._collect()
        return len(self._live) + len(self._dead)

    def _walk(self, version: int) -> Iterator[T]:
        # The walk pauses only on a node that this version sees. Such a node is not freed
        # while the iterator is unfinished, so node.next is safe to follow afterward.
        node = self._ring.next
        while node is not self._ring and node.added <= version:
            if node.removed is None or node.removed > version:
                yield node.value
            node = node.next
