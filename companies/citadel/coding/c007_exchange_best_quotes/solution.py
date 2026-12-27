"""Best bid and ask for one stock, per exchange and across all exchanges.

Prices are positive integers in cents. Quantities are integers.
"""

from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Optional, Tuple

_BID = "bid"
_ASK = "ask"

Order = Tuple[str, int, int, str]
Quote = Tuple[Optional[int], Optional[int]]


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_exchange(exchange: object) -> None:
    if not isinstance(exchange, str) or not exchange:
        raise ValueError("exchange must be a non-empty string")


def _check_level(exchange: object, price: object, side: object) -> None:
    _check_exchange(exchange)
    if not _is_int(price) or price <= 0:
        raise ValueError("price must be a positive integer number of cents")
    if not isinstance(side, str) or side not in (_BID, _ASK):
        raise ValueError("side must be 'bid' or 'ask'")


class _Ladder:
    """All price levels of one side, with the best price ready to read.

    levels maps each live price to its positive total quantity.
    heap holds signed prices so that the best price is the smallest entry.
    It can also hold prices that are no longer live.

    Invariant after every change: each live price is in the heap, and the
    first heap entry is live. So best() only has to look at the first entry.
    """

    # Rebuilding very small heaps is not worth the work.
    _SLACK = 16

    def __init__(self, side: str) -> None:
        # Python's heap returns the minimum. Negated bids make the highest
        # bid come first.
        self._sign = -1 if side == _BID else 1
        self.levels: Dict[int, int] = {}
        self._heap: List[int] = []

    def change(self, price: int, delta: int) -> None:
        """Add delta to one level. The caller ensures the total stays >= 0."""
        old = self.levels.get(price, 0)
        new = old + delta
        if new == 0:
            self.levels.pop(price, None)
            self._drop_dead_prices()
            self._shrink_if_mostly_dead()
        else:
            self.levels[price] = new
            if old == 0:  # The level has just become live.
                heapq.heappush(self._heap, self._sign * price)

    def best(self) -> Optional[int]:
        return self._sign * self._heap[0] if self._heap else None

    def _drop_dead_prices(self) -> None:
        while self._heap and self._sign * self._heap[0] not in self.levels:
            heapq.heappop(self._heap)

    def _shrink_if_mostly_dead(self) -> None:
        # A price far from the best can appear and vanish many times. Without
        # this step its old entries would pile up in the heap. Only a removal
        # creates dead entries, so this check runs after each removal.
        if len(self._heap) > 2 * len(self.levels) + self._SLACK:
            self._heap = [self._sign * price for price in self.levels]
            heapq.heapify(self._heap)


class MultiExchangeBook:
    """Resting quantity of one stock on many exchanges."""

    def __init__(self, data: Iterable[Order] = ()) -> None:
        """Start from orders (exchange_id, price, quantity, order_type).

        The orders are applied from first to last, each with the same meaning
        as a call to add. Raise ValueError when an order is invalid.
        """
        self._exchanges: Dict[str, Dict[str, _Ladder]] = {}
        # The whole market is one more pair of ladders. Its quantity at a
        # price is the sum over the exchanges, so a price leaves it exactly
        # when the last exchange leaves that price.
        self._market = {_BID: _Ladder(_BID), _ASK: _Ladder(_ASK)}
        for order in data:
            try:
                exchange, price, quantity, side = order
            except TypeError as error:
                raise ValueError("an order must have four fields") from error
            self.add(exchange, price, quantity, side)

    def add(self, exchange: str, price: int, quantity: int, side: str) -> None:
        """Change the total at one exchange, side and price by quantity.

        A negative quantity takes shares away. Raise ValueError, and change
        nothing, for an invalid argument or when the total would fall below 0.
        """
        _check_level(exchange, price, side)
        if not _is_int(quantity):
            raise ValueError("quantity must be an integer")
        if self.get_quantity(exchange, price, side) + quantity < 0:
            raise ValueError("cannot remove more than the resting quantity")
        self._apply(exchange, price, quantity, side)

    def set_level(self, exchange: str, price: int, quantity: int, side: str) -> None:
        """Replace the total at one exchange, side and price with quantity.

        A quantity of 0 removes the price. Raise ValueError, and change
        nothing, for an invalid argument or a negative quantity.
        """
        _check_level(exchange, price, side)
        if not _is_int(quantity) or quantity < 0:
            raise ValueError("quantity must be an integer of at least 0")
        old = self.get_quantity(exchange, price, side)
        self._apply(exchange, price, quantity - old, side)

    def get_quantity(self, exchange: str, price: int, side: str) -> int:
        """Return the total at one exchange, side and price, or 0 if none.

        Raise ValueError for an invalid argument.
        """
        _check_level(exchange, price, side)
        ladders = self._exchanges.get(exchange)
        return ladders[side].levels.get(price, 0) if ladders else 0

    def get_exchange_bbo(self, exchange_id: str) -> Quote:
        """Return (best_bid, best_ask) for one exchange.

        A side with no quote is None. An exchange that has not been seen gives
        (None, None). Raise ValueError when the id is not a non-empty string.
        """
        _check_exchange(exchange_id)
        ladders = self._exchanges.get(exchange_id)
        if ladders is None:
            return (None, None)
        return (ladders[_BID].best(), ladders[_ASK].best())

    def get_nbbo(self) -> Quote:
        """Return (best_bid, best_ask) over all exchanges.

        A side with no quote on any exchange is None.
        """
        return (self._market[_BID].best(), self._market[_ASK].best())

    def _apply(self, exchange: str, price: int, delta: int, side: str) -> None:
        """Send one checked change to the exchange and to the whole market."""
        if delta == 0:
            return
        if exchange not in self._exchanges:
            self._exchanges[exchange] = {_BID: _Ladder(_BID), _ASK: _Ladder(_ASK)}
        self._exchanges[exchange][side].change(price, delta)
        self._market[side].change(price, delta)
