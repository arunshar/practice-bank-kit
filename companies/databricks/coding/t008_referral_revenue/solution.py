"""t008: Revenue tracker with referrals.

RevenueSystem            the base problem, plus the two referral-tree queries
MultiLevelRevenueSystem  credit goes to indirect referrers too
WriteHeavyRevenueSystem  same answers as the base, tuned for many inserts per query
subtree_totals           every multi-level total from two plain lists
LiveKBoard               a list of k customers that is current after each insert
ReferralCreditTracker    the account credits wording of the problem
"""

from __future__ import annotations

import random
from bisect import bisect_left
from heapq import heappop, heappush
from itertools import islice
from typing import Iterator, List, Optional, Sequence, Set, Tuple

_Key = Tuple[int, int]  # (total or signed total, customer id)


def _check_amount(name: str, value: int) -> None:
    """Reject anything that is not a plain integer of at least zero."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer >= 0, got {value!r}")


def _check_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_id(customer_id: int, count: int) -> None:
    """A negative id must fail here, or a Python list would read from its end."""
    _check_int("customer id", customer_id)
    if not 0 <= customer_id < count:
        raise ValueError(f"unknown customer id {customer_id}")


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
        path = self._before(key)
        node = path[0][1][0]
        if node is None or node[0] != key:
            raise KeyError(key)
        for level in range(len(node[1])):
            path[level][1][level] = node[1][level]

    def from_key(self, key: Optional[_Key] = None) -> Iterator[_Key]:
        """Yield keys in order, starting at the first one that is >= key."""
        before = self._head if key is None else self._before(key)[0]
        node = before[1][0]
        while node is not None:
            yield node[0]
            node = node[1][0]


class RevenueSystem:
    """Customers, their revenue and who referred whom.

    A customer's total is their own revenue plus the revenue of the customers
    that they referred directly.
    """

    def __init__(self) -> None:
        # Ids are 0, 1, 2, ..., so plain lists serve as the id -> value maps.
        self._own: List[int] = []
        self._total: List[int] = []
        self._referrer: List[Optional[int]] = []
        self._referrals: List[List[int]] = []
        self._ranked = _SortedKeys()  # holds (total, id) for every customer

    def insert(self, revenue: int, referrer_id: Optional[int] = None) -> int:
        """Add a customer and return the new id. Ids are 0, 1, 2, and so on.

        When referrer_id is given, that customer gets credit for the revenue.
        Raise ValueError, and change nothing, for a negative or non-integer
        revenue or for an unknown referrer.
        """
        _check_amount("revenue", revenue)
        if referrer_id is not None:
            _check_id(referrer_id, len(self._own))
        new_id = len(self._own)
        self._own.append(revenue)
        self._total.append(revenue)
        self._referrer.append(referrer_id)
        self._referrals.append([])
        self._total_added(new_id)
        if referrer_id is not None:
            self._referrals[referrer_id].append(new_id)
        if revenue > 0:  # a zero credit moves nobody
            for customer in self._credited(new_id):
                self._raise_total(customer, revenue)
        return new_id

    def get_total_revenue(self, customer_id: int) -> int:
        """Return the customer's total. Raise ValueError for an unknown id."""
        _check_id(customer_id, len(self._own))
        return self._total[customer_id]

    def get_lowest_k_by_total_revenue(self, k: int, min_total_revenue: int) -> Set[int]:
        """Return the ids of at most k customers whose total is at least the minimum.

        The lowest totals are chosen first, and the smaller id wins a tie.
        Raise ValueError when k is negative or an argument is not an integer.
        """
        return set(self.lowest_k_in_order(k, min_total_revenue))

    def lowest_k_in_order(self, k: int, min_total_revenue: int) -> List[int]:
        """Return the same ids as a list, sorted by total and then by id."""
        _check_amount("k", k)
        _check_int("min_total_revenue", min_total_revenue)
        # Ids start at 0, so (minimum, -1) sorts just before every tied customer.
        k = min(k, len(self._own))  # islice rejects a limit above sys.maxsize
        return self._first_k_from((min_total_revenue, -1), k)

    def get_referral_levels(self, customer_id: int) -> List[List[int]]:
        """Return the customer's referrals grouped by generation.

        The first list holds direct referrals, the next one holds the referrals
        of those customers, and so on. The customer is not included, and each
        list is in increasing id order. Raise ValueError for an unknown id.
        """
        _check_id(customer_id, len(self._own))
        return list(self._generations(customer_id))

    def get_revenue_n_levels(self, customer_id: int, n: int) -> int:
        """Return own revenue plus that of referrals at most n generations below.

        n = 0 counts only the customer, and n = 1 adds the direct referrals.
        Raise ValueError for an unknown id or a negative n.
        """
        _check_id(customer_id, len(self._own))
        _check_amount("n", n)
        n = min(n, len(self._own))  # no tree is deeper, and islice needs a small limit
        return self._own[customer_id] + sum(
            self._own[member]
            for level in islice(self._generations(customer_id), n)
            for member in level
        )

    def _generations(self, customer_id: int) -> Iterator[List[int]]:
        """Breadth-first search, one generation at a time and only on demand."""
        level = self._referrals[customer_id]
        while level:
            # Sorting costs a little and keeps the documented id order.
            yield sorted(level)
            level = [child for member in level for child in self._referrals[member]]

    # The four hooks below are what the subclasses change.

    def _credited(self, new_id: int) -> Iterator[int]:
        """Yield the customers who get credit for a new customer."""
        if self._referrer[new_id] is not None:
            yield self._referrer[new_id]

    def _total_added(self, customer: int) -> None:
        self._ranked.add((self._total[customer], customer))

    def _raise_total(self, customer: int, amount: int) -> None:
        # Take the old key out before the total changes, then add the new key.
        self._ranked.remove((self._total[customer], customer))
        self._total[customer] += amount
        self._ranked.add((self._total[customer], customer))

    def _first_k_from(self, start: _Key, k: int) -> List[int]:
        """Return the ids of the first k keys that are >= start, in order."""
        return [customer for _, customer in islice(self._ranked.from_key(start), k)]


