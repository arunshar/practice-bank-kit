"""Food delivery system: the four levels and the reported variants.

Money is held as whole cents inside the class, so that sums and ties are exact.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from fractions import Fraction
from heapq import nsmallest
from itertools import accumulate
from typing import Iterable, Mapping, Sequence

MAX_ROUTE_ITEMS = 15
"""The largest number of different items that one route request may name."""


def _cents(amount: float) -> int:
    if not math.isfinite(amount) or amount < 0:
        raise ValueError(f"amount must be finite and not negative: {amount!r}")
    scaled = amount * 100
    if not math.isfinite(scaled):
        raise ValueError(f"amount is too large: {amount!r}")
    cents = round(scaled)
    # The float error of a large amount grows with its size, so the tolerance does too.
    if abs(scaled - cents) > max(1e-6, 2 * math.ulp(scaled)):
        raise ValueError(f"amount has more than two decimals: {amount!r}")
    return cents


def _point(x: float, y: float) -> tuple[float, float]:
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ValueError("coordinates must be finite")
    return (x, y)


def _check_k(k: int) -> None:
    if k < 0:
        raise ValueError("k must not be negative")


class FoodDeliverySystem:
    """Food search and order statistics for one user at a fixed point."""

    def __init__(
        self,
        user_x: float,
        user_y: float,
        restaurants: Iterable[tuple[int, float, float]] = (),
        menu: Iterable[tuple[int, str, float]] = (),
    ) -> None:
        self._user = _point(user_x, user_y)
        self._places: dict[int, tuple[float, float]] = {}
        self._offers: dict[str, dict[int, int]] = {}  # item -> restaurant -> cents
        self._cheapest: dict[str, tuple[int, int]] = {}  # item -> (cents, restaurant)
        self._nearest: dict[str, tuple[float, int]] = {}  # item -> (distance, restaurant)

        self._orders: dict[int, tuple[int, int]] = {}  # order -> (timestamp, cents)
        self._lines: list[tuple[int, int, int]] = []  # (timestamp, item, cents)
        self._stale = True  # True when the time indexes below need a rebuild

        self._prices: dict[str, list[tuple[int, int]]] = {}  # dish -> (time, cents)
        self._price_index: dict[str, tuple[list[int], list[int]]] = {}

        for restaurant_id, x, y in restaurants:
            self.add_restaurant(restaurant_id, x, y)
        for restaurant_id, item_name, price in menu:
            self.add_menu_item(restaurant_id, item_name, price)

    # ----- registration -------------------------------------------------

    def add_restaurant(self, restaurant_id: int, x: float, y: float) -> None:
        """Register a restaurant. Raise ValueError if the id is already used."""
        if restaurant_id in self._places:
            raise ValueError(f"restaurant {restaurant_id} already exists")
        self._places[restaurant_id] = _point(x, y)

    def add_menu_item(self, restaurant_id: int, item_name: str, price: float) -> None:
        """Register one offer. Raise ValueError for an unknown restaurant or a bad price."""
        if restaurant_id not in self._places:
            raise ValueError(f"unknown restaurant {restaurant_id}")
        cents = _cents(price)
        offers = self._offers.setdefault(item_name, {})
        offers[restaurant_id] = min(cents, offers.get(restaurant_id, cents))

        # Offers are only added and prices only fall, so a running minimum stays right.
        price_key = (cents, restaurant_id)
        self._cheapest[item_name] = min(price_key, self._cheapest.get(item_name, price_key))
        near_key = (math.dist(self._user, self._places[restaurant_id]), restaurant_id)
        self._nearest[item_name] = min(near_key, self._nearest.get(item_name, near_key))

    # ----- level 1 ------------------------------------------------------

    def find_cheapest(self, item_name: str) -> tuple[int, float] | None:
        """Return (restaurant_id, price) with the lowest price, or None."""
        best = self._cheapest.get(item_name)
        return None if best is None else (best[1], best[0] / 100)

    def find_nearest(self, item_name: str) -> tuple[int, float] | None:
        """Return (restaurant_id, distance) of the closest seller, or None."""
        best = self._nearest.get(item_name)
        return None if best is None else (best[1], best[0])

    # ----- level 2 ------------------------------------------------------

    def load_orders(self, orders: Iterable[tuple[int, int, float, int]]) -> None:
        """Replace all orders with rows of (order_id, item_id, total_price, timestamp)."""
        totals: dict[int, tuple[int, int]] = {}
        lines: list[tuple[int, int, int]] = []
        for order_id, item_id, price, timestamp in orders:
            cents = _cents(price)
            first_time, total = totals.get(order_id, (timestamp, 0))
            if first_time != timestamp:
                raise ValueError(f"order {order_id} has two timestamps")
            totals[order_id] = (timestamp, total + cents)
            lines.append((timestamp, item_id, cents))
        # Assign only after every row passed, so a bad load changes nothing.
        self._orders, self._lines, self._stale = totals, lines, True

    def add_order(
        self, order_id: int, lines: Sequence[tuple[int, float]], timestamp: int
    ) -> None:
        """Add one new order made of (item_id, price) lines."""
        if order_id in self._orders:
            raise ValueError(f"order {order_id} already exists")
        if not lines:
            raise ValueError("an order needs at least one line")
        rows = [(timestamp, item_id, _cents(price)) for item_id, price in lines]
        self._orders[order_id] = (timestamp, sum(row[2] for row in rows))
        self._lines.extend(rows)
        self._stale = True

    def _rebuild(self) -> None:
        if not self._stale:
            return
        by_time = sorted((t, order_id, c) for order_id, (t, c) in self._orders.items())
        self._order_times = [row[0] for row in by_time]
        self._order_rows = [(row[1], row[2]) for row in by_time]
        self._revenue_before = list(accumulate((row[2] for row in by_time), initial=0))
        self._lines.sort()
        self._line_times = [row[0] for row in self._lines]
        self._stale = False

    def get_order_analytics(self, start: int, end: int) -> tuple[int, float, float]:
        """Return (order_count, total_revenue, average_order_value) for [start, end]."""
        self._rebuild()
        low = bisect_left(self._order_times, start)
        high = bisect_right(self._order_times, end)
        count = high - low
        if count <= 0:  # also covers start > end
            return (0, 0.0, 0.0)
        cents = self._revenue_before[high] - self._revenue_before[low]
        return (count, cents / 100, cents / (100 * count))

    # ----- levels 3 and 4 -----------------------------------------------

    def top_k_orders(self, start: int, end: int, k: int) -> list[tuple[int, float]]:
        """Return up to k (order_id, total_revenue) pairs from [start, end], highest first."""
        _check_k(k)
        self._rebuild()
        low = bisect_left(self._order_times, start)
        high = bisect_right(self._order_times, end)
        best = nsmallest(k, self._order_rows[low:high], key=lambda row: (-row[1], row[0]))
        return [(order_id, cents / 100) for order_id, cents in best]

    def top_k_items(self, start: int, end: int, k: int) -> list[tuple[int, float]]:
        """Return up to k (item_id, volume) pairs from [start, end], highest first."""
        _check_k(k)
        self._rebuild()
        low = bisect_left(self._line_times, start)
        high = bisect_right(self._line_times, end)
        volume: dict[int, int] = {}
        for _, item_id, cents in self._lines[low:high]:
            volume[item_id] = volume.get(item_id, 0) + cents
        best = nsmallest(k, volume.items(), key=lambda pair: (-pair[1], pair[0]))
        return [(item_id, cents / 100) for item_id, cents in best]

    # ----- variant: average price of a dish -----------------------------

    def record_price(self, item_name: str, price: float, timestamp: int) -> None:
        """Store one price observation of a dish. Times may arrive in any order."""
        self._prices.setdefault(item_name, []).append((timestamp, _cents(price)))
        self._price_index.pop(item_name, None)

    def get_average_price(self, item_name: str, start: int, end: int) -> float | None:
        """Return the mean observed price in [start, end], or None if there is none."""
        history = self._prices.get(item_name)
        if not history:
            return None
        if item_name not in self._price_index:
            history.sort()
            self._price_index[item_name] = (
                [t for t, _ in history],
                list(accumulate((c for _, c in history), initial=0)),
            )
        times, before = self._price_index[item_name]
        low, high = bisect_left(times, start), bisect_right(times, end)
        if high <= low:
            return None
        return (before[high] - before[low]) / (100 * (high - low))

    # ----- variant: delivery route --------------------------------------

    def shortest_route(
        self, item_names: Iterable[str], courier: tuple[float, float] | None = None
    ) -> tuple[float, list[int]] | None:
        """Return (length, restaurant_ids) of a shortest trip that collects every item.

        The trip starts at `courier` (the user's point when omitted) and ends at
        the user. Return None if an item is not sold. Raise ValueError for more
        than MAX_ROUTE_ITEMS different items.
        """
        start = self._user if courier is None else _point(*courier)
        wanted = sorted(set(item_names))
        if len(wanted) > MAX_ROUTE_ITEMS:
            raise ValueError("too many different items")
        if any(name not in self._offers for name in wanted):
            return None
        if not wanted:
            return (math.dist(start, self._user), [])

        covers: dict[int, int] = {}  # restaurant -> bit mask of wanted items it sells
        for bit, name in enumerate(wanted):
            for restaurant_id in self._offers[name]:
                covers[restaurant_id] = covers.get(restaurant_id, 0) | (1 << bit)

        full = (1 << len(wanted)) - 1
        # best[mask][r] = (length, path) with items `mask` in hand, standing at r.
        best: list[dict[int, tuple[float, tuple[int, ...]]]] = [{} for _ in range(full + 1)]
        for r, mask in covers.items():
            best[mask][r] = (math.dist(start, self._places[r]), (r,))
        for mask in range(1, full):
            for here, (length, path) in best[mask].items():
                for there, extra in covers.items():
                    after = mask | extra
                    if after == mask:  # a stop that adds nothing can be skipped
                        continue
                    total = length + math.dist(self._places[here], self._places[there])
                    if there not in best[after] or total < best[after][there][0]:
                        best[after][there] = (total, path + (there,))
        length, path = min(
            (length + math.dist(self._places[r], self._user), path)
            for r, (length, path) in best[full].items()
        )
        return (length, list(path))

    # ----- variants: budget basket --------------------------------------

    def _candidates(self, values: Mapping[str, int]) -> list[tuple[str, int, int]]:
        """Return (name, value, cents) for each sold item with a positive value."""
        rows = []
        for name, value in sorted(values.items()):
            if not isinstance(value, int) or value < 0:
                raise ValueError("values must be non-negative integers")
            if value and name in self._cheapest:
                rows.append((name, value, self._cheapest[name][0]))
        return rows

    def best_basket(
        self, budget: float, values: Mapping[str, int]
    ) -> tuple[int, float, list[str]]:
        """Return (total_value, total_cost, names) with the highest value within budget.

        Each item is bought at most once, at its lowest price. Among equal
        values the cheaper basket wins.
        """
        limit = _cents(budget)
        # reached[cost] = (highest value at exactly this cost, chain of names)
        reached: dict[int, tuple[int, tuple | None]] = {0: (0, None)}
        for name, value, cents in self._candidates(values):
            for cost, (total, chain) in list(reached.items()):  # snapshot: use once
                new_cost = cost + cents
                if new_cost > limit:
                    continue
                if new_cost not in reached or total + value > reached[new_cost][0]:
                    reached[new_cost] = (total + value, (name, chain))
        cost = min(reached, key=lambda c: (-reached[c][0], c))
        total, chain = reached[cost]
        names = []
        while chain is not None:
            name, chain = chain
            names.append(name)
        return (total, cost / 100, sorted(names))

    def ratio_basket(
        self, budget: float, values: Mapping[str, int]
    ) -> tuple[int, float, list[str]]:
        """Return (total_value, total_cost, names) by buying in value-per-price order.

        Free items come first. Ties go to the lower price, then the smaller name.
        An item that no longer fits is skipped. The total may be below the best.
        """
        left = limit = _cents(budget)
        order = sorted(
            self._candidates(values),
            key=lambda row: (
                row[2] != 0,
                -Fraction(row[1], row[2]) if row[2] else 0,
                row[2],
                row[0],
            ),
        )
        total, names = 0, []
        for name, value, cents in order:
            if cents <= left:
                left -= cents
                total += value
                names.append(name)
        return (total, (limit - left) / 100, sorted(names))
