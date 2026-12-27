"""g036: Google Shop order and revenue analytics (reconstructed practice problem).

All money is integer cents. Each part of the problem has its own function or class.
"""

from __future__ import annotations

import heapq
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

Cart = Sequence[Tuple[str, int]]


# ---------------------------------------------------------------------------
# Parts 1 and 2: checkout with optional "buy k, get one free" promotions
# ---------------------------------------------------------------------------
class Shop:
    """A catalog of integer-cent prices plus optional per-item promotions."""

    def __init__(
        self,
        catalog: Mapping[str, int],
        promotions: Optional[Mapping[str, int]] = None,
    ) -> None:
        for item, price in catalog.items():
            if price < 0:
                raise ValueError(f"negative price for {item}")
        self.catalog: Dict[str, int] = dict(catalog)
        # promotions[item] = k means every group of k + 1 units costs k units.
        self.promotions: Dict[str, int] = dict(promotions or {})
        for item, k in self.promotions.items():
            if item not in self.catalog:
                raise KeyError(item)
            if k <= 0:
                raise ValueError(f"promotion k must be positive for {item}")

    def _merge(self, cart: Cart) -> Counter:
        """Validate every line and merge repeated items into one count."""
        merged: Counter = Counter()
        for item, qty in cart:
            if item not in self.catalog:
                raise KeyError(item)
            if qty <= 0:
                raise ValueError(f"quantity must be positive for {item}")
            merged[item] += qty
        return merged

    def paid_units(self, item: str, qty: int) -> int:
        """Units the customer pays for after the item's promotion, if any."""
        k = self.promotions.get(item)
        if k is None:
            return qty
        groups, leftover = divmod(qty, k + 1)
        return groups * k + leftover

    def checkout(self, cart: Cart) -> int:
        """Total cart price in cents. O(L) time for L cart lines."""
        merged = self._merge(cart)
        return sum(self.catalog[item] * self.paid_units(item, qty) for item, qty in merged.items())

    def checkout_with_coupon(self, cart: Cart, percent: int) -> int:
        """Variant 2: take `percent` off the promoted total, discount rounded half up."""
        if not 0 <= percent <= 100:
            raise ValueError("percent must be in [0, 100]")
        total = self.checkout(cart)
        # Exact integer half-up rounding: floor((total * percent + 50) / 100).
        discount = (total * percent + 50) // 100
        return total - discount


def checkout(catalog: Mapping[str, int], cart: Cart) -> int:
    """Part 1 convenience wrapper without promotions."""
    return Shop(catalog).checkout(cart)


# ---------------------------------------------------------------------------
# Variant 1: decimal price strings to cents
# ---------------------------------------------------------------------------
def price_to_cents(price: str) -> int:
    """Convert a decimal string such as '19.99' to 1999 cents, rounding half up."""
    cents = (Decimal(price) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(cents)


# ---------------------------------------------------------------------------
# Part 3: static range sums with a prefix array
# ---------------------------------------------------------------------------
class RevenueRange:
    """O(n) build, O(1) inclusive range-sum query."""

    def __init__(self, revenue: Sequence[int]) -> None:
        self.n = len(revenue)
        self.prefix: List[int] = [0] * (self.n + 1)
        for i, value in enumerate(revenue):
            self.prefix[i + 1] = self.prefix[i] + value

    def query(self, left: int, right: int) -> int:
        if not 0 <= left <= right < self.n:
            raise IndexError((left, right))
        return self.prefix[right + 1] - self.prefix[left]


# ---------------------------------------------------------------------------
# Variant 3: range sums with point updates (Fenwick tree)
# ---------------------------------------------------------------------------
class RevenueFenwick:
    """O(n) build, O(log n) point update and range query."""

    def __init__(self, revenue: Sequence[int]) -> None:
        self.n = len(revenue)
        self.values: List[int] = list(revenue)
        self.tree: List[int] = [0] * (self.n + 1)
        for i, value in enumerate(revenue):  # linear-time build
            j = i + 1
            self.tree[j] += value
            parent = j + (j & -j)
            if parent <= self.n:
                self.tree[parent] += self.tree[j]

    def _prefix(self, count: int) -> int:
        """Sum of the first `count` values."""
        total = 0
        while count > 0:
            total += self.tree[count]
            count -= count & -count
        return total

    def set(self, day: int, value: int) -> None:
        if not 0 <= day < self.n:
            raise IndexError(day)
        delta = value - self.values[day]
        self.values[day] = value
        j = day + 1
        while j <= self.n:
            self.tree[j] += delta
            j += j & -j

    def query(self, left: int, right: int) -> int:
        if not 0 <= left <= right < self.n:
            raise IndexError((left, right))
        return self._prefix(right + 1) - self._prefix(left)


# ---------------------------------------------------------------------------
# Part 4: count and longest exact-target windows (values may be negative)
# ---------------------------------------------------------------------------
def count_target_windows(revenue: Sequence[int], target: int) -> int:
    """Number of contiguous windows whose sum equals target. O(n) time and space."""
    seen: Counter = Counter({0: 1})  # prefix sum -> how many times seen
    running = 0
    count = 0
    for value in revenue:
        running += value
        count += seen[running - target]
        seen[running] += 1
    return count


def longest_target_window(revenue: Sequence[int], target: int) -> Optional[Tuple[int, int]]:
    """Longest window (start, end) inclusive with sum == target, earliest start on ties."""
    first_index: Dict[int, int] = {0: -1}  # prefix sum -> earliest index where it ended
    running = 0
    best: Optional[Tuple[int, int]] = None
    for i, value in enumerate(revenue):
        running += value
        j = first_index.get(running - target)
        if j is not None:
            start = j + 1
            if best is None or (i - start) > (best[1] - best[0]):
                best = (start, i)
        first_index.setdefault(running, i)
    return best


# ---------------------------------------------------------------------------
# Variant 4: longest window with sum <= target (non-negative values)
# ---------------------------------------------------------------------------
def longest_window_at_most(revenue: Sequence[int], target: int) -> int:
    """Sliding window, valid only for non-negative values. Returns the length."""
    if any(v < 0 for v in revenue):
        raise ValueError("sliding window needs non-negative values")
    best = 0
    left = 0
    window = 0
    for right, value in enumerate(revenue):
        window += value
        while window > target and left <= right:
            window -= revenue[left]
            left += 1
        best = max(best, right - left + 1)
    return best


# ---------------------------------------------------------------------------
# Part 5: two items whose prices sum to a budget
# ---------------------------------------------------------------------------
def gift_pair(catalog: Mapping[str, int], budget: int) -> Optional[Tuple[str, str]]:
    """Two distinct items with price sum == budget, or None. O(m) time and space."""
    by_price: Dict[int, str] = {}
    for item, price in catalog.items():
        partner = by_price.get(budget - price)
        if partner is not None:
            return (partner, item)
        by_price.setdefault(price, item)
    return None


# ---------------------------------------------------------------------------
# Follow-up 1: top k best sellers across a stream of orders
# ---------------------------------------------------------------------------
def top_k_sellers(orders: Iterable[Cart], k: int) -> List[Tuple[str, int]]:
    """Top k items by units sold, ties broken by item id. O(U log k) after counting."""
    units: Counter = Counter()
    for cart in orders:
        for item, qty in cart:
            units[item] += qty
    return heapq.nsmallest(k, units.items(), key=lambda kv: (-kv[1], kv[0]))
