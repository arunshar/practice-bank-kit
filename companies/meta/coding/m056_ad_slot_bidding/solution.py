"""Ad slot auction in four levels: bids, ranking, closing and budgets."""

from __future__ import annotations

import heapq
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

TIE_EARLIEST = "earliest"  # A tied slot goes to the bid that was accepted first.
TIE_NAME = "name"  # A tied slot goes to the smallest advertiser id.

Bid = Tuple[str, int]  # (advertiser, amount)


@dataclass
class _Slot:
    """State of one slot. After closing, only `closed` and `leader` matter."""

    active: Dict[str, Tuple[int, int]] = field(default_factory=dict)  # advertiser -> (amount, order)
    heap: List[tuple] = field(default_factory=list)  # best bid first, may hold outdated bids
    leader: Optional[Bid] = None
    closed: bool = False


def _check_id(value: str, label: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string")


def _check_int(value: int, minimum: int, label: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an int that is at least {minimum}")


class AdAuction:
    """Auctions for ad slots, with one active bid per advertiser and slot.

    `tie_break` is TIE_EARLIEST or TIE_NAME, and any other value raises
    ValueError. Ids must be non-empty strings, or the method raises ValueError.
    """

    def __init__(self, tie_break: str = TIE_EARLIEST) -> None:
        if tie_break not in (TIE_EARLIEST, TIE_NAME):
            raise ValueError("unknown tie_break")
        self._tie_break = tie_break
        self._slots: Dict[str, _Slot] = {}
        self._next_order = 0
        # Running counters per advertiser. They always agree with the slots.
        self._leading: Dict[str, int] = defaultdict(int)  # best bids on open slots
        self._won: Dict[str, int] = defaultdict(int)  # wins on closed slots
        self._held: Dict[str, int] = defaultdict(int)  # all active bids
        self._budget: Dict[str, int] = {}

    # Level 1 (with the closing check of level 3 and the budget check of level 4)

    def submit_bid(self, advertiser: str, slot: str, amount: int) -> bool:
        """Place a bid, replacing the advertiser's active bid on this slot.

        Return True when the bid is accepted. Return False and change nothing
        when the slot is closed or when the advertiser's active bids plus won
        amounts would exceed the budget. Raise ValueError when amount is not an
        int of at least 1.
        """
        _check_id(advertiser, "advertiser")
        _check_id(slot, "slot")
        _check_int(amount, 1, "amount")
        state = self._slots.get(slot)
        if state is not None and state.closed:
            return False
        old_amount = state.active.get(advertiser, (0, 0))[0] if state else 0
        # The new hold replaces the old one, so only the difference is new.
        change = amount - old_amount
        budget = self._budget.get(advertiser)
        if budget is not None and self._committed(advertiser) + change > budget:
            return False

        # Every check has passed, so the state may change from here on.
        if state is None:
            state = self._slots[slot] = _Slot()
        order = self._next_order
        self._next_order += 1
        state.active[advertiser] = (amount, order)
        self._held[advertiser] += change
        tie_key = order if self._tie_break == TIE_EARLIEST else advertiser
        heapq.heappush(state.heap, (-amount, tie_key, order, advertiser))
        self._refresh_leader(state)
        return True

    def cancel_bid(self, advertiser: str, slot: str) -> bool:
        """Remove the advertiser's active bid on this slot.

        Return True when a bid was removed. Return False when there is no
        active bid or the slot is closed.
        """
        _check_id(advertiser, "advertiser")
        _check_id(slot, "slot")
        state = self._slots.get(slot)
        if state is None or state.closed or advertiser not in state.active:
            return False
        amount, _ = state.active.pop(advertiser)
        self._held[advertiser] -= amount
        self._refresh_leader(state)
        return True

    def get_winning_bid(self, slot: str) -> Optional[Bid]:
        """Return (advertiser, amount) for the best bid, or None without one.

        For a closed slot, return the final winner.
        """
        _check_id(slot, "slot")
        state = self._slots.get(slot)
        return state.leader if state else None

    # Level 2

    def top_advertisers(self, n: int, settled_only: bool = False) -> List[Bid]:
        """Return up to n pairs (advertiser, total), largest total first.

        The total covers the best bids on open slots and the wins on closed
        slots. With settled_only=True it covers only the closed slots. Equal
        totals are ordered by id, ascending. Advertisers with a total of 0 are
        left out. Raise ValueError when n is not an int of at least 0.
        """
        _check_int(n, 0, "n")
        totals = dict(self._won)
        if not settled_only:
            for advertiser, amount in self._leading.items():
                totals[advertiser] = totals.get(advertiser, 0) + amount
        ranked = [(name, total) for name, total in totals.items() if total > 0]
        return heapq.nsmallest(n, ranked, key=lambda pair: (-pair[1], pair[0]))

    # Level 3

    def close_slot(self, slot: str) -> Optional[Bid]:
        """Close the slot and return the winner as (advertiser, amount).

        The best active bid becomes a won amount, and all other bids on the
        slot are released. Return None when nobody bid. Return None and change
        nothing when the slot was already closed.
        """
        _check_id(slot, "slot")
        state = self._slots.setdefault(slot, _Slot())
        if state.closed:
            return None
        state.closed = True
        for advertiser, (amount, _) in state.active.items():
            self._held[advertiser] -= amount
        if state.leader is not None:
            winner, amount = state.leader
            self._leading[winner] -= amount
            self._won[winner] += amount
        state.active.clear()
        state.heap.clear()
        return state.leader

    # Level 4

    def set_budget(self, advertiser: str, budget: int) -> bool:
        """Set the spending limit of an advertiser and return True.

        Return False and change nothing when the limit is below the sum of the
        advertiser's active bids and won amounts. Raise ValueError when budget
        is not an int of at least 0.
        """
        _check_id(advertiser, "advertiser")
        _check_int(budget, 0, "budget")
        if budget < self._committed(advertiser):
            return False
        self._budget[advertiser] = budget
        return True

    def get_budget_remaining(self, advertiser: str) -> Optional[int]:
        """Return the budget minus active bids and won amounts.

        Return None when the advertiser has no budget.
        """
        _check_id(advertiser, "advertiser")
        budget = self._budget.get(advertiser)
        return None if budget is None else budget - self._committed(advertiser)

    # Helpers

    def _committed(self, advertiser: str) -> int:
        # .get avoids creating entries in the defaultdicts during a read.
        return self._held.get(advertiser, 0) + self._won.get(advertiser, 0)

    def _refresh_leader(self, state: _Slot) -> None:
        """Drop outdated heap entries, then move the leading amount if needed."""
        heap = state.heap
        while heap:
            negative_amount, _, order, advertiser = heap[0]
            if state.active.get(advertiser) == (-negative_amount, order):
                break
            heapq.heappop(heap)
        new_leader = (heap[0][3], -heap[0][0]) if heap else None
        if new_leader == state.leader:
            return
        if state.leader is not None:
            self._leading[state.leader[0]] -= state.leader[1]
        if new_leader is not None:
            self._leading[new_leader[0]] += new_leader[1]
        state.leader = new_leader