class MultiLevelRevenueSystem(RevenueSystem):
    """Like RevenueSystem, but credit also reaches indirect referrers.

    With max_levels = None, everyone above the new customer gets credit. With a
    number, only that many referrers above the new customer do.
    """

    def __init__(self, max_levels: Optional[int] = None) -> None:
        """Raise ValueError when max_levels is a negative number."""
        super().__init__()
        if max_levels is not None:
            _check_amount("max_levels", max_levels)
        self._max_levels = max_levels

    def _credited(self, new_id: int) -> Iterator[int]:
        above = self._referrer[new_id]
        steps = 0
        while above is not None and (self._max_levels is None or steps < self._max_levels):
            yield above
            above = self._referrer[above]
            steps += 1


class WriteHeavyRevenueSystem(RevenueSystem):
    """Gives the same answers as RevenueSystem when inserts far outnumber queries."""

    def __init__(self) -> None:
        super().__init__()
        self._order: Optional[List[_Key]] = None  # sorted keys, or None when stale

    def _total_added(self, customer: int) -> None:
        self._order = None

    def _raise_total(self, customer: int, amount: int) -> None:
        self._total[customer] += amount
        self._order = None

    def _first_k_from(self, start: _Key, k: int) -> List[int]:
        if self._order is None:
            self._order = sorted((total, i) for i, total in enumerate(self._total))
        first = bisect_left(self._order, start)
        return [customer for _, customer in self._order[first:first + k]]


def subtree_totals(revenues: Sequence[int], referrers: Sequence[Optional[int]]) -> List[int]:
    """Return each customer's own revenue plus that of all referrals below them.

    referrers[i] is the id that referred customer i, or None. A referrer joined
    earlier, so its id is smaller than i. Raise ValueError when the lengths
    differ, a revenue is negative or a referrer id is not a smaller valid id.
    """
    if len(revenues) != len(referrers):
        raise ValueError("revenues and referrers must have the same length")
    for i, (revenue, referrer) in enumerate(zip(revenues, referrers)):
        _check_amount("revenue", revenue)
        if referrer is not None:
            _check_id(referrer, i)
    totals = list(revenues)
    # Going from the newest id down, a total is final before it is passed up.
    for i in range(len(totals) - 1, -1, -1):
        if referrers[i] is not None:
            totals[referrers[i]] += totals[i]
    return totals


