"""u107: customer revenue tracker with referral credit.

CustomerRevenueTracker  the base problem
FrequentQueryTracker    the same answers, for many queries per insert
ChainCreditTracker      credit also reaches the customers higher up
chain_totals            all totals of ChainCreditTracker from two lists
"""

from __future__ import annotations

import heapq
import random
from collections.abc import Iterator, Sequence
from itertools import islice
from typing import Optional

_Key = tuple[int, int]  # (total, customer id)


def _check_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_amount(name: str, value: object) -> None:
    _check_int(name, value)
    if value < 0:  # type: ignore[operator]
        raise ValueError(f"{name} must be at least 0, got {value!r}")


def _check_id(customer_id: object, count: int) -> None:
    """A negative id must fail here, or a list would read from its end."""
    _check_int("customer id", customer_id)
    if not 0 <= customer_id < count:  # type: ignore[operator]
        raise ValueError(f"unknown customer id {customer_id}")


class CustomerRevenueTracker:
    """Keep the total revenue of each customer, with credit for referrals."""

    def __init__(self) -> None:
        self._totals: list[int] = []  # the index is the customer id

    def insertNewCustomer(self, revenue: int, referrerId: Optional[int] = None) -> int:
        """Add a customer and return the new id. Ids are 0, 1, 2, and so on.

        When referrerId is given, that customer's total also grows by revenue.
        Raise ValueError, and change nothing, for a revenue that is not an
        integer of at least 0 or for an unknown referrer.
        """
        _check_amount("revenue", revenue)
        if referrerId is not None:
            _check_id(referrerId, len(self._totals))
        new_id = len(self._totals)
        self._add_customer(new_id, revenue, referrerId)
        return new_id

    def insertNewCustomerWithReferral(self, revenue: int, referrerId: int) -> int:
        """Add a customer, credit the referrer, and return the new id.

        Raise ValueError, and change nothing, for a bad revenue or an unknown
        referrer. None is not a referrer.
        """
        _check_id(referrerId, len(self._totals))
        return self.insertNewCustomer(revenue, referrerId)

    def getLowestK(self, k: int, minTotalRevenue: int) -> list[int]:
        """Return at most k ids with the smallest totals of at least the minimum.

        The ids are sorted by total and then by id. Raise ValueError when k is
        negative or an argument is not an integer.
        """
        _check_amount("k", k)
        _check_int("minTotalRevenue", minTotalRevenue)
        return self._lowest(k, minTotalRevenue)

    # The three methods below are what the other trackers change.

    def _add_customer(self, new_id: int, revenue: int, referrer: Optional[int]) -> None:
        self._totals.append(revenue)
        if referrer is not None:
            self._raise_total(referrer, revenue)

    def _raise_total(self, customer: int, amount: int) -> None:
        self._totals[customer] += amount

    def _lowest(self, k: int, minimum: int) -> list[int]:
        qualifying = (
            (total, customer)
            for customer, total in enumerate(self._totals)
            if total >= minimum
        )
        # nsmallest keeps a heap of at most k pairs and returns them sorted.
        return [customer for _, customer in heapq.nsmallest(k, qualifying)]


class _SortedKeys:
    """A skip list of distinct keys: O(log n) expected add, remove and seek.

    Each node is a pair [key, links], where links[h] is the next node on level h.
    With the sortedcontainers package, SortedList replaces this whole class.
    """

    _MAX_LEVEL = 32

    def __init__(self) -> None:
        self._head: list = [None, [None] * self._MAX_LEVEL]
        self._levels = 1  # levels in use
        self._rng = random.Random(8)  # fixed seed, so every run is repeatable

    def _before(self, key: _Key) -> list:
        """For each level, the last node whose key is smaller than `key`."""
        path = [self._head] * self._MAX_LEVEL
        node = self._head
        for level in range(self._levels - 1, -1, -1):
            while node[1][level] is not None and node[1][level][0] < key:
                node = node[1][level]
            path[level] = node
        return path

    def add(self, key: _Key) -> None:
        height = 1
        while height < self._MAX_LEVEL and self._rng.random() < 0.5:
            height += 1
        path = self._before(key)
        self._levels = max(self._levels, height)
        node = [key, [None] * height]
        for level in range(height):
            node[1][level] = path[level][1][level]
            path[level][1][level] = node

    def remove(self, key: _Key) -> None:
        """Take out a key that is present."""
        path = self._before(key)
        node = path[0][1][0]
        for level in range(len(node[1])):
            path[level][1][level] = node[1][level]

    def from_key(self, key: _Key) -> Iterator[_Key]:
        """Yield keys in order, starting at the first one that is >= key."""
        node = self._before(key)[0][1][0]
        while node is not None:
            yield node[0]
            node = node[1][0]


class FrequentQueryTracker(CustomerRevenueTracker):
    """Give the same answers as CustomerRevenueTracker for query-heavy use."""

    def __init__(self) -> None:
        super().__init__()
        self._ranked = _SortedKeys()  # holds (total, id) for every customer

    def _add_customer(self, new_id: int, revenue: int, referrer: Optional[int]) -> None:
        super()._add_customer(new_id, revenue, referrer)
        self._ranked.add((revenue, new_id))

    def _raise_total(self, customer: int, amount: int) -> None:
        # Take the old key out before the total changes, then add the new key.
        self._ranked.remove((self._totals[customer], customer))
        self._totals[customer] += amount
        self._ranked.add((self._totals[customer], customer))

    def _lowest(self, k: int, minimum: int) -> list[int]:
        # Ids start at 0, so (minimum, -1) sorts just before every tied customer.
        keys = self._ranked.from_key((minimum, -1))
        # islice rejects a limit above sys.maxsize, so cap k first.
        return [customer for _, customer in islice(keys, min(k, len(self._totals)))]


class ChainCreditTracker(CustomerRevenueTracker):
    """Like CustomerRevenueTracker, but credit also climbs the referral chain.

    With max_levels = None, everyone above the new customer gets credit. With a
    number, only that many customers above the new one do.
    """

    def __init__(self, max_levels: Optional[int] = None) -> None:
        """Raise ValueError unless max_levels is None or an integer of at least 0."""
        super().__init__()
        if max_levels is not None:
            _check_amount("max_levels", max_levels)
        self._max_levels = max_levels
        self._referrer: list[Optional[int]] = []

    def _add_customer(self, new_id: int, revenue: int, referrer: Optional[int]) -> None:
        self._totals.append(revenue)
        self._referrer.append(referrer)
        above, level = referrer, 0
        while above is not None and (self._max_levels is None or level < self._max_levels):
            self._raise_total(above, revenue)
            above = self._referrer[above]
            level += 1


def chain_totals(
    revenues: Sequence[int], referrers: Sequence[Optional[int]]
) -> list[int]:
    """Return each customer's revenue plus that of everyone below them.

    referrers[i] is the id that referred customer i, or None. It must be smaller
    than i. Raise ValueError when the lengths differ, a revenue is not an integer
    of at least 0, or a referrer is not an earlier id.
    """
    if len(revenues) != len(referrers):
        raise ValueError("revenues and referrers must have the same length")
    for customer, (revenue, referrer) in enumerate(zip(revenues, referrers)):
        _check_amount("revenue", revenue)
        if referrer is not None:
            _check_id(referrer, customer)
    totals = list(revenues)
    # Going from the newest id down, a total is final before it is passed up.
    for customer in range(len(totals) - 1, -1, -1):
        referrer = referrers[customer]
        if referrer is not None:
            totals[referrer] += totals[customer]
    return totals
