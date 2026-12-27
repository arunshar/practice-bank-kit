"""Random picks over weighted sets, a ticker portfolio and a stream of symbols."""

from __future__ import annotations

import random
from bisect import bisect_right
from collections.abc import Hashable, Iterable
from typing import Generic, TypeVar

T = TypeVar("T", bound=Hashable)


def _check_weight(weight: int) -> None:
    # type() is used so that True, a subclass instance of int, is rejected too.
    if type(weight) is not int or weight <= 0:
        raise ValueError(f"weight must be a positive integer, got {weight!r}")


def _check_ticket(ticket: int, total: int) -> None:
    if type(ticket) is not int or not 0 <= ticket < total:
        raise ValueError(f"ticket must be an integer in [0, {total}), got {ticket!r}")


class _PrefixTree:
    """Fenwick tree over positive integers that can also grow and shrink.

    Node i (1-based) stores the sum of the i & -i values that end at position i.
    """

    def __init__(self) -> None:
        self._node: list[int] = [0]  # Index 0 is unused padding.

    def append(self, value: int) -> None:
        """Add a value at the end in O(log n)."""
        index = len(self._node)
        stop = index - (index & -index)
        node_sum = value
        child = index - 1
        while child > stop:  # The children tile the rest of the new node's range.
            node_sum += self._node[child]
            child -= child & -child
        self._node.append(node_sum)

    def pop(self) -> None:
        """Drop the last value in O(1). No earlier node covers the last position."""
        self._node.pop()

    def add(self, slot: int, delta: int) -> None:
        """Add delta to the value in the 0-based slot in O(log n)."""
        index = slot + 1
        while index < len(self._node):
            self._node[index] += delta
            index += index & -index

    def find(self, ticket: int) -> int:
        """Return the 0-based slot s with prefix(s) <= ticket < prefix(s + 1)."""
        size = len(self._node) - 1
        position = 0  # The first `position` values are known to sum to <= ticket.
        step = 1 << size.bit_length() >> 1  # Largest power of two <= size.
        while step:
            candidate = position + step
            # "<=" matters: a ticket equal to the block sum belongs to the next slot.
            if candidate <= size and self._node[candidate] <= ticket:
                position = candidate
                ticket -= self._node[candidate]
            step >>= 1
        return position


class WeightedPicker(Generic[T]):
    """A changing set of distinct items, each with a positive integer weight."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Start with no items. Use rng for every random choice when it is given."""
        self._rng = rng if rng is not None else random.Random()
        self._items: list[T] = []        # slot -> item, with no gaps
        self._weights: list[int] = []    # slot -> weight
        self._slot_of: dict[T, int] = {}  # item -> slot
        self._tree = _PrefixTree()
        self._total = 0

    def __len__(self) -> int:
        """Return the number of items in the set."""
        return len(self._items)

    def __contains__(self, item: object) -> bool:
        """Return True when the item is in the set."""
        return item in self._slot_of

    def total_weight(self) -> int:
        """Return the sum of all weights, which is 0 for an empty set."""
        return self._total

    def weight_of(self, item: T) -> int:
        """Return the weight of the item. Raise ValueError when it is absent."""
        return self._weights[self._require_slot(item)]

    def insert(self, item: T, weight: int) -> None:
        """Add a new item.

        Raise ValueError when the item is already present or when the weight is
        not a positive integer. A failed call leaves the set unchanged.
        """
        _check_weight(weight)
        if item in self._slot_of:
            raise ValueError(f"item is already present: {item!r}")
        self._slot_of[item] = len(self._items)
        self._items.append(item)
        self._weights.append(weight)
        self._tree.append(weight)
        self._total += weight

    def delete(self, item: T) -> None:
        """Remove the item. Raise ValueError when it is absent."""
        slot = self._require_slot(item)
        removed_weight = self._weights[slot]
        del self._slot_of[item]
        last_item = self._items.pop()
        last_weight = self._weights.pop()
        self._tree.pop()
        if slot < len(self._items):
            # The removed item was not last, so the last item fills its slot.
            self._items[slot] = last_item
            self._weights[slot] = last_weight
            self._slot_of[last_item] = slot
            self._tree.add(slot, last_weight - removed_weight)
        self._total -= removed_weight

    def update_weight(self, item: T, weight: int) -> None:
        """Replace the weight of an item that is present.

        Raise ValueError when the item is absent or when the weight is not a
        positive integer. A failed call leaves the set unchanged.
        """
        _check_weight(weight)
        slot = self._require_slot(item)
        delta = weight - self._weights[slot]
        self._weights[slot] = weight
        self._tree.add(slot, delta)
        self._total += delta

    def owner_of_ticket(self, ticket: int) -> T:
        """Return the item that owns the ticket.

        The tickets are the integers from 0 to total_weight() - 1. Every ticket
        has one owner, and every item owns exactly as many tickets as its weight.
        Which tickets an item owns is not specified, and it may change after any
        call that changes the set. Raise ValueError for any other ticket.
        """
        _check_ticket(ticket, self._total)
        return self._items[self._tree.find(ticket)]

    def pick(self) -> T:
        """Return a random item with chance weight / total_weight().

        The set does not change. Raise ValueError when the set is empty.
        """
        if not self._items:
            raise ValueError("cannot pick from an empty set")
        return self.owner_of_ticket(self._rng.randrange(self._total))

    def pick_distinct(self, count: int) -> list[T]:
        """Return count different items in the order in which they were drawn.

        Each draw picks among the items not drawn yet, with chance equal to the
        item's weight over the total weight of those items. The set holds the
        same items and weights after the call. Raise ValueError unless count is
        an integer from 0 to the number of items.
        """
        if type(count) is not int or not 0 <= count <= len(self._items):
            raise ValueError(f"count must be in [0, {len(self._items)}], got {count!r}")
        drawn: list[tuple[T, int]] = []
        try:
            for _ in range(count):
                item = self.pick()
                drawn.append((item, self.weight_of(item)))
                self.delete(item)
        finally:
            for item, weight in drawn:
                if item not in self._slot_of:
                    self.insert(item, weight)
        return [item for item, _ in drawn]

    def remove(self, item: T) -> None:
        """Remove the item, exactly as delete does. Raise ValueError when absent."""
        self.delete(item)

    def sample(self) -> T:
        """Return a random item with chance weight / total_weight(), as pick does."""
        return self.pick()

    def _require_slot(self, item: T) -> int:
        slot = self._slot_of.get(item)
        if slot is None:
            raise ValueError(f"item is not present: {item!r}")
        return slot


