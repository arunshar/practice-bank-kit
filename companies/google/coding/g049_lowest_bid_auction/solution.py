"""g049: Lowest-bid auction system.

Three classes cover the base problem and both follow-ups:

LowestBidAuction
    The base version. A min-heap of (amount, seq, bidder) answers "what is the
    lowest bid" in O(1) and accepts a bid in O(log n). Ties go to the earlier bid.
    It also supports withdrawing one bid through lazy deletion.

BoundedLowestBidAuction
    Follow-up 1. Bids are integers in a known range [lo, hi]. A bucket array
    (counting sort) replaces the heap, so a bid costs O(1) and the lowest query
    costs O(1). A withdraw costs O(b + R) in the worst case, where b is the
    bucket size and R is the range size.

AuctionHouse
    Follow-up 2. Several auctions run at once. Each auction keeps its own
    min-heap, and one global min-heap holds every bid tagged with its auction id. Removing an auction adds the id to a
    removed set, and queries skip stale heap entries on the way out (lazy
    deletion).
"""

from __future__ import annotations

import heapq
import itertools
from collections import deque
from typing import Deque, Dict, Hashable, List, Optional, Set, Tuple

Bid = Tuple[int, str]  # (amount, bidder)


class LowestBidAuction:
    """Tracks the lowest bid of one auction with a min-heap."""

    def __init__(self) -> None:
        # Heap entries are (amount, seq, bid_id, bidder). seq breaks ties so the
        # earliest bid at the lowest amount wins, and keeps comparisons total.
        self._heap: List[Tuple[int, int, int, str]] = []
        self._seq = itertools.count()
        self._withdrawn: Set[int] = set()
        self._live_ids: Set[int] = set()

    def place_bid(self, bidder: str, amount: int) -> int:
        """Record a bid and return its bid id. O(log n)."""
        seq = next(self._seq)
        heapq.heappush(self._heap, (amount, seq, seq, bidder))
        self._live_ids.add(seq)
        return seq

    def withdraw_bid(self, bid_id: int) -> bool:
        """Withdraw a bid by id with lazy deletion. O(1) here, cleanup on query."""
        if bid_id not in self._live_ids:
            return False
        self._live_ids.remove(bid_id)
        self._withdrawn.add(bid_id)
        return True

    def _clean_top(self) -> None:
        while self._heap and self._heap[0][2] in self._withdrawn:
            _, _, bid_id, _ = heapq.heappop(self._heap)
            self._withdrawn.discard(bid_id)

    def lowest_bid(self) -> Optional[Bid]:
        """Return (amount, bidder) of the lowest live bid, or None. Amortized O(1)."""
        self._clean_top()
        if not self._heap:
            return None
        amount, _, _, bidder = self._heap[0]
        return amount, bidder

    def __len__(self) -> int:
        return len(self._live_ids)


class BoundedLowestBidAuction:
    """Lowest bid when every bid is an integer in [lo, hi] (bucket counts)."""

    def __init__(self, lo: int, hi: int) -> None:
        if lo > hi:
            raise ValueError("lo must be <= hi")
        self._lo = lo
        self._hi = hi
        # One FIFO of bidders per amount. len(bucket) is the bucket count, and
        # the FIFO order gives the earliest bidder for ties.
        self._buckets: List[Deque[str]] = [deque() for _ in range(hi - lo + 1)]
        # Index of the smallest non-empty bucket. Equals len(buckets) when empty.
        self._min_idx = hi - lo + 1
        self._size = 0

    def place_bid(self, bidder: str, amount: int) -> None:
        """Record a bid in O(1)."""
        if not self._lo <= amount <= self._hi:
            raise ValueError(f"amount {amount} outside [{self._lo}, {self._hi}]")
        idx = amount - self._lo
        self._buckets[idx].append(bidder)
        self._size += 1
        if idx < self._min_idx:
            self._min_idx = idx

    def withdraw_bid(self, bidder: str, amount: int) -> bool:
        """Remove one bid by this bidder at this amount. O(bucket size + R) worst case."""
        if not self._lo <= amount <= self._hi:
            return False
        bucket = self._buckets[amount - self._lo]
        try:
            bucket.remove(bidder)
        except ValueError:
            return False
        self._size -= 1
        # Advance the pointer past empty buckets. One withdraw can scan O(R)
        # buckets in the worst case, where R = hi - lo + 1.
        while self._min_idx < len(self._buckets) and not self._buckets[self._min_idx]:
            self._min_idx += 1
        return True

    def lowest_bid(self) -> Optional[Bid]:
        """Return (amount, bidder) of the lowest bid, or None. O(1)."""
        if self._size == 0:
            return None
        return self._min_idx + self._lo, self._buckets[self._min_idx][0]

    def __len__(self) -> int:
        return self._size


class AuctionHouse:
    """Many concurrent auctions with lazy-deletion auction removal."""

    def __init__(self) -> None:
        self._global: List[Tuple[int, int, Hashable, str]] = []
        self._per_auction: Dict[Hashable, List[Tuple[int, int, str]]] = {}
        self._removed: Set[Hashable] = set()
        self._seq = itertools.count()

    def create_auction(self, auction_id: Hashable) -> None:
        """Open an auction. Reopening a removed id raises an error."""
        if auction_id in self._per_auction or auction_id in self._removed:
            raise ValueError(f"auction {auction_id!r} already exists or was removed")
        self._per_auction[auction_id] = []

    def place_bid(self, auction_id: Hashable, bidder: str, amount: int) -> None:
        """Record a bid in O(log n). The auction is created on first use."""
        if auction_id in self._removed:
            raise KeyError(f"auction {auction_id!r} was removed")
        seq = next(self._seq)
        heap = self._per_auction.setdefault(auction_id, [])
        heapq.heappush(heap, (amount, seq, bidder))
        heapq.heappush(self._global, (amount, seq, auction_id, bidder))

    def remove_auction(self, auction_id: Hashable) -> bool:
        """Remove an auction in O(1). Its global heap entries die lazily."""
        if auction_id not in self._per_auction:
            return False
        del self._per_auction[auction_id]
        self._removed.add(auction_id)
        return True

    def lowest_bid(self, auction_id: Hashable) -> Optional[Bid]:
        """Lowest (amount, bidder) in one auction, or None. O(1)."""
        heap = self._per_auction.get(auction_id)
        if not heap:
            return None
        amount, _, bidder = heap[0]
        return amount, bidder

    def global_lowest(self) -> Optional[Tuple[int, Hashable, str]]:
        """Lowest (amount, auction_id, bidder) across live auctions. Amortized O(log n)."""
        while self._global and self._global[0][2] in self._removed:
            heapq.heappop(self._global)
        if not self._global:
            return None
        amount, _, auction_id, bidder = self._global[0]
        return amount, auction_id, bidder

    def active_auctions(self) -> List[Hashable]:
        return list(self._per_auction)