class LiveKBoard:
    """A board of k customers that is up to date after every insert.

    Totals count direct referrals only. The board shows the k lowest totals, or
    the k highest ones when highest_first is True. Only customers whose total is
    at least min_total_revenue can appear, and the smaller id wins a tie.
    """

    def __init__(self, k: int, min_total_revenue: int = 0, highest_first: bool = False) -> None:
        """Raise ValueError when k is negative or an argument is not an integer."""
        _check_amount("k", k)
        _check_int("min_total_revenue", min_total_revenue)
        self._k = k
        self._minimum = min_total_revenue
        self._sign = -1 if highest_first else 1
        self._total: List[int] = []
        self._members: Set[int] = set()
        # Rank is (sign * total, id), and a smaller rank is better. An entry whose
        # rank is out of date stays in its heap until it reaches the top. Totals only
        # rise, so a customer never gets an old rank back.
        self._inside: List[_Key] = []   # members, worst rank on top (negated)
        self._outside: List[_Key] = []  # everyone else, best rank on top

    def insert(self, revenue: int, referrer_id: Optional[int] = None) -> int:
        """Add a customer, credit the direct referrer if any, and return the new id.

        Raise ValueError, and change nothing, for a bad revenue or referrer.
        """
        _check_amount("revenue", revenue)
        if referrer_id is not None:
            _check_id(referrer_id, len(self._total))
        new_id = len(self._total)
        self._total.append(revenue)
        self._place(new_id)
        if referrer_id is not None and revenue > 0:
            self._total[referrer_id] += revenue
            self._place(referrer_id)
        return new_id

    def current(self) -> List[int]:
        """Return the ids on the board, best first."""
        return sorted(self._members, key=self._rank)

    def _rank(self, customer: int) -> _Key:
        return (self._sign * self._total[customer], customer)

    def _place(self, customer: int) -> None:
        """File the customer under the current rank, then repair the board."""
        if self._total[customer] < self._minimum or self._k == 0:
            return
        value, _ = self._rank(customer)
        if customer in self._members:
            heappush(self._inside, (-value, -customer))
        else:
            heappush(self._outside, (value, customer))
        while True:
            best = self._best_outside()
            if best is None:
                return
            if len(self._members) == self._k:
                worst = self._worst_inside()
                if worst < best:
                    return
                heappop(self._inside)
                self._members.remove(worst[1])
                heappush(self._outside, worst)
            # `best` is still on top, because the evicted rank is worse.
            heappop(self._outside)
            self._members.add(best[1])
            heappush(self._inside, (-best[0], -best[1]))

    def _best_outside(self) -> Optional[_Key]:
        while self._outside:
            entry = self._outside[0]
            if entry == self._rank(entry[1]):
                return entry
            heappop(self._outside)
        return None

    def _worst_inside(self) -> _Key:
        while True:  # a full board has a current entry for every member
            entry = (-self._inside[0][0], -self._inside[0][1])
            if entry == self._rank(entry[1]):
                return entry
            heappop(self._inside)


class ReferralCreditTracker:
    """The account credits wording of the problem.

    indirect: when True, every account above the new one gets the credit.
    highest_first: which end of the ranking a query takes accounts from.
    inclusive: whether an account exactly at the threshold qualifies.
    """

    def __init__(self, indirect: bool = False, highest_first: bool = False,
                 inclusive: bool = True) -> None:
        self._indirect = indirect
        self._sign = -1 if highest_first else 1
        self._inclusive = inclusive
        self._credit: List[int] = []
        self._referrer: List[Optional[int]] = []
        self._ranked = _SortedKeys()  # holds (sign * credit, id)

    def create_account(self, credit: int, referrer_id: Optional[int] = None) -> int:
        """Open an account, give the referrer the same credit, and return the new id.

        Raise ValueError, and change nothing, for a bad credit or referrer.
        """
        _check_amount("credit", credit)
        if referrer_id is not None:
            _check_id(referrer_id, len(self._credit))
        new_id = len(self._credit)
        self._credit.append(credit)
        self._referrer.append(referrer_id)
        self._ranked.add((self._sign * credit, new_id))
        above = referrer_id
        while above is not None and credit > 0:
            self._ranked.remove((self._sign * self._credit[above], above))
            self._credit[above] += credit
            self._ranked.add((self._sign * self._credit[above], above))
            above = self._referrer[above] if self._indirect else None
        return new_id

    def get_credit(self, account_id: int) -> int:
        """Return the account's credit. Raise ValueError for an unknown id."""
        _check_id(account_id, len(self._credit))
        return self._credit[account_id]

    def get_k_accounts(self, k: int, threshold: int) -> List[int]:
        """Return at most k qualifying account ids in ranking order.

        The smaller id wins a tie in both directions. Raise ValueError when k is
        negative or an argument is not an integer.
        """
        _check_amount("k", k)
        _check_int("threshold", threshold)
        k = min(k, len(self._credit))  # islice rejects a limit above sys.maxsize
        # Credits are integers, so "above t" is the same as "at least t + 1".
        minimum = threshold if self._inclusive else threshold + 1
        if self._sign == 1:
            return [i for _, i in islice(self._ranked.from_key((minimum, -1)), k)]
        chosen: List[int] = []
        for negated, account in self._ranked.from_key():
            if len(chosen) == k or -negated < minimum:
                break
            chosen.append(account)
        return chosen
