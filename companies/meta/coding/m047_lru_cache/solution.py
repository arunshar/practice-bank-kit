"""m047: cache that evicts the least recently used key, with three variants."""

from __future__ import annotations

import heapq
from collections import OrderedDict
from typing import Dict, List, Optional, Tuple

MISSING = -1


def _require_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless value is a plain integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


class _Node:
    """One cache entry and its two neighbors in order of use."""

    __slots__ = ("key", "value", "weight", "expires_at", "prev", "next")

    def __init__(self, key: int = 0, value: int = 0) -> None:
        self.key = key
        self.value = value
        self.weight = 1  # used only by WeightedLRUCache
        self.expires_at = 0  # used only by ExpiringLRUCache
        self.prev: Optional[_Node] = None
        self.next: Optional[_Node] = None


class _RecencyList:
    """Doubly linked list with the oldest use at the front.

    Two sentinel nodes mark the ends, so linking and unlinking a real node
    never has to test for a missing neighbor.
    """

    def __init__(self) -> None:
        self._front = _Node()
        self._back = _Node()
        self._front.next = self._back
        self._back.prev = self._front

    def append(self, node: _Node) -> None:
        """Link node in as the most recently used entry."""
        last = self._back.prev
        last.next = node
        node.prev = last
        node.next = self._back
        self._back.prev = node

    def unlink(self, node: _Node) -> None:
        """Take node out of the list."""
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None

    def move_to_back(self, node: _Node) -> None:
        """Mark a linked node as the most recently used entry."""
        self.unlink(node)
        self.append(node)

    def oldest(self) -> _Node:
        """Return the least recently used node. The list must not be empty."""
        return self._front.next

    def keys(self) -> List[int]:
        """Return all keys, oldest use first."""
        result = []
        node = self._front.next
        while node is not self._back:
            result.append(node.key)
            node = node.next
        return result


class LRUCache:
    """Holds at most capacity keys and evicts the least recently used one.

    Raises ValueError when capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        _require_int("capacity", capacity, 1)
        self._capacity = capacity
        # Invariant: _nodes and _order hold exactly the same nodes.
        self._nodes: Dict[int, _Node] = {}
        self._order = _RecencyList()

    def get(self, key: int) -> int:
        """Return the value stored under key, or MISSING when it is absent.

        Finding the key counts as a use. Raises ValueError for a bad key.
        """
        _require_int("key", key, 0)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.move_to_back(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        """Store value under key and count it as a use.

        A new key in a full cache first evicts the least recently used key.
        Raises ValueError for a bad key or value.
        """
        _require_int("key", key, 0)
        _require_int("value", value, 0)
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._order.move_to_back(node)
            return
        if len(self._nodes) == self._capacity:
            victim = self._order.oldest()
            self._order.unlink(victim)
            # The node stores its key so that the map entry can be found here.
            del self._nodes[victim.key]
        node = _Node(key, value)
        self._nodes[key] = node
        self._order.append(node)

    def keys_oldest_first(self) -> List[int]:
        """Return the stored keys from least to most recently used."""
        return self._order.keys()


class ShortLRUCache:
    """Behaves exactly like LRUCache. Any standard library type is allowed.

    Raises ValueError when capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        _require_int("capacity", capacity, 1)
        self._capacity = capacity
        self._data: "OrderedDict[int, int]" = OrderedDict()

    def get(self, key: int) -> int:
        """Return the value stored under key, or MISSING when it is absent.

        Finding the key counts as a use. Raises ValueError for a bad key.
        """
        _require_int("key", key, 0)
        if key not in self._data:
            return MISSING
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key: int, value: int) -> None:
        """Store value under key and count it as a use.

        A new key in a full cache first evicts the least recently used key.
        Raises ValueError for a bad key or value.
        """
        _require_int("key", key, 0)
        _require_int("value", value, 0)
        if key in self._data:
            self._data.move_to_end(key)
        elif len(self._data) == self._capacity:
            self._data.popitem(last=False)
        self._data[key] = value

    def keys_oldest_first(self) -> List[int]:
        """Return the stored keys from least to most recently used."""
        return list(self._data)


