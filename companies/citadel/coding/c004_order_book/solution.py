"""Limit order book for one symbol: resting book, bounded-price book and matching engine."""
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


# ---------------------------------------------------------------- validation

def _check_order(side: str, price: int, quantity: int, order_id: int) -> None:
    """Raise ValueError for a bad field. type(x) is int also refuses True and False."""
    if side not in (BUY, SELL):
        raise ValueError(f"side must be {BUY!r} or {SELL!r}, not {side!r}")
    if type(price) is not int or price <= 0:
        raise ValueError(f"price must be a positive integer number of ticks, not {price!r}")
    if type(quantity) is not int or quantity <= 0:
        raise ValueError(f"quantity must be a positive integer, not {quantity!r}")
    if type(order_id) is not int or order_id < 0:
        raise ValueError(f"order_id must be a non-negative integer, not {order_id!r}")


# ------------------------------------------------------------------- storage

class _Level:
    """All resting orders at one price, oldest first, with a running total."""

    __slots__ = ("orders", "volume")

    def __init__(self) -> None:
        # OrderedDict, not dict: reading the first key of a plain dict gets slow
        # after many deletions at the front, because it steps over the holes.
        self.orders: OrderedDict[int, int] = OrderedDict()  # order_id -> open quantity
        self.volume = 0

    def append(self, order_id: int, quantity: int) -> None:
        self.orders[order_id] = quantity
        self.volume += quantity

    def reduce(self, order_id: int, quantity: int) -> bool:
        """Take quantity off one order. Return True when that order is now gone."""
        left = self.orders[order_id] - quantity
        self.volume -= quantity
        if left:
            self.orders[order_id] = left  # same key, so the queue position is kept
            return False
        del self.orders[order_id]
        return True


class _Ladder:
    """One side of the book: price -> level, plus a heap that finds the best price.

    Invariants after every public call:
      1. The heap holds each price at most once, and it holds every live price.
      2. The price on top of the heap is live, so best() only has to look at it.
      3. The heap has at most 2 * (live levels) + 8 entries.
    """

    def __init__(self, sign: int) -> None:
        self._sign = sign  # -1 for bids, so that the highest bid has the smallest key
        self.levels: dict[int, _Level] = {}
        self._heap: list[int] = []
        self._in_heap: set[int] = set()

    def best(self) -> int | None:
        return self._sign * self._heap[0] if self._heap else None

    def best_volume(self) -> int:
        return self.levels[self._sign * self._heap[0]].volume if self._heap else 0

    def add(self, price: int, order_id: int, quantity: int) -> None:
        level = self.levels.get(price)
        if level is None:
            level = self.levels[price] = _Level()
            key = self._sign * price
            if key not in self._in_heap:  # a dead entry for this price becomes live again
                self._in_heap.add(key)
                heapq.heappush(self._heap, key)
        level.append(order_id, quantity)

    def reduce(self, price: int, order_id: int, quantity: int) -> bool:
        level = self.levels[price]
        gone = level.reduce(order_id, quantity)
        if not level.orders:
            del self.levels[price]
            self._clean()
        return gone

    def _clean(self) -> None:
        """Restore invariants 2 and 3 after a level disappeared."""
        heap = self._heap
        while heap and self._sign * heap[0] not in self.levels:
            self._in_heap.discard(heapq.heappop(heap))
        if len(heap) > 2 * len(self.levels) + 8:
            self._heap = [self._sign * price for price in self.levels]
            heapq.heapify(self._heap)
            self._in_heap = set(self._heap)


# -------------------------------------------------------------- base problem

class OrderBook:
    """Base problem: a book that stores resting orders and never trades them."""

    def __init__(self) -> None:
        self._sides = {BUY: _Ladder(-1), SELL: _Ladder(+1)}
        self._where: dict[int, tuple[str, int]] = {}  # order_id -> (side, price)

    def add_order(self, side: str, price: int, quantity: int, order_id: int) -> None:
        """Rest a limit order. Raise ValueError for a bad field or an id that is resting now."""
        _check_order(side, price, quantity, order_id)
        if order_id in self._where:
            raise ValueError(f"order {order_id} is already in the book")
        self._sides[side].add(price, order_id, quantity)
        self._where[order_id] = (side, price)

    def cancel_order(self, order_id: int) -> bool:
        """Return True if the order was resting and is now removed, or False if it was not resting."""
        # type(x) is int keeps True and 1.0 from canceling order 1.
        if type(order_id) is not int or order_id not in self._where:
            return False
        side, price = self._where[order_id]
        self._fill(order_id, self._sides[side].levels[price].orders[order_id])
        return True

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None when there are no buy orders."""
        return self._sides[BUY].best()

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None when there are no sell orders."""
        return self._sides[SELL].best()

    def top_of_book_volume(self) -> tuple[int, int]:
        """Return (total quantity at the best bid, total quantity at the best ask), with 0 for an empty side."""
        return self._sides[BUY].best_volume(), self._sides[SELL].best_volume()

    def _fill(self, order_id: int, quantity: int) -> None:
        """Take quantity off a resting order and forget the order when nothing is left."""
        side, price = self._where[order_id]
        if self._sides[side].reduce(price, order_id, quantity):
            del self._where[order_id]


# ------------------------------------------------- variant: known price range

