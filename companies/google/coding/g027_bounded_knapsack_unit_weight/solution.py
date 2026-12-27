"""g027: Bounded knapsack with unit weights.

Every copy weighs 1, so the best answer takes the W most valuable copies.
This module gives three levels for the base problem (DP, sort, quickselect)
and code for each codeable variant.
"""

from __future__ import annotations

import bisect
import random
from typing import List, Optional, Sequence, Tuple

Item = Tuple[int, int]  # (value per copy, number of copies)


def _validate(items: Sequence[Item], W: int) -> None:
    """Raise ValueError on a negative capacity or a negative count."""
    if W < 0:
        raise ValueError("capacity W must be non-negative")
    for _, count in items:
        if count < 0:
            raise ValueError("counts must be non-negative")


# ---------------------------------------------------------------------------
# Level 1: general bounded knapsack DP, O(n * W * log(count)).
# ---------------------------------------------------------------------------

def bounded_knapsack(items: Sequence[Tuple[int, int, int]], W: int) -> int:
    """General bounded knapsack (variant 5).

    items holds (value, weight, count) with positive integer weights.
    Each type is split into bundles of 1, 2, 4, ... copies (binary splitting),
    and then a 0/1 knapsack runs over the bundles.
    """
    if W < 0:
        raise ValueError("capacity W must be non-negative")
    best = [0] * (W + 1)  # best[c] = top value with total weight <= c
    for value, weight, count in items:
        if count < 0 or weight <= 0:
            raise ValueError("counts must be >= 0 and weights must be > 0")
        if value <= 0:
            continue  # never helps when underfilling is allowed
        count = min(count, W // weight)  # extra copies can never fit
        k = 1
        while count > 0:
            take = min(k, count)
            w_b, v_b = take * weight, take * value
            for c in range(W, w_b - 1, -1):
                cand = best[c - w_b] + v_b
                if cand > best[c]:
                    best[c] = cand
            count -= take
            k <<= 1
    return best[W]


def max_value_dp(items: Sequence[Item], W: int) -> int:
    """Base problem through the DP, to show the slow but correct baseline."""
    _validate(items, W)
    return bounded_knapsack([(v, 1, c) for v, c in items], W)


# ---------------------------------------------------------------------------
# Level 2: sort by value and take greedily, O(n log n).
# ---------------------------------------------------------------------------

def max_value_sorted(items: Sequence[Item], W: int) -> int:
    """Sort types by value, largest first, and fill the W slots greedily."""
    _validate(items, W)
    total, room = 0, W
    for value, count in sorted(items, key=lambda it: it[0], reverse=True):
        if room == 0 or value <= 0:
            break
        take = min(count, room)
        total += take * value
        room -= take
    return total


# ---------------------------------------------------------------------------
# Level 3: weighted quickselect, expected O(n).
# ---------------------------------------------------------------------------

def _top_copies(
    items: Sequence[Item], W: int, rng: random.Random
) -> Tuple[int, Optional[int], int]:
    """Find the value of the W largest copies among items.

    Returns (total, threshold, take_at_threshold).
    threshold is None only when nothing is left to consider. Otherwise every
    type with value above threshold is taken fully, and take_at_threshold
    copies with value equal to threshold are taken. Expected time is O(n) because each round
    keeps only one side of a random pivot.
    """
    cand = [it for it in items if it[1] > 0]
    room, total = W, 0
    while cand:
        if room == 0:
            # Nothing more fits. Report the largest remaining value as a
            # threshold with zero copies taken, so callers know the cut.
            return total, max(v for v, _ in cand), 0
        if sum(c for _, c in cand) <= room:
            # Every remaining candidate fits. The candidates may already be
            # narrowed to values above an earlier pivot, so report the smallest
            # remaining value as the cut and take all of its copies.
            low = min(v for v, _ in cand)
            low_count = sum(c for v, c in cand if v == low)
            return total + sum(v * c for v, c in cand), low, low_count
        pivot = cand[rng.randrange(len(cand))][0]
        greater = [it for it in cand if it[0] > pivot]
        equal_count = sum(c for v, c in cand if v == pivot)
        g_count = sum(c for _, c in greater)
        if g_count >= room:
            cand = greater  # the answer lies entirely above the pivot
            continue
        total += sum(v * c for v, c in greater)
        room -= g_count
        if equal_count >= room:
            return total + pivot * room, pivot, room
        total += pivot * equal_count
        room -= equal_count
        cand = [it for it in cand if it[0] < pivot]
    return total, None, 0


def max_value(items: Sequence[Item], W: int, seed: Optional[int] = None) -> int:
    """Optimal base solution: the sum of the W largest positive copies."""
    _validate(items, W)
    rng = random.Random(seed)
    positive = [it for it in items if it[0] > 0]
    total, _, _ = _top_copies(positive, W, rng)
    return total


# ---------------------------------------------------------------------------
# Variant 1: return the choice, expected O(n).
# ---------------------------------------------------------------------------

def choose_copies(
    items: Sequence[Item], W: int, seed: Optional[int] = None
) -> Tuple[int, List[int]]:
    """Return (best total, copies taken of each type, in input order)."""
    _validate(items, W)
    rng = random.Random(seed)
    positive = [it for it in items if it[0] > 0]
    total, threshold, at_threshold = _top_copies(positive, W, rng)
    taken = [0] * len(items)
    for i, (value, count) in enumerate(items):
        if value <= 0:
            continue
        if threshold is None or value > threshold:
            taken[i] = count
        elif value == threshold and at_threshold > 0:
            take = min(count, at_threshold)
            taken[i] = take
            at_threshold -= take
    return total, taken


# ---------------------------------------------------------------------------
# Variant 2: every copy weighs the same k.
# ---------------------------------------------------------------------------

def max_value_equal_weight(
    items: Sequence[Item], W: int, k: int, seed: Optional[int] = None
) -> int:
    """With equal weight k, only floor(W / k) copies fit."""
    if k <= 0:
        raise ValueError("weight k must be positive")
    if W < 0:
        raise ValueError("capacity W must be non-negative")
    return max_value(items, W // k, seed)


# ---------------------------------------------------------------------------
# Variant 3: many capacity queries, O(n log n) build, O(log n) per query.
# ---------------------------------------------------------------------------

class CapacityQuery:
    """Precompute prefix sums over types sorted by value, then binary search."""

    def __init__(self, items: Sequence[Item]) -> None:
        _validate(items, 0)
        ordered = sorted(
            (it for it in items if it[0] > 0 and it[1] > 0),
            key=lambda it: it[0],
            reverse=True,
        )
        self._values = [v for v, _ in ordered]
        self._copies = [0]  # copies in the first i types
        self._worth = [0]  # value of the first i types
        for v, c in ordered:
            self._copies.append(self._copies[-1] + c)
            self._worth.append(self._worth[-1] + v * c)

    def query(self, W: int) -> int:
        """Best total for capacity W."""
        if W < 0:
            raise ValueError("capacity W must be non-negative")
        # i = number of whole types that fit completely.
        i = bisect.bisect_right(self._copies, W) - 1
        total = self._worth[i]
        if i < len(self._values):
            total += (W - self._copies[i]) * self._values[i]
        return total


# ---------------------------------------------------------------------------
# Variant 4: take exactly W copies.
# ---------------------------------------------------------------------------

def max_value_exact(
    items: Sequence[Item], W: int, seed: Optional[int] = None
) -> Optional[int]:
    """Best total when exactly W copies must be taken, or None if impossible."""
    _validate(items, W)
    if sum(c for _, c in items) < W:
        return None
    rng = random.Random(seed)
    total, _, _ = _top_copies(list(items), W, rng)
    return total