class WeightedLRUCache:
    """Holds entries whose total weight never passes budget.

    Raises ValueError when budget is not an integer of at least 1.
    """

    def __init__(self, budget: int) -> None:
        _require_int("budget", budget, 1)
        self._budget = budget
        self._total = 0  # Invariant: sum of the weights of all stored nodes.
        self._nodes: Dict[int, _Node] = {}
        self._order = _RecencyList()

    def _remove(self, node: _Node) -> None:
        self._order.unlink(node)
        del self._nodes[node.key]
        self._total -= node.weight

    def get(self, key: int) -> int:
        """Return the value stored under key, or MISSING when it is absent.

        Finding the key counts as a use. Raises ValueError for a bad key.
        """
        _require_int("key", key, 0)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.move_to_back(node)
        return node.value

    def put(self, key: int, value: int, weight: int) -> bool:
        """Store the entry and return True, evicting old entries until it fits.

        Entries leave in order from the least recently used. Returns False when
        weight alone is over the budget. In that case any older entry under key
        is removed and the other entries stay. Raises ValueError for bad input.
        """
        _require_int("key", key, 0)
        _require_int("value", value, 0)
        _require_int("weight", weight, 1)
        old = self._nodes.get(key)
        if old is not None:
            self._remove(old)
        if weight > self._budget:
            return False
        # An empty cache has total 0, so this loop stops before it runs dry.
        while self._total + weight > self._budget:
            self._remove(self._order.oldest())
        node = _Node(key, value)
        node.weight = weight
        self._nodes[key] = node
        self._order.append(node)
        self._total += weight
        return True

    def keys_oldest_first(self) -> List[int]:
        """Return the stored keys from least to most recently used."""
        return self._order.keys()


class ExpiringLRUCache:
    """Holds at most capacity live entries, each with a limited lifetime.

    Raises ValueError when capacity is not an integer of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        _require_int("capacity", capacity, 1)
        self._capacity = capacity
        self._now = 0
        self._nodes: Dict[int, _Node] = {}
        self._order = _RecencyList()
        # Pairs (expires_at, key). A pair is stale when its entry was replaced
        # or evicted. Every stored entry has at least one matching pair.
        self._deadlines: List[Tuple[int, int]] = []

    def _remove(self, node: _Node) -> None:
        self._order.unlink(node)
        del self._nodes[node.key]

    def _advance(self, now: int) -> None:
        """Move the clock to now and remove every entry that has expired."""
        self._now = now
        while self._deadlines and self._deadlines[0][0] <= now:
            expires_at, key = heapq.heappop(self._deadlines)
            node = self._nodes.get(key)
            if node is not None and node.expires_at == expires_at:
                self._remove(node)

    def _check_time(self, now: int) -> None:
        _require_int("now", now, 0)
        if now < self._now:
            raise ValueError("now must not go backward")

    def get(self, key: int, now: int) -> int:
        """Return the live value stored under key at time now, or MISSING.

        Finding the key counts as a use and does not extend its lifetime.
        Raises ValueError for a bad key or when now is earlier than before.
        """
        _require_int("key", key, 0)
        self._check_time(now)
        self._advance(now)
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.move_to_back(node)
        return node.value

    def put(self, key: int, value: int, now: int, ttl: int) -> None:
        """Store value under key for every time t with now <= t < now + ttl.

        Expired entries free their room first. If the cache is still full, a new
        key evicts the least recently used live key. Raises ValueError for bad
        input or when now is earlier than before.
        """
        _require_int("key", key, 0)
        _require_int("value", value, 0)
        _require_int("ttl", ttl, 1)
        self._check_time(now)
        self._advance(now)
        node = self._nodes.get(key)
        if node is not None:
            self._order.move_to_back(node)
        else:
            if len(self._nodes) == self._capacity:
                self._remove(self._order.oldest())
            node = _Node(key)
            self._nodes[key] = node
            self._order.append(node)
        node.value = value
        node.expires_at = now + ttl
        heapq.heappush(self._deadlines, (node.expires_at, key))
        # Drop stale pairs once they outnumber the entries, to bound the memory.
        if len(self._deadlines) > 2 * len(self._nodes) + 8:
            self._deadlines = [(n.expires_at, k) for k, n in self._nodes.items()]
            heapq.heapify(self._deadlines)

    def keys_oldest_first(self) -> List[int]:
        """Return the keys live at the latest time seen, oldest use first."""
        return self._order.keys()
