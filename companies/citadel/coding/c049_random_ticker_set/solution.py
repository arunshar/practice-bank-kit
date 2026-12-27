"""Portfolio of tickers with add, remove and random choice."""

from __future__ import annotations

import random
from typing import Optional


def _check_ticker(ticker: str) -> None:
    if not isinstance(ticker, str) or not ticker:
        raise ValueError("ticker must be a nonempty string")


class Portfolio:
    """A changing set of tickers that can return a uniformly random member."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        """Create an empty portfolio. Use rng for every random choice if given."""
        self._rng = rng if rng is not None else random.Random()
        # Invariant: _tickers has no gaps, and _slot[t] == i exactly when
        # _tickers[i] == t.
        self._tickers: list[str] = []
        self._slot: dict[str, int] = {}

    def __len__(self) -> int:
        """Return the number of tickers that are present."""
        return len(self._tickers)

    def __contains__(self, ticker: object) -> bool:
        """Return True if the ticker is present, and False for any other value."""
        return isinstance(ticker, str) and ticker in self._slot

    def add(self, ticker: str) -> bool:
        """Add the ticker. Return True if it is new and False if it was present.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        if ticker in self._slot:
            return False
        self._slot[ticker] = len(self._tickers)
        self._tickers.append(ticker)
        return True

    def remove(self, ticker: str) -> bool:
        """Remove the ticker. Return True if it was present and False if not.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        if ticker not in self._slot:
            return False
        hole = self._slot.pop(ticker)
        last = self._tickers.pop()
        # When the removed ticker was in the last slot, there is no hole to fill.
        if hole < len(self._tickers):
            self._tickers[hole] = last
            self._slot[last] = hole
        return True

    def random_ticker(self) -> str:
        """Return a present ticker, where each one has the same chance.

        Raise ValueError if the portfolio is empty.
        """
        if not self._tickers:
            raise ValueError("the portfolio is empty")
        return self._tickers[self._rng.randrange(len(self._tickers))]

    def sample(self, count: int) -> list[str]:
        """Return count different present tickers in random order.

        Every ordered choice has the same chance, and the portfolio is unchanged.
        Raise ValueError if count is not an integer from 0 to len(self).
        """
        if not isinstance(count, int) or isinstance(count, bool):
            raise ValueError("count must be an integer")
        if not 0 <= count <= len(self._tickers):
            raise ValueError("count must be between 0 and the portfolio size")
        return self._rng.sample(self._tickers, count)


def _check_weight(weight: int) -> None:
    if not isinstance(weight, int) or isinstance(weight, bool) or weight < 1:
        raise ValueError("weight must be a positive integer")


class WeightedPortfolio:
    """A changing set of tickers, each with a positive integer weight."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        """Create an empty portfolio. Use rng for every random choice if given."""
        self._rng = rng if rng is not None else random.Random()
        self._tickers: list[str] = []
        self._slot: dict[str, int] = {}
        self._weights: list[int] = []
        # Fenwick tree, 1-based. _tree[i] is the sum of the weights of the slots
        # in (i - lowbit(i), i], and _tree[0] is unused.
        self._tree: list[int] = [0]
        self._total = 0

    def __len__(self) -> int:
        """Return the number of tickers that are present."""
        return len(self._tickers)

    def __contains__(self, ticker: object) -> bool:
        """Return True if the ticker is present, and False for any other value."""
        return isinstance(ticker, str) and ticker in self._slot

    def total_weight(self) -> int:
        """Return the sum of the weights of the present tickers."""
        return self._total

    def weight_of(self, ticker: str) -> int:
        """Return the weight of the ticker, which is 0 if it is absent.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        if ticker not in self._slot:
            return 0
        return self._weights[self._slot[ticker]]

    def add(self, ticker: str, weight: int) -> bool:
        """Return True if the ticker is new, and False if it was present.

        A present ticker keeps its old weight. Raise ValueError for a bad ticker
        or for a weight that is not a positive integer.
        """
        _check_ticker(ticker)
        _check_weight(weight)
        if ticker in self._slot:
            return False
        self._slot[ticker] = len(self._tickers)
        self._tickers.append(ticker)
        self._weights.append(weight)
        # The new node covers its own slot and a block of earlier slots.
        node = len(self._tickers)
        covered = self._prefix(node - 1) - self._prefix(node - (node & -node))
        self._tree.append(weight + covered)
        self._total += weight
        return True

    def set_weight(self, ticker: str, weight: int) -> bool:
        """Return True if the ticker was present and now has the new weight.

        Return False if it is absent. Raise ValueError for a bad ticker or weight.
        """
        _check_ticker(ticker)
        _check_weight(weight)
        if ticker not in self._slot:
            return False
        self._change(self._slot[ticker], weight)
        return True

    def remove(self, ticker: str) -> bool:
        """Return True if the ticker was present and is now removed.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        if ticker not in self._slot:
            return False
        hole = self._slot.pop(ticker)
        last = self._tickers.pop()
        last_weight = self._weights.pop()
        # No earlier node covers the last slot, so its node can simply be dropped.
        self._tree.pop()
        # The popped weight leaves the total. If it moves into the hole, the change
        # below adds it back and takes the removed weight out instead.
        self._total -= last_weight
        if hole < len(self._tickers):
            self._tickers[hole] = last
            self._slot[last] = hole
            self._change(hole, last_weight)
        return True

    def random_ticker(self) -> str:
        """Return a ticker with chance equal to its weight over the total weight.

        Raise ValueError if the portfolio is empty.
        """
        if not self._tickers:
            raise ValueError("the portfolio is empty")
        ticket = self._rng.randrange(self._total)
        # Walk down the tree to find the slot whose ticket range holds the ticket.
        below, step = 0, 1 << (len(self._tickers).bit_length() - 1)
        while step:
            if below + step <= len(self._tickers) and self._tree[below + step] <= ticket:
                below += step
                ticket -= self._tree[below]
            step >>= 1
        return self._tickers[below]

    def _prefix(self, node: int) -> int:
        total = 0
        while node:
            total += self._tree[node]
            node &= node - 1
        return total

    def _change(self, slot: int, weight: int) -> None:
        delta = weight - self._weights[slot]
        self._weights[slot] = weight
        self._total += delta
        node = slot + 1
        while node < len(self._tree):
            self._tree[node] += delta
            node += node & -node


class StreamPicker:
    """One randomly chosen arrival from a stream of tickers that is not stored."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        """Create a picker with no arrivals. Use rng for every random choice if given."""
        self._rng = rng if rng is not None else random.Random()
        self._seen = 0
        self._chosen: Optional[str] = None

    @property
    def seen(self) -> int:
        """Return the number of arrivals so far."""
        return self._seen

    def add(self, ticker: str) -> None:
        """Record one arrival.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        self._seen += 1
        # The new arrival replaces the choice with chance 1 / seen.
        if self._rng.randrange(self._seen) == 0:
            self._chosen = ticker

    def current(self) -> str:
        """Return the chosen ticker, which changes only during add.

        Raise ValueError if nothing has arrived.
        """
        if self._chosen is None:
            raise ValueError("nothing has arrived")
        return self._chosen


