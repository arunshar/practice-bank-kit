"""Matching engine for buy and sell orders of one product."""
from __future__ import annotations

import heapq
from typing import Iterable, NamedTuple

BUY = "BUY"
SELL = "SELL"
MAX_VALUE = 10**9  # largest legal price and largest legal quantity


class Trade(NamedTuple):
    """One trade: the two order numbers, the price of the resting order and the quantity."""

    buy_id: int
    sell_id: int
    price: int
    quantity: int


def _check(side: str, price: int, quantity: int) -> None:
    """Raise ValueError for a bad field. type(x) is int also refuses True and False."""
    if side not in (BUY, SELL):
        raise ValueError(f"side must be BUY or SELL, not {side!r}")
    for name, value in (("price", price), ("quantity", quantity)):
        if type(value) is not int or not 1 <= value <= MAX_VALUE:
            raise ValueError(f"{name} must be an integer from 1 to {MAX_VALUE}, not {value!r}")


class _Order:
    """A resting order. Only `quantity` changes after creation."""

    __slots__ = ("side", "price", "quantity")

    def __init__(self, side: str, price: int, quantity: int) -> None:
        self.side, self.price, self.quantity = side, price, quantity


class MatchingEngine:
    """Accept orders one at a time, trade them and keep what is left."""

    # Implementation notes. Each side has a heap of (key, order_id). The key is the
    # price for sells and minus the price for buys, so the top is the best price and
    # then the oldest order. A canceled order stays in its heap until it reaches the
    # top or the heap is rebuilt. It is dead once it is no longer in `_resting`.
    # A heap can become mostly dead after a cancel or after fills remove live
    # orders, so both paths call `_compact`.

    def __init__(self) -> None:
        """Start with no orders."""
        self._resting: dict[int, _Order] = {}
        self._heaps: dict[str, list[tuple[int, int]]] = {BUY: [], SELL: []}
        self._live = {BUY: 0, SELL: 0}  # resting orders per side
        self._last_id = 0

    @property
    def last_order_id(self) -> int:
        """Return the number of the latest accepted order, or 0 before the first one."""
        return self._last_id

    def submit(self, side: str, price: int, quantity: int) -> list[Trade]:
        """Trade a new order, rest what is left, and return its trades in order."""
        _check(side, price, quantity)
        order_id, trades, left = self._trade(side, price, quantity)
        if left:
            self._resting[order_id] = _Order(side, price, left)
            self._live[side] += 1
            key = -price if side == BUY else price
            heapq.heappush(self._heaps[side], (key, order_id))
        return trades

    def submit_immediate(self, side: str, price: int, quantity: int) -> list[Trade]:
        """Trade a new order within its price, drop what is left, and return its trades."""
        _check(side, price, quantity)
        return self._trade(side, price, quantity)[1]

    def submit_market(self, side: str, quantity: int) -> list[Trade]:
        """Trade a new order at any price, drop what is left, and return its trades."""
        # The most generous legal limit for a buy is the top price, and for a sell it is 1.
        return self.submit_immediate(side, MAX_VALUE if side == BUY else 1, quantity)

    def cancel(self, order_id: int) -> bool:
        """Return True if the order was resting and is now removed, or False if it was not resting."""
        if type(order_id) is not int or order_id not in self._resting:
            return False  # the type test keeps True and 1.0 from canceling order 1
        side = self._resting[order_id].side
        self._remove(order_id)
        self._compact(side)
        return True

    def open_quantity(self, order_id: int) -> int:
        """Return the quantity of this order that is still resting, or 0."""
        if type(order_id) is not int or order_id not in self._resting:
            return 0
        return self._resting[order_id].quantity

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None when no buy order rests."""
        best = self._best(BUY)
        return None if best is None else self._resting[best].price

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None when no sell order rests."""
        best = self._best(SELL)
        return None if best is None else self._resting[best].price

    # ------------------------------------------------------------- internals

    def _best(self, side: str) -> int | None:
        """Drop dead entries from the top, then return the best resting order number."""
        heap = self._heaps[side]
        while heap and heap[0][1] not in self._resting:
            heapq.heappop(heap)
        return heap[0][1] if heap else None

    def _compact(self, side: str) -> None:
        """Rebuild one heap when most of its entries are dead."""
        if len(self._heaps[side]) > 2 * self._live[side] + 8:
            heap = [entry for entry in self._heaps[side] if entry[1] in self._resting]
            heapq.heapify(heap)
            self._heaps[side] = heap

    def _remove(self, order_id: int) -> None:
        self._live[self._resting.pop(order_id).side] -= 1

    def _trade(self, side: str, price: int, quantity: int) -> tuple[int, list[Trade], int]:
        """Number a checked order and match it. Return (order_id, trades, quantity left)."""
        self._last_id += 1
        order_id = self._last_id
        other = SELL if side == BUY else BUY
        trades: list[Trade] = []
        while quantity:
            maker_id = self._best(other)
            if maker_id is None:
                break
            maker = self._resting[maker_id]
            if (maker.price > price) if side == BUY else (maker.price < price):
                break  # the best price does not qualify, so no other price does
            traded = min(quantity, maker.quantity)
            buy_id, sell_id = (order_id, maker_id) if side == BUY else (maker_id, order_id)
            trades.append(Trade(buy_id, sell_id, maker.price, traded))
            quantity -= traded
            maker.quantity -= traded
            if not maker.quantity:
                self._remove(maker_id)
                heapq.heappop(self._heaps[other])  # _best left this order on top
        self._compact(other)
        return order_id, trades, quantity


def match_orders(orders: Iterable[tuple[str, int, int]]) -> list[Trade]:
    """Feed (side, price, quantity) orders to a new engine and return every trade in order."""
    engine = MatchingEngine()
    trades: list[Trade] = []
    for side, price, quantity in orders:
        trades.extend(engine.submit(side, price, quantity))
    return trades


def _number(token: str) -> int:
    """Read a plain non-negative integer made of ASCII digits."""
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"not a plain non-negative integer: {token!r}")
    return int(token)


def solve(text: str) -> str:
    """Read the input text and return one line per trade, or NO TRADES."""
    rows = [line.split() for line in text.split("\n") if line.strip()]
    if not rows or len(rows[0]) != 1:
        raise ValueError("the first line must hold the number of orders")
    if _number(rows[0][0]) != len(rows) - 1:
        raise ValueError("the number of order lines does not match the first line")
    orders = []
    for row in rows[1:]:
        if len(row) != 3:
            raise ValueError(f"an order line needs SIDE price qty, not {row!r}")
        orders.append((row[0], _number(row[1]), _number(row[2])))
    lines = [" ".join(map(str, trade)) for trade in match_orders(orders)]
    return "\n".join(lines) if lines else "NO TRADES"
