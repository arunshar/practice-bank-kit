"""Per-exchange and market-wide best bid and ask for one stock.

Every side of every exchange is a price ladder: a dictionary of totals plus a
heap with lazy deletion. A second pair of ladders tracks the whole market, so
both queries read the top of a heap in O(1). Updates cost amortized O(log n).

Prices are positive integers in cents. Quantities are integers.
"""

from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Optional, Tuple

BID = "bid"
ASK = "ask"

Order = Tuple[str, int, int, str]
Quote = Tuple[Optional[int], Optional[int]]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(exchange: object, price: object, side: object) -> None:
    _validate_exchange(exchange)
    if not _is_int(price) or price <= 0:
        raise ValueError("price must be a positive integer number of cents")
    if not isinstance(side, str) or side not in (BID, ASK):
        raise ValueError("side must be 'bid' or 'ask'")


def _validate_exchange(exchange: object) -> None:
    if not isinstance(exchange, str) or not exchange:
        raise ValueError("exchange must be a non-empty string")


class PriceLadder:
    """Totals by price for one side, with constant-time access to the best price."""

    _MAX_STALE = 16

    def __init__(self, side: str) -> None:
        self._sign = -1 if side == BID else 1
        self._totals: Dict[int, int] = {}
        self._heap: List[int] = []

    def quantity(self, price: int) -> int:
        """Return the total resting at a price, or 0."""
        return self._totals.get(price, 0)

    def best(self) -> Optional[int]:
        """Return the best live price, or None when the side is empty."""
        return self._sign * self._heap[0] if self._heap else None

    def set(self, price: int, total: int) -> None:
        """Store the new total at a price. A total of 0 removes the level."""
        if total == 0:
            self._totals.pop(price, None)
            self._prune()
            return
        if price not in self._totals:
            heapq.heappush(self._heap, self._sign * price)
        self._totals[price] = total

    def _prune(self) -> None:
        """Drop stale prices from the top and compact the heap when needed."""
        while self._heap and self._sign * self._heap[0] not in self._totals:
            heapq.heappop(self._heap)
        if len(self._heap) - len(self._totals) > self._MAX_STALE:
            self._heap = [self._sign * price for price in self._totals]
            heapq.heapify(self._heap)


class MultiExchangeBook:
    """Resting quantity of one stock on many exchanges."""

    def __init__(self, data: Iterable[Order] = ()) -> None:
        """Apply (exchange_id, price, quantity, order_type) tuples in order.

        Raise ValueError at the first invalid order.
        """
        self._exchanges: Dict[str, Dict[str, PriceLadder]] = {}
        self._market = self._new_ladders()
        for order in data:
            try:
                exchange, price, quantity, side = order
            except TypeError as error:
                raise ValueError("an order must have four fields") from error
            self.add(exchange, price, quantity, side)

    def add(self, exchange: str, price: int, quantity: int, side: str) -> None:
        """Change the total at one price by quantity, which may be negative.

        Raise ValueError, and change nothing, for an invalid argument or when
        the total would fall below 0.
        """
        _validate(exchange, price, side)
        if not _is_int(quantity):
            raise ValueError("quantity must be an integer")
        if quantity == 0:
            return
        total = self.get_quantity(exchange, price, side) + quantity
        if total < 0:
            raise ValueError("cannot remove more than the resting quantity")
        self._store(exchange, price, total, side)

    def set_level(self, exchange: str, price: int, quantity: int, side: str) -> None:
        """Replace the total at one price with quantity.

        Raise ValueError, and change nothing, for an invalid argument or a
        negative quantity.
        """
        _validate(exchange, price, side)
        if not _is_int(quantity) or quantity < 0:
            raise ValueError("quantity must be an integer of at least 0")
        if quantity == 0:
            return
        self._store(exchange, price, quantity, side)

    def get_quantity(self, exchange: str, price: int, side: str) -> int:
        """Return the total at one exchange, side and price, or 0 if none."""
        _validate(exchange, price, side)
        ladders = self._exchanges.get(exchange)
        return ladders[side].quantity(price) if ladders else 0

    def get_exchange_bbo(self, exchange_id: str) -> Quote:
        """Return (best_bid, best_ask) for one exchange, with None for an empty side."""
        _validate_exchange(exchange_id)
        ladders = self._exchanges.get(exchange_id)
        if ladders is None:
            return (None, None)
        return (ladders[BID].best(), ladders[ASK].best())

    def get_nbbo(self) -> Quote:
        """Return (best_bid, best_ask) over all exchanges, with None for an empty side."""
        return (self._market[BID].best(), self._market[ASK].best())

    @staticmethod
    def _new_ladders() -> Dict[str, PriceLadder]:
        return {BID: PriceLadder(BID), ASK: PriceLadder(ASK)}

    def _store(self, exchange: str, price: int, total: int, side: str) -> None:
        """Write a new exchange total and carry the change into the market ladder."""
        if exchange not in self._exchanges:
            self._exchanges[exchange] = self._new_ladders()
        ladder = self._exchanges[exchange][side]
        market = self._market[side]
        previous = ladder.quantity(price)
        ladder.set(price, total)
        if total == 0:
            market.set(price, 0)
        else:
            market.set(price, market.quantity(price) + total - previous)