class LotPortfolio:
    """A changing collection of lots, where one ticker may have many lots."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        """Create an empty portfolio. Use rng for every random choice if given."""
        self._rng = rng if rng is not None else random.Random()
        # One list entry per lot. _slots[t] lists the indices that hold t, and a
        # ticker with no lots has no key. _ranks[i] is the place of i inside its
        # own index list, so _slots[_lots[i]][_ranks[i]] == i.
        self._lots: list[str] = []
        self._ranks: list[int] = []
        self._slots: dict[str, list[int]] = {}

    def __len__(self) -> int:
        """Return the number of lots over all tickers."""
        return len(self._lots)

    def lots_of(self, ticker: str) -> int:
        """Return the number of lots of the ticker, which is 0 if it has none.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        return len(self._slots.get(ticker, ()))

    def add_lot(self, ticker: str) -> bool:
        """Add one lot. Return True if the ticker had no lots before the call.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        is_new = ticker not in self._slots
        indices = self._slots.setdefault(ticker, [])
        self._ranks.append(len(indices))
        indices.append(len(self._lots))
        self._lots.append(ticker)
        return is_new

    def remove_lot(self, ticker: str) -> bool:
        """Remove one lot. Return True if there was one and False if not.

        Raise ValueError if ticker is not a nonempty string.
        """
        _check_ticker(ticker)
        if ticker not in self._slots:
            return False
        indices = self._slots[ticker]
        hole = indices.pop()
        if not indices:
            del self._slots[ticker]
        last, rank = self._lots.pop(), self._ranks.pop()
        if hole < len(self._lots):
            # The last lot moves into the hole. Its ticker still has a key, because
            # this lot was not the one removed, even if the tickers are equal.
            self._lots[hole] = last
            self._ranks[hole] = rank
            self._slots[last][rank] = hole
        return True

    def random_ticker(self) -> str:
        """Return a ticker with chance equal to its lots divided by all lots.

        Raise ValueError if there are no lots.
        """
        if not self._lots:
            raise ValueError("the portfolio is empty")
        return self._lots[self._rng.randrange(len(self._lots))]
