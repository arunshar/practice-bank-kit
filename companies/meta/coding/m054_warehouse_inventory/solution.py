"""Warehouse inventory in four levels, with two removal orders."""
# Three facts are kept apart, because they change at different moments:
# 1. the live quantity of an item in one warehouse,
# 2. the total movement of an item, which never goes down,
# 3. the lots, which remember the expiry of each group of units.
from __future__ import annotations

import heapq

DEFAULT_WAREHOUSE = "main"

_NEVER = float("inf")  # sorts after every real expiry time
# One group of units on the move: (expiry, arrival number, quantity).
_Lot = tuple[float, int, int]


def _check_int(name: str, value: int, minimum: int | None = None) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value!r}")


def _check_name(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


class _ExpiryShelf:
    """One item in one warehouse. The earliest expiry leaves first.

    Units with the same expiry are interchangeable, so they share one lot.
    Invariant: the heap holds each key of `_lots` exactly once.
    """

    def __init__(self) -> None:
        self.total = 0
        self._lots: dict[float, int] = {}  # expiry -> quantity
        self._heap: list[float] = []

    def put(self, lot: _Lot) -> None:
        expiry, _, quantity = lot
        if expiry not in self._lots:
            self._lots[expiry] = 0
            heapq.heappush(self._heap, expiry)
        self._lots[expiry] += quantity
        self.total += quantity

    def drop_expired(self, now: int) -> None:
        # A lot is already expired at its own expiry time, hence <=.
        while self._heap and self._heap[0] <= now:
            self.total -= self._lots.pop(heapq.heappop(self._heap))

    def take(self, quantity: int) -> list[_Lot]:
        """Remove exactly quantity units. The caller has checked the total."""
        taken: list[_Lot] = []
        self.total -= quantity
        while quantity:
            expiry = self._heap[0]
            part = min(quantity, self._lots[expiry])
            taken.append((expiry, 0, part))
            quantity -= part
            self._lots[expiry] -= part
            if not self._lots[expiry]:
                del self._lots[expiry]
                heapq.heappop(self._heap)
        return taken

    def lots(self) -> list[tuple[float, int]]:
        return sorted(self._lots.items())


class _ArrivalShelf:
    """One item in one warehouse. The oldest arrival leaves first.

    Removal order and expiry order differ here, so each order has its own heap.
    A lot that is gone from `_lots` is skipped when a heap still names it.
    """

    def __init__(self) -> None:
        self.total = 0
        self._lots: dict[int, list] = {}  # arrival -> [expiry, quantity]
        self._by_arrival: list[int] = []
        self._by_expiry: list[tuple[float, int]] = []

    def put(self, lot: _Lot) -> None:
        expiry, arrival, quantity = lot
        if arrival not in self._lots:
            self._lots[arrival] = [expiry, 0]
            heapq.heappush(self._by_arrival, arrival)
            if expiry != _NEVER:
                heapq.heappush(self._by_expiry, (expiry, arrival))
        self._lots[arrival][1] += quantity
        self.total += quantity

    def drop_expired(self, now: int) -> None:
        while self._by_expiry and self._by_expiry[0][0] <= now:
            _, arrival = heapq.heappop(self._by_expiry)
            lot = self._lots.pop(arrival, None)
            if lot is not None:
                self.total -= lot[1]

    def take(self, quantity: int) -> list[_Lot]:
        """Remove exactly quantity units. The caller has checked the total."""
        taken: list[_Lot] = []
        self.total -= quantity
        while quantity:
            arrival = self._by_arrival[0]
            lot = self._lots.get(arrival)
            if lot is None:  # it expired, or it left earlier
                heapq.heappop(self._by_arrival)
                continue
            part = min(quantity, lot[1])
            taken.append((lot[0], arrival, part))
            quantity -= part
            lot[1] -= part
            if not lot[1]:
                del self._lots[arrival]
                heapq.heappop(self._by_arrival)
        return taken

    def lots(self) -> list[tuple[float, int]]:
        return [(expiry, quantity) for _, (expiry, quantity) in sorted(self._lots.items())]


class Inventory:
    """Stock of many items in many warehouses, with batches that can expire.

    With by_arrival=False, the units that expire first leave first, and units without
    an expiry leave last. With by_arrival=True, the units that were added first leave first.
    Expired units never leave through a removal or a transfer, because they no longer count.
    """

    def __init__(self, by_arrival: bool = False) -> None:
        self._shelf_type = _ArrivalShelf if by_arrival else _ExpiryShelf
        self._shelves: dict[tuple[str, str], _ExpiryShelf | _ArrivalShelf] = {}
        self._movement: dict[str, int] = {}
        self._now = 0
        self._arrivals = 0

    # ------------------------------------------------------------ helpers
    def _live_shelf(self, item: str, warehouse: str):
        """Return the shelf without expired lots, or None if nothing was ever stored there."""
        _check_name("item", item)
        _check_name("warehouse", warehouse)
        shelf = self._shelves.get((warehouse, item))
        if shelf is not None:
            shelf.drop_expired(self._now)
        return shelf

    def _open_shelf(self, item: str, warehouse: str):
        """Return the live shelf, and create it when it is missing."""
        shelf = self._live_shelf(item, warehouse)
        if shelf is None:
            shelf = self._shelves[(warehouse, item)] = self._shelf_type()
        return shelf

    def _add(self, item: str, quantity: int, expiry: float, warehouse: str) -> int:
        shelf = self._open_shelf(item, warehouse)
        self._arrivals += 1
        shelf.put((expiry, self._arrivals, quantity))
        self._movement[item] = self._movement.get(item, 0) + quantity
        return shelf.total

    # ------------------------------------------------------------ level 1
    def add_stock(self, item: str, quantity: int, warehouse: str = DEFAULT_WAREHOUSE) -> int:
        """Add units that never expire. Return the new live quantity of the item in the warehouse."""
        _check_int("quantity", quantity, 1)
        return self._add(item, quantity, _NEVER, warehouse)

    def remove_stock(
        self, item: str, quantity: int, warehouse: str = DEFAULT_WAREHOUSE
    ) -> int | None:
        """Remove units and return the new live quantity.

        Return None and change nothing if the warehouse has too few live units.
        """
        _check_int("quantity", quantity, 1)
        shelf = self._live_shelf(item, warehouse)
        if shelf is None or shelf.total < quantity:
            return None
        shelf.take(quantity)
        self._movement[item] += quantity
        return shelf.total

    def get_quantity(self, item: str, warehouse: str = DEFAULT_WAREHOUSE) -> int:
        """Return the live quantity of the item in the warehouse, or 0 if either is unknown."""
        shelf = self._live_shelf(item, warehouse)
        return shelf.total if shelf is not None else 0

    # ------------------------------------------------------------ level 2
    def top_items(self, n: int) -> list[tuple[str, int]]:
        """Return up to n pairs (item, total units added plus removed), largest total first.

        Equal totals are ordered by item name, ascending.
        """
        _check_int("n", n, 0)
        return heapq.nsmallest(n, self._movement.items(), key=lambda pair: (-pair[1], pair[0]))

    # ------------------------------------------------------------ level 3
    def set_time(self, now: int) -> None:
        """Set the current time. Raise ValueError if it is earlier than the current time."""
        _check_int("now", now, self._now)
        self._now = now

    def add_stock_with_expiry(
        self, item: str, quantity: int, expires_at: int, warehouse: str = DEFAULT_WAREHOUSE
    ) -> int | None:
        """Add units that count only while the current time is below expires_at.

        Return the new live quantity. Return None and change nothing if they are already expired.
        """
        _check_int("quantity", quantity, 1)
        _check_int("expires_at", expires_at)
        _check_name("item", item)
        _check_name("warehouse", warehouse)
        if expires_at <= self._now:
            return None
        return self._add(item, quantity, expires_at, warehouse)

    def get_batches(
        self, item: str, warehouse: str = DEFAULT_WAREHOUSE
    ) -> list[tuple[int | None, int]]:
        """Return the live batches as pairs (expires_at, quantity), in the order they would leave.

        expires_at is None for units that never expire. With by_arrival=False, units with
        the same expiry form one pair. With by_arrival=True, each addition has its own pair.
        """
        shelf = self._live_shelf(item, warehouse)
        if shelf is None:
            return []
        return [(None if expiry == _NEVER else expiry, q) for expiry, q in shelf.lots()]

    # ------------------------------------------------------------ level 4
    def transfer(self, src_wh: str, dst_wh: str, item: str, quantity: int) -> bool:
        """Move units between warehouses and return True. Each unit keeps its expiry.

        The units that a removal would take are the ones that move. Return False and change
        nothing if both warehouses are the same or the source has too few live units.
        """
        _check_int("quantity", quantity, 1)
        _check_name("dst_wh", dst_wh)
        source = self._live_shelf(item, src_wh)
        if src_wh == dst_wh or source is None or source.total < quantity:
            return False
        target = self._open_shelf(item, dst_wh)
        for lot in source.take(quantity):
            target.put(lot)
        return True
