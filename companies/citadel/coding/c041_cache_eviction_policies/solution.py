"""c041: One cache skeleton and four eviction rules.

  Cache        shared skeleton: capacity, key lookup, use counts, the get and put flow
  LRUCache     part 1, evicts the key that was used longest ago
  LFUCache     part 2, evicts the key with the fewest uses
  CustomCache  part 3, evicts the key that a caller-supplied function picks
  ScoredCache  variant 1, evicts the key with the lowest caller-supplied score

A subclass supplies three small hooks: _attach, _detach and _pick_victim.
No subclass repeats any part of get or put.
"""
from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from collections.abc import Callable, Hashable, Iterator
from typing import Any, NamedTuple


class Entry(NamedTuple):
    """A read-only record of one cached key."""

    key: Hashable
    value: Any
    use_count: int  # 1 when the key is stored, plus 1 for each later hit or overwrite
    inserted_at: int  # clock value when the key was stored
    last_used_at: int  # clock value of the latest use


class _Node:
    """A linked-list node that holds the current Entry of one key."""

    __slots__ = ("entry", "prev", "next")

    def __init__(self, entry: Entry | None) -> None:
        self.entry = entry
        self.prev: _Node | None = None
        self.next: _Node | None = None


class _LinkedList:
    """A doubly linked list with one sentinel, so no operation has an end case."""

    __slots__ = ("_sentinel",)

    def __init__(self) -> None:
        self._sentinel = _Node(None)
        self._sentinel.prev = self._sentinel.next = self._sentinel

    def append(self, node: _Node) -> None:
        last = self._sentinel.prev
        last.next = node
        node.prev = last
        node.next = self._sentinel
        self._sentinel.prev = node

    @staticmethod
    def remove(node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None

    def first(self) -> _Node:
        """Return the oldest node. The caller makes sure that the list is not empty."""
        return self._sentinel.next

    def is_empty(self) -> bool:
        return self._sentinel.next is self._sentinel

    def __iter__(self) -> Iterator[_Node]:
        node = self._sentinel.next
        while node is not self._sentinel:
            yield node
            node = node.next


class Cache(ABC):
    """The part that every cache shares."""

    def __init__(self, capacity: int) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0:
            raise ValueError(f"capacity must be a non-negative integer, not {capacity!r}")
        self._capacity = capacity
        self._nodes: dict[Hashable, _Node] = {}
        self._clock = 0

    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the stored value and count one use, or return default for a missing key."""
        node = self._nodes.get(key)
        if node is None:
            return default
        value = node.entry.value
        self._record_use(node, value)
        return value

    def put(self, key: Hashable, value: Any) -> None:
        """Store or overwrite the value, and evict one key first if a new key does not fit."""
        node = self._nodes.get(key)
        if node is not None:
            self._record_use(node, value)
            return
        if self._capacity == 0:
            return
        # The victim is picked before the new key joins, so a new key never evicts itself.
        victim = self._pick_victim() if len(self._nodes) == self._capacity else None
        now = self._clock + 1
        self._store(Entry(key, value, 1, now, now))
        if victim is not None:
            del self._nodes[victim.entry.key]
            self._detach(victim)

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._nodes)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether the key is stored, without counting a use."""
        return key in self._nodes

    def _record_use(self, node: _Node, value: Any) -> None:
        old = node.entry
        self._store(Entry(old.key, value, old.use_count + 1, old.inserted_at, self._clock + 1))
        self._detach(node)

    def _store(self, entry: Entry) -> None:
        """Attach a new node first. If a caller's function raises there, nothing has changed."""
        node = _Node(entry)
        self._attach(node)
        self._nodes[entry.key] = node
        self._clock = entry.last_used_at

    # The three hooks. A subclass keeps its own ordering of the nodes in them.
    @abstractmethod
    def _attach(self, node: _Node) -> None:
        """Add a node whose entry is newer than every other entry."""

    @abstractmethod
    def _detach(self, node: _Node) -> None:
        """Remove a node. Its replacement or successor is already attached."""

    @abstractmethod
    def _pick_victim(self) -> _Node:
        """Return the node to evict from a full cache, without removing it."""


class LRUCache(Cache):
    """Part 1."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._by_recency = _LinkedList()  # oldest use first

    def _attach(self, node: _Node) -> None:
        self._by_recency.append(node)

    def _detach(self, node: _Node) -> None:
        self._by_recency.remove(node)

    def _pick_victim(self) -> _Node:
        return self._by_recency.first()


class LFUCache(Cache):
    """Part 2."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._levels: dict[int, _LinkedList] = {}  # use count -> nodes, oldest use first
        self._lowest = 0  # smallest use count that has a node

    def _attach(self, node: _Node) -> None:
        count = node.entry.use_count
        if count not in self._levels:
            self._levels[count] = _LinkedList()
        self._levels[count].append(node)
        if count == 1:  # a new key always has the smallest possible count
            self._lowest = 1

    def _detach(self, node: _Node) -> None:
        count = node.entry.use_count
        level = self._levels[count]
        level.remove(node)
        if level.is_empty():
            del self._levels[count]
            # An eviction never gets here with count == _lowest, because the new key has
            # set _lowest to 1 and shares level 1 with any victim from it. So this is a
            # use, and the key has just moved to count + 1.
            if count == self._lowest:
                self._lowest = count + 1

    def _pick_victim(self) -> _Node:
        return self._levels[self._lowest].first()


class CustomCache(LRUCache):
    """Part 3."""

    def __init__(self, capacity: int, choose_victim: Callable[[tuple[Entry, ...]], Hashable]) -> None:
        super().__init__(capacity)
        if not callable(choose_victim):
            raise TypeError("choose_victim must be callable")
        self._choose_victim = choose_victim

    def _pick_victim(self) -> _Node:
        # The function gets read-only entries, so it cannot damage the links or the counts.
        key = self._choose_victim(tuple(node.entry for node in self._by_recency))
        try:
            return self._nodes[key]
        except (KeyError, TypeError):  # TypeError: the function returned an unhashable object
            raise ValueError(f"choose_victim returned {key!r}, which is not a stored key") from None


class ScoredCache(Cache):
    """Variant 1."""

    def __init__(self, capacity: int, score: Callable[[Entry], float]) -> None:
        super().__init__(capacity)
        if not callable(score):
            raise TypeError("score must be callable")
        self._score = score
        # Records are (score, last_used_at, node). The clock value is unique, so a tie in the
        # score goes to the oldest use and two nodes are never compared.
        self._heap: list[tuple[float, int, _Node]] = []

    def _attach(self, node: _Node) -> None:
        score = self._score(node.entry)
        if isinstance(score, bool) or not isinstance(score, (int, float)) or score != score:
            # Only NaN differs from itself. It has no place in any ordering.
            raise ValueError(f"score must return a real number, not {score!r}")
        heapq.heappush(self._heap, (score, node.entry.last_used_at, node))

    def _detach(self, node: _Node) -> None:
        # The old record stays in the heap as a stale record. A rebuild runs only after at
        # least len(self) stale records exist, so its cost is spread over those operations.
        if len(self._heap) > 2 * len(self._nodes):
            self._heap = [record for record in self._heap if self._is_live(record[2])]
            heapq.heapify(self._heap)

    def _pick_victim(self) -> _Node:
        while not self._is_live(self._heap[0][2]):
            heapq.heappop(self._heap)
        return self._heap[0][2]

    def _is_live(self, node: _Node) -> bool:
        return self._nodes.get(node.entry.key) is node
