"""Food delivery system for a single user at a fixed location.

Prices are stored as integer cents. Order queries use indexes sorted by time,
which are rebuilt lazily after the data changes.
"""

from __future__ import annotations

import heapq
import math
from bisect import bisect_left, bisect_right, insort
from itertools import accumulate
from typing import Iterable, Mapping, Sequence

MAX_ROUTE_ITEMS = 15


def _to_cents(amount: float) -> int:
    """Convert a price to integer cents, rejecting invalid amounts."""
    scaled = amount * 100
    if not math.isfinite(scaled) or amount < 0:
        raise ValueError(f"invalid amount: {amount!r}")
    cents = round(scaled)
    if abs(scaled - cents) > max(1e-6, 2 * math.ulp(scaled)):
        raise ValueError(f"more than two decimals: {amount!r}")
    return cents


def _check_point(x: float, y: float) -> tuple[float, float]:
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ValueError("coordinates must be finite")
    return (x, y)


class FoodDeliverySystem:
    """Restaurant search, order analytics, routing and budget baskets."""

    def __init__(
        self,
        user_x: float,
        user_y: float,
        restaurants: Iterable[tuple[int, float, float]] = (),
        menu: Iterable[tuple[int, str, float]] = (),
    ) -> None:
        self.user = _check_point(user_x, user_y)
        self.restaurants: dict[int, tuple[float, float]] = {}
        self.offers: dict[str, dict[int, int]] = {}
        self.cheapest: dict[str, tuple[int, int]] = {}
        self.nearest: dict[str, tuple[float, int]] = {}
        self.orders: dict[int, tuple[int, int]] = {}
        self.lines: list[tuple[int, int, int]] = []
        self.price_history: dict[str, list[tuple[int, int]]] = {}
        self._dirty = True

        for row in restaurants:
            self.add_restaurant(*row)
        for row in menu:
            self.add_menu_item(*row)

    # Registration

    def add_restaurant(self, restaurant_id: int, x: float, y: float) -> None:
        if restaurant_id in self.restaurants:
            raise ValueError(f"duplicate restaurant id {restaurant_id}")
        self.restaurants[restaurant_id] = _check_point(x, y)

    def add_menu_item(self, restaurant_id: int, item_name: str, price: float) -> None:
        if restaurant_id not in self.restaurants:
            raise ValueError(f"unknown restaurant id {restaurant_id}")
        cents = _to_cents(price)
        offers = self.offers.setdefault(item_name, {})
        offers[restaurant_id] = min(cents, offers.get(restaurant_id, cents))

        offer = (cents, restaurant_id)
        self.cheapest[item_name] = min(offer, self.cheapest.get(item_name, offer))
        near = (math.dist(self.user, self.restaurants[restaurant_id]), restaurant_id)
        self.nearest[item_name] = min(near, self.nearest.get(item_name, near))

    # Level 1

    def find_cheapest(self, item_name: str) -> tuple[int, float] | None:
        if item_name not in self.cheapest:
            return None
        cents, restaurant_id = self.cheapest[item_name]
        return (restaurant_id, cents / 100)

    def find_nearest(self, item_name: str) -> tuple[int, float] | None:
        if item_name not in self.nearest:
            return None
        distance, restaurant_id = self.nearest[item_name]
        return (restaurant_id, distance)

    # Level 2

    def load_orders(self, orders: Iterable[tuple[int, int, float, int]]) -> None:
        new_orders: dict[int, tuple[int, int]] = {}
        new_lines: list[tuple[int, int, int]] = []
        for order_id, item_id, price, timestamp in orders:
            cents = _to_cents(price)
            seen_time, total = new_orders.get(order_id, (timestamp, 0))
            if seen_time != timestamp:
                raise ValueError(f"order {order_id} has conflicting timestamps")
            new_orders[order_id] = (timestamp, total + cents)
            new_lines.append((timestamp, item_id, cents))
        self.orders = new_orders
        self.lines = new_lines
        self._dirty = True

    def add_order(
        self, order_id: int, lines: Sequence[tuple[int, float]], timestamp: int
    ) -> None:
        if order_id in self.orders:
            raise ValueError(f"duplicate order id {order_id}")
        if not lines:
            raise ValueError("order has no lines")
        rows = [(timestamp, item_id, _to_cents(price)) for item_id, price in lines]
        self.orders[order_id] = (timestamp, sum(cents for _, _, cents in rows))
        self.lines.extend(rows)
        self._dirty = True

    def _build_index(self) -> None:
        if not self._dirty:
            return
        ordered = sorted((t, oid, cents) for oid, (t, cents) in self.orders.items())
        self._order_times = [t for t, _, _ in ordered]
        self._order_totals = [(oid, cents) for _, oid, cents in ordered]
        self._prefix = list(accumulate((c for _, _, c in ordered), initial=0))
        self.lines.sort()
        self._line_times = [t for t, _, _ in self.lines]
        self._dirty = False

    def get_order_analytics(self, start: int, end: int) -> tuple[int, float, float]:
        self._build_index()
        lo = bisect_left(self._order_times, start)
        hi = bisect_right(self._order_times, end)
        if hi <= lo:
            return (0, 0.0, 0.0)
        count = hi - lo
        revenue = self._prefix[hi] - self._prefix[lo]
        return (count, revenue / 100, revenue / (100 * count))

    # Levels 3 and 4

    def top_k_orders(self, start: int, end: int, k: int) -> list[tuple[int, float]]:
        if k < 0:
            raise ValueError("k must be non-negative")
        self._build_index()
        lo = bisect_left(self._order_times, start)
        hi = bisect_right(self._order_times, end)
        top = heapq.nsmallest(k, self._order_totals[lo:hi], key=lambda o: (-o[1], o[0]))
        return [(oid, cents / 100) for oid, cents in top]

    def top_k_items(self, start: int, end: int, k: int) -> list[tuple[int, float]]:
        if k < 0:
            raise ValueError("k must be non-negative")
        self._build_index()
        lo = bisect_left(self._line_times, start)
        hi = bisect_left(self._line_times, end)
        volume: dict[int, int] = {}
        for _, item_id, cents in self.lines[lo:hi]:
            volume[item_id] = volume.get(item_id, 0) + cents
        top = heapq.nsmallest(k, volume.items(), key=lambda v: (-v[1], v[0]))
        return [(item_id, cents / 100) for item_id, cents in top]

    # Variant: average dish price

    def record_price(self, item_name: str, price: float, timestamp: int) -> None:
        entry = (timestamp, _to_cents(price))
        insort(self.price_history.setdefault(item_name, []), entry)

    def get_average_price(self, item_name: str, start: int, end: int) -> float | None:
        history = self.price_history.get(item_name, [])
        lo = bisect_left(history, (start,))
        hi = bisect_right(history, (end, math.inf))
        if hi <= lo:
            return None
        return sum(cents for _, cents in history[lo:hi]) / (100 * (hi - lo))

    # Variant: delivery route

    def shortest_route(
        self, item_names: Iterable[str], courier: tuple[float, float] | None = None
    ) -> tuple[float, list[int]] | None:
        start = self.user if courier is None else _check_point(*courier)
        items = sorted(set(item_names))
        if len(items) > MAX_ROUTE_ITEMS:
            raise ValueError("too many items")
        if any(item not in self.offers for item in items):
            return None
        if not items:
            return (math.dist(start, self.user), [])

        masks: dict[int, int] = {}
        for bit, item in enumerate(items):
            for rid in self.offers[item]:
                masks[rid] = masks.get(rid, 0) | (1 << bit)

        full = (1 << len(items)) - 1
        dp: list[dict[int, tuple[float, list[int]]]] = [{} for _ in range(full + 1)]
        for rid, mask in masks.items():
            dp[mask][rid] = (math.dist(start, self.restaurants[rid]), [rid])

        for mask in range(1, full):
            for last, (dist, path) in dp[mask].items():
                for rid, extra in masks.items():
                    new_mask = mask | extra
                    if new_mask == mask:
                        continue
                    cand = dist + math.dist(self.restaurants[last], self.restaurants[rid])
                    if rid not in dp[new_mask] or cand < dp[new_mask][rid][0]:
                        dp[new_mask][rid] = (cand, path + [rid])

        return min(
            (dist + math.dist(self.restaurants[rid], self.user), path)
            for rid, (dist, path) in dp[full].items()
        )

    # Variants: budget basket

    def _priced_items(self, values: Mapping[str, int]) -> list[tuple[str, int, int]]:
        """Return (name, value, cents) for sold items that are worth buying."""
        result = []
        for name, value in sorted(values.items()):
            if not isinstance(value, int) or value < 0:
                raise ValueError("values must be non-negative integers")
            if value > 0 and name in self.cheapest:
                result.append((name, value, self.cheapest[name][0]))
        return result

    def best_basket(
        self, budget: float, values: Mapping[str, int]
    ) -> tuple[int, float, list[str]]:
        """0/1 knapsack over the total cost in cents."""
        limit = _to_cents(budget)
        dp: dict[int, tuple[int, list[str]]] = {0: (0, [])}
        for name, value, cents in self._priced_items(values):
            for cost in range(limit - cents + 1):
                if cost not in dp:
                    continue
                total, names = dp[cost]
                new_cost = cost + cents
                if new_cost not in dp or total + value > dp[new_cost][0]:
                    dp[new_cost] = (total + value, names + [name])
        best_cost = min(dp, key=lambda c: (-dp[c][0], c))
        total, names = dp[best_cost]
        return (total, best_cost / 100, sorted(names))

    def ratio_basket(
        self, budget: float, values: Mapping[str, int]
    ) -> tuple[int, float, list[str]]:
        """Greedy purchase in order of value per unit of price."""
        limit = _to_cents(budget)
        ranked = sorted(
            self._priced_items(values),
            key=lambda r: (-(r[1] / r[2]) if r[2] else -math.inf, r[0]),
        )
        total = spent = 0
        chosen: list[str] = []
        for name, value, cents in ranked:
            if spent + cents <= limit:
                spent += cents
                total += value
                chosen.append(name)
        return (total, spent / 100, sorted(chosen))
