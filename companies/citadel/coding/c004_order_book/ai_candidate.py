"""Limit order book for one symbol.

Provides a resting book for any price, a resting book for a known price range, and a
matching engine with FIFO, pro-rata and hybrid allocation. Best prices and top-of-book
volume are O(1) reads, and adds and cancels are O(log P) amortized for P active prices.
"""
from __future__ import annotations

import heapq
from collections import OrderedDict
from typing import NamedTuple

BUY = "buy"
SELL = "sell"


class Trade(NamedTuple):
    """One execution between a resting order (the maker) and an incoming order (the taker)."""

    maker_id: int
    taker_id: int
    price: int
    quantity: int


def _is_int(value: object) -> bool:
    """Return True for a real integer. Booleans do not count."""
    return type(value) is int


def _validate_order(side: str, price: int, quantity: int, order_id: int) -> None:
    """Raise ValueError if any field of a new order is not legal."""
    if side not in (BUY, SELL):
        raise ValueError(f"unknown side: {side!r}")
    if not _is_int(price) or price <= 0:
        raise ValueError(f"price must be a positive integer, got {price!r}")
    if not _is_int(quantity) or quantity <= 0:
        raise ValueError(f"quantity must be a positive integer, got {quantity!r}")
    if not _is_int(order_id) or order_id < 0:
        raise ValueError(f"order_id must be a non-negative integer, got {order_id!r}")


class _PriceLevel:
    """The orders resting at one price, in queue order, with their total quantity."""

    __slots__ = ("orders", "volume")

    def __init__(self) -> None:
        self.orders: OrderedDict[int, int] = OrderedDict()
        self.volume = 0

    def add(self, order_id: int, quantity: int) -> None:
        self.orders[order_id] = quantity
        self.volume += quantity

    def reduce(self, order_id: int, quantity: int) -> None:
        """Take quantity off one order and drop the order when nothing is left."""
        remaining = self.orders.pop(order_id) - quantity
        self.volume -= quantity
        if remaining > 0:
            self.orders[order_id] = remaining


class _BookSide:
    """One side of the book: a map from price to level, and a heap of prices."""

    def __init__(self, side: str) -> None:
        self._sign = -1 if side == BUY else 1
        self.levels: dict[int, _PriceLevel] = {}
        self._heap: list[int] = []
        self._queued: set[int] = set()

    def best_price(self) -> int | None:
        return self._sign * self._heap[0] if self._heap else None

    def best_volume(self) -> int:
        price = self.best_price()
        return 0 if price is None else self.levels[price].volume

    def add(self, price: int, order_id: int, quantity: int) -> None:
        if price not in self.levels:
            self.levels[price] = _PriceLevel()
            key = self._sign * price
            if key not in self._queued:
                self._queued.add(key)
                heapq.heappush(self._heap, key)
        self.levels[price].add(order_id, quantity)

    def reduce(self, price: int, order_id: int, quantity: int) -> None:
        level = self.levels[price]
        level.reduce(order_id, quantity)
        if not level.orders:
            del self.levels[price]
            self._prune()

    def _prune(self) -> None:
        """Drop empty prices from the top, and rebuild the heap when it is mostly empty prices."""
        while self._heap and self._sign * self._heap[0] not in self.levels:
            self._queued.remove(heapq.heappop(self._heap))
        if len(self._heap) > 2 * len(self.levels) + 16:
            self._heap = [self._sign * price for price in self.levels]
            heapq.heapify(self._heap)
            self._queued = set(self._heap)


class OrderBook:
    """A book that stores resting limit orders and never matches them."""

    def __init__(self) -> None:
        self._sides = {BUY: _BookSide(BUY), SELL: _BookSide(SELL)}
        self._index: dict[int, tuple[str, int]] = {}

    def add_order(self, side: str, price: int, quantity: int, order_id: int) -> None:
        """Rest a limit order. Raise ValueError for a bad field or a duplicate id."""
        _validate_order(side, price, quantity, order_id)
        if order_id in self._index:
            raise ValueError(f"duplicate order id: {order_id}")
        self._sides[side].add(price, order_id, quantity)
        self._index[order_id] = (side, price)

    def cancel_order(self, order_id: int) -> bool:
        """Remove a resting order. Return False if no such order is resting."""
        if not _is_int(order_id) or order_id not in self._index:
            return False
        side, price = self._index[order_id]
        level = self._sides[side].levels.get(price)
        if level is None or order_id not in level.orders:
            return False
        self._sides[side].reduce(price, order_id, level.orders[order_id])
        del self._index[order_id]
        return True

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None."""
        return self._sides[BUY].best_price()

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None."""
        return self._sides[SELL].best_price()

    def top_of_book_volume(self) -> tuple[int, int]:
        """Return the total quantity at the best bid and at the best ask."""
        return self._sides[BUY].best_volume(), self._sides[SELL].best_volume()

    def _fill(self, order_id: int, quantity: int) -> None:
        """Apply an execution to a resting order."""
        side, price = self._index[order_id]
        self._sides[side].reduce(price, order_id, quantity)


