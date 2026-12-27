"""Weighted random selection.

WeightedPicker keeps a changing set of items in a Fenwick tree, so inserts,
deletes, weight updates and picks all take O(log n). FixedWeightPicker handles
weights that never change with running totals and a binary search.
"""

from __future__ import annotations

import random
from bisect import bisect_left
from collections.abc import Hashable, Iterable
from typing import Generic, TypeVar

T = TypeVar("T", bound=Hashable)


def _validate_weight(weight: int) -> None:
    if isinstance(weight, bool) or not isinstance(weight, int) or weight <= 0:
        raise ValueError(f"weight must be a positive integer, got {weight!r}")


def _validate_ticket(ticket: int, total: int) -> None:
    if isinstance(ticket, bool) or not isinstance(ticket, int):
        raise ValueError(f"ticket must be an integer, got {ticket!r}")
    if ticket < 0 or ticket >= total:
        raise ValueError(f"ticket must be in [0, {total}), got {ticket}")


def _draw_ticket(rng: random.Random, total: int) -> int:
    """Return a uniform random ticket from 0 to total - 1."""
    return int(rng.random() * total)


class WeightedPicker(Generic[T]):
    """A mutable set of items that supports random picks in proportion to weight.

    Items live in a dense array of slots. The Fenwick tree is 1-based, so the
    item in slot s is stored at tree position s + 1.
    """

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._items: list[T] = []
        self._weights: list[int] = []
        self._slots: dict[T, int] = {}
        self._tree: list[int] = [0]
        self._total = 0

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, item: object) -> bool:
        return item in self._slots

    def total_weight(self) -> int:
        """Return the sum of the weights of all present items."""
        return self._total

    def weight_of(self, item: T) -> int:
        """Return the weight of an item that is present."""
        return self._weights[self._slot(item)]

    def insert(self, item: T, weight: int) -> None:
        """Add a new item. Raise ValueError for a duplicate or a bad weight."""
        _validate_weight(weight)
        if item in self._slots:
            raise ValueError(f"item already present: {item!r}")
        self._slots[item] = len(self._items)
        self._items.append(item)
        self._weights.append(weight)
        self._append_node(weight)
        self._total += weight

    def delete(self, item: T) -> None:
        """Remove an item by moving the last item into its slot."""
        slot = self._slot(item)
        weight = self._weights[slot]
        last_slot = len(self._items) - 1
        if slot != last_slot:
            last_item = self._items[last_slot]
            last_weight = self._weights[last_slot]
            self._items[slot] = last_item
            self._weights[slot] = last_weight
            self._slots[last_item] = slot
            self._add(slot, last_weight - weight)
        self._items.pop()
        self._weights.pop()
        self._tree.pop()
        del self._slots[item]
        self._total -= weight

    def update_weight(self, item: T, weight: int) -> None:
        """Change the weight of an item that is present."""
        _validate_weight(weight)
        slot = self._slot(item)
        delta = weight - self._weights[slot]
        self._weights[slot] = weight
        self._add(slot, delta)
        self._total += delta

    def owner_of_ticket(self, ticket: int) -> T:
        """Return the item that owns the given ticket."""
        _validate_ticket(ticket, self._total)
        return self._items[self._find_slot(ticket)]

    def pick(self) -> T:
        """Return a random item with probability weight / total_weight()."""
        if not self._items:
            raise ValueError("cannot pick from an empty set")
        return self.owner_of_ticket(_draw_ticket(self._rng, self._total))

    def pick_distinct(self, count: int) -> list[T]:
        """Draw count different items one after another, without replacement.

        Each drawn item is taken out of the set so that later draws use the
        remaining weights. The drawn items are then added back.
        """
        if isinstance(count, bool) or not isinstance(count, int):
            raise ValueError(f"count must be an integer, got {count!r}")
        if count < 0 or count > len(self._items):
            raise ValueError(f"count must be in [0, {len(self._items)}], got {count}")
        drawn: list[tuple[T, int]] = []
        for _ in range(count):
            item = self.pick()
            drawn.append((item, self.weight_of(item)))
            self.delete(item)
        for item, weight in drawn:
            self.insert(item, weight)
        return [item for item, _ in drawn]

    def _slot(self, item: T) -> int:
        if item not in self._slots:
            raise ValueError(f"item not present: {item!r}")
        return self._slots[item]

    def _append_node(self, weight: int) -> None:
        position = len(self._tree)
        block_start = position - (position & -position)
        node_sum = weight
        child = position - 1
        while child > block_start:
            node_sum += self._tree[child]
            child -= child & -child
        self._tree.append(node_sum)

    def _add(self, slot: int, delta: int) -> None:
        position = slot + 1
        while position < len(self._tree):
            self._tree[position] += delta
            position += position & -position

    def _find_slot(self, ticket: int) -> int:
        size = len(self._items)
        position = 0
        jump = 1 << (size.bit_length() - 1)
        while jump:
            following = position + jump
            if following <= size and self._tree[following] <= ticket:
                position = following
                ticket -= self._tree[following]
            jump >>= 1
        return position


class FixedWeightPicker(Generic[T]):
    """Random picks in proportion to weights that are given once."""

    def __init__(
        self, pairs: Iterable[tuple[T, int]], rng: random.Random | None = None
    ) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._items: list[T] = []
        self._running_totals: list[int] = []
        seen: set[T] = set()
        total = 0
        for item, weight in pairs:
            _validate_weight(weight)
            if item in seen:
                raise ValueError(f"duplicate item: {item!r}")
            seen.add(item)
            total += weight
            self._items.append(item)
            self._running_totals.append(total)
        if not self._items:
            raise ValueError("at least one item is required")

    def total_weight(self) -> int:
        """Return the sum of all weights."""
        return self._running_totals[-1]

    def owner_of_ticket(self, ticket: int) -> T:
        """Return the item that owns the given ticket."""
        _validate_ticket(ticket, self.total_weight())
        return self._items[bisect_left(self._running_totals, ticket)]

    def pick(self) -> T:
        """Return a random item with probability weight / total_weight()."""
        return self.owner_of_ticket(_draw_ticket(self._rng, self.total_weight()))


# Added later for the source's method names and for the phone version.
# Nothing below this line is part of the review card, and it has no planted bugs.
WeightedPicker.remove = WeightedPicker.delete
WeightedPicker.sample = WeightedPicker.pick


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
        _validate_ticket(number, len(self._tickers))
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
        _validate_weight(weight)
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
