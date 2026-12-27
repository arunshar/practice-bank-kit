"""a122: revenue from renting virtual machines at a price that follows the stock."""

import heapq
from typing import List, Optional, Sequence, Tuple

MAX_SMALL_STOCK = 10 ** 6


def _check_count(value: object, name: str, smallest: int = 0) -> None:
    """Reject anything that is not a plain int of at least `smallest`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}")


def _check_input(stock: Sequence[int], customers: int) -> None:
    for units in stock:
        _check_count(units, "each stock value")
    _check_count(customers, "customers")


def rental_revenue(stock: Sequence[int], customers: int) -> int:
    """Return the total revenue after `customers` people arrive one at a time.

    Each person rents one unit of the type with the most units left. They pay
    the largest stock plus the smallest stock among types that still have units,
    both read before the unit leaves. A person who finds no units pays nothing.
    The input is not changed. Bad input raises ValueError.
    """
    _check_input(stock, customers)
    heap = [-units for units in stock if units > 0]  # negated: heapq is a min-heap
    if not heap:
        return 0
    heapq.heapify(heap)
    floor = -max(heap)  # the smallest stock that is still positive
    total = 0
    for _ in range(customers):
        if not heap:
            break
        top = -heap[0]
        total += top + floor
        if top > 1:
            heapq.heapreplace(heap, -(top - 1))
            floor = min(floor, top - 1)
        else:
            # The largest stock is 1, so every type left also has 1 unit.
            # The floor stays 1 until the heap is empty.
            heapq.heappop(heap)
    return total


def rental_revenue_empty_counts(stock: Sequence[int], customers: int) -> int:
    """Return the revenue when a type with zero units counts as the smallest stock.

    Everything else follows `rental_revenue`. The smallest stock is 0 as soon as
    one type is sold out, and also when one type starts with zero units.
    """
    _check_input(stock, customers)
    if not stock:
        return 0
    heap = [-units for units in stock]
    heapq.heapify(heap)
    floor = -max(heap)
    total = 0
    for _ in range(customers):
        top = -heap[0]
        if top == 0:
            break
        total += top + floor
        heapq.heapreplace(heap, -(top - 1))
        floor = min(floor, top - 1)
    return total


def rental_schedule(stock: Sequence[int], customers: int) -> List[Tuple[int, int]]:
    """Return one pair (type index, price) for each person who gets a unit.

    The rules follow `rental_revenue`. When several types share the largest
    stock, the person takes the one with the lowest index.
    """
    _check_input(stock, customers)
    heap = [(-units, index) for index, units in enumerate(stock) if units > 0]
    heapq.heapify(heap)
    floor = min((units for units in stock if units > 0), default=0)
    schedule: List[Tuple[int, int]] = []
    for _ in range(customers):
        if not heap:
            break
        negative, index = heap[0]
        top = -negative
        schedule.append((index, top + floor))
        if top > 1:
            heapq.heapreplace(heap, (-(top - 1), index))
            floor = min(floor, top - 1)
        else:
            heapq.heappop(heap)
    return schedule


def _run_sum(high: int, length: int) -> int:
    """Sum of `length` consecutive integers that end at `high`."""
    return length * (2 * high - length + 1) // 2


def rental_revenue_bulk(stock: Sequence[int], customers: int) -> int:
    """Return the same total as `rental_revenue`.

    Stock values and `customers` may be as large as 10**18.
    """
    _check_input(stock, customers)
    levels = sorted((units for units in stock if units > 0), reverse=True)
    if not levels:
        return 0
    kinds = len(levels)
    floor = levels[-1]
    left = customers
    total = 0

    # Phase 1: the largest stock is above the floor, so the floor cannot move.
    # The first `width` types sit together at `high` and drop to the next value.
    for width in range(1, kinds):
        high, low = levels[width - 1], levels[width]
        full = min(high - low, left // width)
        total += width * (full * floor + _run_sum(high, full))
        left -= width * full
        if full < high - low:
            # Fewer than `width` people remain, all at the same price.
            return total + left * (high - full + floor)

    # Phase 2: every type has `floor` units. At a level v of 2 or more the first
    # person pays v + v, and the other kinds - 1 people pay v + (v - 1).
    full = min(floor - 1, left // kinds)
    total += kinds * (2 * _run_sum(floor, full) - full) + full
    left -= kinds * full
    level = floor - full
    if level > 1:
        return total + (left * (2 * level - 1) + 1 if left else 0)

    # Phase 3: every type has one unit, and each of them rents for 1 + 1.
    return total + 2 * min(left, kinds)


def rental_revenue_small_stock(stock: Sequence[int], customers: int) -> int:
    """Return the same total as `rental_revenue`.

    Each stock value is at most `MAX_SMALL_STOCK`, and `customers` may be as
    large as 10**18. A larger stock value raises ValueError.
    """
    _check_input(stock, customers)
    if any(units > MAX_SMALL_STOCK for units in stock):
        raise ValueError(f"each stock value must be at most {MAX_SMALL_STOCK}")
    positive = [units for units in stock if units > 0]
    if not positive:
        return 0
    lowest, highest = min(positive), max(positive)
    count = [0] * (highest + 1)  # count[v] is the number of types that start at v
    for units in positive:
        count[units] += 1

    total = 0
    left = customers
    at_level = 0  # types that hold exactly `level` units when the walk gets there
    for level in range(highest, 0, -1):
        if not left:
            break
        at_level += count[level]
        take = min(at_level, left)
        left -= take
        if level > lowest:
            total += take * (level + lowest)
        elif level == 1:
            total += 2 * take
        else:
            # Every type holds `level` units. The first of these people pays
            # level + level, and each later one pays level + (level - 1).
            total += take * (2 * level - 1) + 1
    return total


class RentalDesk:
    """Serve people one at a time while units may also be added.

    `revenue` holds the total paid so far.
    """

    def __init__(self, stock: Sequence[int]) -> None:
        """Start with `stock[i]` units of type i."""
        _check_input(stock, 0)
        self._stock = list(stock)
        self._largest = [(-u, i) for i, u in enumerate(stock) if u > 0]
        self._smallest = [(u, i) for i, u in enumerate(stock) if u > 0]
        heapq.heapify(self._largest)
        heapq.heapify(self._smallest)
        self.revenue = 0

    def _record(self, index: int) -> None:
        units = self._stock[index]
        if units > 0:
            heapq.heappush(self._largest, (-units, index))
            heapq.heappush(self._smallest, (units, index))

    def rent(self) -> Optional[Tuple[int, int]]:
        """Rent one unit and return (type index, price), or None if none is left.

        The type and the price follow `rental_schedule`.
        """
        # An entry is stale when it disagrees with the current stock.
        while self._largest and -self._largest[0][0] != self._stock[self._largest[0][1]]:
            heapq.heappop(self._largest)
        while self._smallest and self._smallest[0][0] != self._stock[self._smallest[0][1]]:
            heapq.heappop(self._smallest)
        if not self._largest:
            return None
        negative, index = self._largest[0]
        price = -negative + self._smallest[0][0]
        self._stock[index] -= 1
        self._record(index)
        self.revenue += price
        return index, price

    def restock(self, index: int, units: int) -> None:
        """Add `units` (at least 1) to type `index`. Bad input raises ValueError."""
        _check_count(index, "index")
        if index >= len(self._stock):
            raise ValueError("index is out of range")
        _check_count(units, "units", smallest=1)
        self._stock[index] += units
        self._record(index)