class BoundedOrderBook:
    """The same resting book for prices in [min_price, max_price], with one slot per tick."""

    def __init__(self, min_price: int, max_price: int) -> None:
        """Raise ValueError unless both are integers with 0 < min_price <= max_price."""
        if not _is_int(min_price) or not _is_int(max_price):
            raise ValueError("min_price and max_price must be integers")
        if not 0 < min_price <= max_price:
            raise ValueError("need 0 < min_price <= max_price")
        self._min = min_price
        self._max = max_price
        size = max_price - min_price + 1
        self._levels: dict[str, list[_PriceLevel | None]] = {BUY: [None] * size, SELL: [None] * size}
        self._active = {BUY: 0, SELL: 0}
        self._best: dict[str, int | None] = {BUY: None, SELL: None}
        self._index: dict[int, tuple[str, int]] = {}

    def add_order(self, side: str, price: int, quantity: int, order_id: int) -> None:
        """Rest a limit order. Raise ValueError for a bad field, a price out of range or a duplicate id."""
        _validate_order(side, price, quantity, order_id)
        if not self._min <= price <= self._max:
            raise ValueError(f"price {price} is outside [{self._min}, {self._max}]")
        if order_id in self._index:
            raise ValueError(f"duplicate order id: {order_id}")
        levels, slot = self._levels[side], price - self._min
        level = levels[slot]
        if level is None:
            level = levels[slot] = _PriceLevel()
            self._active[side] += 1
            best = self._best[side]
            if best is None:
                self._best[side] = slot
            else:
                self._best[side] = max(best, slot) if side == BUY else min(best, slot)
        level.add(order_id, quantity)
        self._index[order_id] = (side, slot)

    def cancel_order(self, order_id: int) -> bool:
        """Remove a resting order. Return False if no such order is resting."""
        if not _is_int(order_id) or order_id not in self._index:
            return False
        side, slot = self._index.pop(order_id)
        levels = self._levels[side]
        level = levels[slot]
        level.reduce(order_id, level.orders[order_id])
        if not level.orders:
            levels[slot] = None
            self._active[side] -= 1
            if slot == self._best[side]:
                self._best[side] = self._next_active(side, slot)
        return True

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None."""
        return self._best_price(BUY)

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None."""
        return self._best_price(SELL)

    def top_of_book_volume(self) -> tuple[int, int]:
        """Return the total quantity at the best bid and at the best ask."""
        return self._best_volume(BUY), self._best_volume(SELL)

    def _next_active(self, side: str, slot: int) -> int | None:
        """Walk away from the touch to the next slot that holds an order."""
        if self._active[side] == 0:
            return None
        step = -1 if side == BUY else 1
        while self._levels[side][slot] is None:
            slot += step
        return slot

    def _best_price(self, side: str) -> int | None:
        slot = self._best[side]
        return None if slot is None else self._min + slot

    def _best_volume(self, side: str) -> int:
        slot = self._best[side]
        return 0 if slot is None else self._levels[side][slot].volume


def _allocate(level: _PriceLevel, incoming: int, fifo_percent: int) -> list[tuple[int, int]]:
    """Split an incoming quantity over one level and return (order_id, quantity) fills in queue order."""
    total = min(incoming, level.volume)
    fifo_lots = total * fifo_percent // 100
    fills: dict[int, int] = {}

    remaining = fifo_lots
    for order_id, open_qty in level.orders.items():
        if remaining == 0:
            break
        fills[order_id] = min(open_qty, remaining)
        remaining -= fills[order_id]
    if fifo_lots == total:
        return list(fills.items())

    pro_rata_lots = total - fifo_lots
    open_volume = level.volume - fifo_lots
    leftover = pro_rata_lots
    for order_id, open_qty in level.orders.items():
        filled = fills.get(order_id, 0)
        share = pro_rata_lots * (open_qty - filled) // open_volume
        fills[order_id] = filled + share
        leftover -= share

    for order_id, open_qty in level.orders.items():
        if leftover == 0:
            break
        if fills[order_id] < open_qty:
            fills[order_id] += 1
            leftover -= 1
    return [(order_id, qty) for order_id, qty in fills.items() if qty > 0]


class MatchingEngine:
    """A book that trades an incoming order against the other side and rests the remainder."""

    def __init__(self, fifo_percent: int = 100) -> None:
        """Raise ValueError unless fifo_percent is an integer from 0 to 100."""
        if not _is_int(fifo_percent) or not 0 <= fifo_percent <= 100:
            raise ValueError("fifo_percent must be an integer from 0 to 100")
        self._fifo_percent = fifo_percent
        self._book = OrderBook()

    def add_order(self, side: str, price: int, quantity: int, order_id: int) -> list[Trade]:
        """Match the order, rest what is left, and return the trades from the best price outward."""
        _validate_order(side, price, quantity, order_id)
        if order_id in self._book._index:
            raise ValueError(f"duplicate order id: {order_id}")
        opposite = self._book._sides[SELL if side == BUY else BUY]
        trades: list[Trade] = []
        while quantity > 0:
            best = opposite.best_price()
            if best is None:
                break
            crosses = best <= price if side == BUY else best >= price
            if not crosses:
                break
            for maker_id, filled in _allocate(opposite.levels[best], quantity, self._fifo_percent):
                self._book._fill(maker_id, filled)
                trades.append(Trade(maker_id, order_id, best, filled))
                quantity -= filled
        if quantity > 0:
            self._book.add_order(side, price, quantity, order_id)
        return trades

    def cancel_order(self, order_id: int) -> bool:
        """Remove a resting order. Return False if no such order is resting."""
        return self._book.cancel_order(order_id)

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None."""
        return self._book.best_bid()

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None."""
        return self._book.best_ask()

    def top_of_book_volume(self) -> tuple[int, int]:
        """Return the total quantity at the best bid and at the best ask."""
        return self._book.top_of_book_volume()