class BoundedOrderBook:
    """Variant 1: the same resting book when every price lies in [min_price, max_price]."""

    def __init__(self, min_price: int, max_price: int) -> None:
        """Raise ValueError unless 0 < min_price <= max_price and both are integers."""
        if type(min_price) is not int or type(max_price) is not int or not 0 < min_price <= max_price:
            raise ValueError("need integers with 0 < min_price <= max_price")
        self._low = min_price
        width = max_price - min_price + 1
        self._slots: dict[str, list[_Level | None]] = {BUY: [None] * width, SELL: [None] * width}
        self._best: dict[str, int | None] = {BUY: None, SELL: None}  # slot index
        self._live = {BUY: 0, SELL: 0}  # number of non-empty slots
        self._where: dict[int, tuple[str, int]] = {}  # order_id -> (side, slot index)

    def add_order(self, side: str, price: int, quantity: int, order_id: int) -> None:
        """Rest a limit order. Raise ValueError for a bad field, a price out of range or an id that is resting now."""
        _check_order(side, price, quantity, order_id)
        slots, slot = self._slots[side], price - self._low
        if not 0 <= slot < len(slots):  # a negative index would silently hit the wrong end
            raise ValueError(f"price {price} is outside the range of this book")
        if order_id in self._where:
            raise ValueError(f"order {order_id} is already in the book")
        level = slots[slot]
        if level is None:
            level = slots[slot] = _Level()
            self._live[side] += 1
            best = self._best[side]
            if best is None or (slot > best if side == BUY else slot < best):
                self._best[side] = slot
        level.append(order_id, quantity)
        self._where[order_id] = (side, slot)

    def cancel_order(self, order_id: int) -> bool:
        """Return True if the order was resting and is now removed, or False if it was not resting."""
        # type(x) is int keeps True and 1.0 from canceling order 1.
        if type(order_id) is not int or order_id not in self._where:
            return False
        side, slot = self._where.pop(order_id)
        slots = self._slots[side]
        level = slots[slot]
        assert level is not None
        level.reduce(order_id, level.orders[order_id])
        if not level.orders:
            slots[slot] = None
            self._live[side] -= 1
            if self._live[side] == 0:
                self._best[side] = None
            elif slot == self._best[side]:
                step = -1 if side == BUY else 1  # walk away from the touch to the next live slot
                while slots[slot] is None:
                    slot += step
                self._best[side] = slot
        return True

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None when there are no buy orders."""
        return self._price(BUY)

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None when there are no sell orders."""
        return self._price(SELL)

    def top_of_book_volume(self) -> tuple[int, int]:
        """Return (total quantity at the best bid, total quantity at the best ask), with 0 for an empty side."""
        return self._volume(BUY), self._volume(SELL)

    def _price(self, side: str) -> int | None:
        slot = self._best[side]
        return None if slot is None else slot + self._low

    def _volume(self, side: str) -> int:
        slot = self._best[side]
        level = None if slot is None else self._slots[side][slot]
        return 0 if level is None else level.volume


# ------------------------- variant: matching, with FIFO, pro-rata and hybrid

def _allocate(level: _Level, incoming: int, fifo_percent: int) -> list[tuple[int, int]]:
    """Split an incoming quantity over one level. Return (order_id, quantity) pairs, oldest first."""
    total = min(incoming, level.volume)
    fifo_part = total * fifo_percent // 100
    take: dict[int, int] = {}

    left = fifo_part
    for order_id, open_qty in level.orders.items():  # stage 1: oldest orders first
        if left == 0:
            break
        take[order_id] = min(open_qty, left)
        left -= take[order_id]
    if fifo_part == total:
        return list(take.items())  # pure FIFO touches only the orders that it fills

    rest = total - fifo_part  # stage 2: in proportion to what is still open
    open_volume = level.volume - fifo_part
    left = rest
    for order_id, open_qty in level.orders.items():
        done = take.get(order_id, 0)
        share = rest * (open_qty - done) // open_volume
        take[order_id] = done + share
        left -= share
    for order_id, open_qty in level.orders.items():  # stage 3: rounding lots, oldest first
        if left == 0:
            break
        extra = min(open_qty - take[order_id], left)
        take[order_id] += extra
        left -= extra
    return [(order_id, qty) for order_id, qty in take.items() if qty]


class MatchingEngine:
    """Variant 2: a book that trades an incoming order before it rests what is left."""

    def __init__(self, fifo_percent: int = 100) -> None:
        """Raise ValueError unless fifo_percent is an integer from 0 to 100."""
        if type(fifo_percent) is not int or not 0 <= fifo_percent <= 100:
            raise ValueError("fifo_percent must be an integer from 0 to 100")
        self._fifo_percent = fifo_percent
        self._book = OrderBook()

    def add_order(self, side: str, price: int, quantity: int, order_id: int) -> list[Trade]:
        """Return the trades that this order causes, best price first and oldest maker first within a price."""
        # Check everything first, so that a refused order leaves the book untouched.
        _check_order(side, price, quantity, order_id)
        book = self._book
        if order_id in book._where:
            raise ValueError(f"order {order_id} is already in the book")
        opposite = book._sides[SELL if side == BUY else BUY]
        trades: list[Trade] = []
        while quantity:
            best = opposite.best()
            if best is None or (best > price if side == BUY else best < price):
                break
            for maker_id, traded in _allocate(opposite.levels[best], quantity, self._fifo_percent):
                book._fill(maker_id, traded)
                trades.append(Trade(maker_id, order_id, best, traded))
                quantity -= traded
        if quantity:
            book.add_order(side, price, quantity, order_id)
        return trades

    def cancel_order(self, order_id: int) -> bool:
        """Return True if the order was resting and is now removed, or False if it was not resting."""
        return self._book.cancel_order(order_id)

    def best_bid(self) -> int | None:
        """Return the highest resting buy price, or None when there are no buy orders."""
        return self._book.best_bid()

    def best_ask(self) -> int | None:
        """Return the lowest resting sell price, or None when there are no sell orders."""
        return self._book.best_ask()

    def top_of_book_volume(self) -> tuple[int, int]:
        """Return (total quantity at the best bid, total quantity at the best ask), with 0 for an empty side."""
        return self._book.top_of_book_volume()