class FixedWeightPicker(Generic[T]):
    """A set of distinct items whose positive integer weights never change."""

    def __init__(
        self, pairs: Iterable[tuple[T, int]], rng: random.Random | None = None
    ) -> None:
        """Store the (item, weight) pairs. Use rng for random choices when given.

        Raise ValueError when there are no pairs, when an item repeats, or when a
        weight is not a positive integer.
        """
        self._rng = rng if rng is not None else random.Random()
        self._items: list[T] = []
        self._ends: list[int] = []  # Running totals, strictly increasing.
        seen: set[T] = set()
        total = 0
        for item, weight in pairs:
            _check_weight(weight)
            if item in seen:
                raise ValueError(f"item is repeated: {item!r}")
            seen.add(item)
            total += weight
            self._items.append(item)
            self._ends.append(total)
        if not self._items:
            raise ValueError("at least one item is needed")

    def total_weight(self) -> int:
        """Return the sum of all weights."""
        return self._ends[-1]

    def owner_of_ticket(self, ticket: int) -> T:
        """Return the item that owns the ticket.

        The tickets are the integers from 0 to total_weight() - 1. Every item
        owns exactly as many tickets as its weight. Raise ValueError for any
        other ticket.
        """
        _check_ticket(ticket, self._ends[-1])
        # The owner is the first item whose running total is above the ticket.
        return self._items[bisect_right(self._ends, ticket)]

    def pick(self) -> T:
        """Return a random item with chance weight / total_weight()."""
        return self.owner_of_ticket(self._rng.randrange(self._ends[-1]))


def _check_ticker(ticker: str) -> None:
    if not isinstance(ticker, str) or not ticker:
        raise ValueError(f"ticker must be a nonempty string, got {ticker!r}")


class TickerPortfolio:
    """A changing set of tickers in which every ticker has the same chance."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Start empty. Use rng for every random choice when it is given."""
        self._rng = rng if rng is not None else random.Random()
        self._tickers: list[str] = []      # No gaps.
        self._index_of: dict[str, int] = {}  # ticker -> position in the list

    def __len__(self) -> int:
        """Return the number of tickers that are present."""
        return len(self._tickers)

    def __contains__(self, ticker: object) -> bool:
        """Return True when the ticker is present, and False for any other value."""
        return isinstance(ticker, str) and ticker in self._index_of

    def add(self, ticker: str) -> bool:
        """Return True when the ticker is new and now added, False when present.

        Raise ValueError when the ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        if ticker in self._index_of:
            return False
        self._index_of[ticker] = len(self._tickers)
        self._tickers.append(ticker)
        return True

    def remove(self, ticker: str) -> bool:
        """Return True when the ticker was present and is now removed, else False.

        Raise ValueError when the ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        hole = self._index_of.pop(ticker, None)
        if hole is None:
            return False
        last = self._tickers.pop()
        if hole < len(self._tickers):  # Nothing moves when the last one is removed.
            self._tickers[hole] = last
            self._index_of[last] = hole
        return True

    def owner_of_number(self, number: int) -> str:
        """Return the ticker that owns the number.

        The numbers are the integers from 0 to len(self) - 1, and every ticker
        owns exactly one of them. Which one may change after any add or remove.
        Raise ValueError for any other number.
        """
        _check_ticket(number, len(self._tickers))
        return self._tickers[number]

    def random_ticker(self) -> str:
        """Return a present ticker, where each one has the same chance.

        Raise ValueError when the portfolio is empty.
        """
        if not self._tickers:
            raise ValueError("the portfolio is empty")
        return self.owner_of_number(self._rng.randrange(len(self._tickers)))


class TickerStreamSampler:
    """Holds one symbol from a stream, chosen in proportion to the weights."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Start with no arrivals. Take all randomness from rng.randrange."""
        self._rng = rng if rng is not None else random.Random()
        self._total = 0
        self._kept: object = None

    def total_weight(self) -> int:
        """Return the sum of the weights of all arrivals so far."""
        return self._total

    def add(self, symbol: object, weight: int = 1) -> None:
        """Record the next arrival.

        Raise ValueError when the weight is not a positive integer. A failed call
        leaves the sampler unchanged.
        """
        _check_weight(weight)
        self._total += weight
        # The new arrival replaces the kept one with chance weight / total.
        if self._rng.randrange(self._total) < weight:
            self._kept = symbol

    def current(self) -> object:
        """Return the chosen arrival.

        Raise ValueError when nothing has arrived.
        """
        if self._total == 0:  # Test the total, because None is a legal symbol.
            raise ValueError("no symbol has arrived")
        return self._kept
