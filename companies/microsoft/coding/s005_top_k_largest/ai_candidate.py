"""Top-K selection in three forms: keep in order, rank stores, return the largest.

The main functions scan the input once with a min-heap of size k, so they take
O(n log k) time and O(k) extra space. The variants with a tighter time bound use
a randomized quickselect with a three-way partition.
"""

from __future__ import annotations

import heapq
import random
from typing import List, NamedTuple, Optional, Sequence, Set, Tuple

OPEN_RULES = ("filter", "ignore", "tiebreak")


class Store(NamedTuple):
    """One business candidate."""

    score: float
    distance: float
    is_open: bool


def _validate_k(k: int) -> None:
    """Raise ValueError unless k is a plain integer that is at least 0."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be an integer that is at least 0")


def _validate_store(position: int, store: Store) -> None:
    """Raise ValueError when a field of the store cannot be ranked."""
    if store.score != store.score or store.distance != store.distance:
        raise ValueError(f"store {position} has a NaN field")
    if store.distance < 0:
        raise ValueError(f"store {position} has a negative distance")
    if not isinstance(store.is_open, bool):
        raise ValueError(f"store {position} needs a boolean is_open")


def _partition_largest(values: List[int], k: int) -> None:
    """Reorder values in place so that values[:k] holds the k largest and
    values[k - 1] is the smallest of them. Requires 1 <= k <= len(values).

    Expected time is O(len(values)).
    """
    target = k - 1
    low, high = 0, len(values) - 1
    while low < high:
        pivot = values[random.randint(low, high)]
        left, scan, right = low, low, high
        while scan <= right:
            value = values[scan]
            if value > pivot:
                values[left], values[scan] = value, values[left]
                left += 1
                scan += 1
            elif value < pivot:
                values[right], values[scan] = value, values[right]
                right -= 1
            else:
                scan += 1
        if target < left:
            high = left - 1
        elif target > right:
            low = right + 1
        else:
            return


def keep_k_largest(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums in their original order.

    The result holds exactly min(k, len(nums)) values, and earlier copies win a
    tie at the cutoff. Time is O(n log k) and extra space is O(k).
    """
    _validate_k(k)
    if k == 0:
        return []
    heap: List[Tuple[int, int]] = []
    for index, value in enumerate(nums):
        entry = (value, index)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    positions = sorted(index for _, index in heap)
    return [nums[position] for position in positions]


def keep_k_largest_with_ties(nums: Sequence[int], k: int) -> List[int]:
    """Return every value that is at least as large as the k-th largest value,
    in the original order. The result may hold more than k values.

    Expected time is O(n) and extra space is O(n).
    """
    _validate_k(k)
    if k == 0:
        return []
    if k >= len(nums):
        return list(nums)
    work = list(nums)
    _partition_largest(work, k)
    winners = work[:k]
    return [value for value in nums if value in winners]


def keep_k_largest_tighter(nums: Sequence[int], k: int) -> List[int]:
    """Return the same result as keep_k_largest in expected O(n) time.

    Extra space is O(n).
    """
    _validate_k(k)
    if k == 0:
        return []
    if k >= len(nums):
        return list(nums)
    work = list(nums)
    _partition_largest(work, k)
    threshold = work[k - 1]
    quota = work[:k].count(threshold)
    result: List[int] = []
    for value in nums:
        if value > threshold:
            result.append(value)
        elif value == threshold and quota > 0:
            result.append(value)
            quota -= 1
    return result


def rank_stores(
    stores: Sequence[Store], k: int, open_rule: str = "filter"
) -> List[Store]:
    """Return the best k stores, best first.

    Stores are ordered by score from high to low and then by distance from low
    to high. Full ties keep their input order. The open_rule is one of:
      "filter"   leave out closed stores
      "ignore"   rank every store without looking at the flag
      "tiebreak" put open before closed when score and distance are equal
    Time is O(n log k) and extra space is O(k).
    """
    _validate_k(k)
    if open_rule not in OPEN_RULES:
        raise ValueError(f"unknown open_rule: {open_rule!r}")

    heap: List[Tuple[float, float, bool, int]] = []
    for index, store in enumerate(stores):
        _validate_store(index, store)
        if k == 0:
            continue
        flag = store.is_open if open_rule == "tiebreak" else True
        key = (store.score, -store.distance, flag, -index)
        if len(heap) < k:
            heapq.heappush(heap, key)
        elif key > heap[0]:
            heapq.heapreplace(heap, key)

    ranked = [stores[-key[3]] for key in sorted(heap, reverse=True)]
    if open_rule == "filter":
        ranked = [store for store in ranked if store.is_open]
    return ranked


def top_k_largest(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums, from largest to smallest.

    Equal values take separate places. Time is O(n log k) and extra space is
    O(k).
    """
    _validate_k(k)
    if k == 0:
        return []
    heap: List[int] = []
    for value in nums:
        if len(heap) < k:
            heapq.heappush(heap, value)
        elif value > heap[0]:
            heapq.heapreplace(heap, value)
    heap.sort(reverse=True)
    return heap


def top_k_distinct(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest different values, from largest to smallest.

    Expected time is O(n log k) and extra space is O(k).
    """
    _validate_k(k)
    if k == 0:
        return []
    heap: List[int] = []
    members: Set[int] = set()
    for value in nums:
        if value in members:
            continue
        if len(heap) < k:
            heapq.heappush(heap, value)
            members.add(value)
        elif value > heap[0]:
            members.discard(heapq.heapreplace(heap, value))
            members.add(value)
    heap.sort(reverse=True)
    return heap


def top_k_largest_tighter(nums: Sequence[int], k: int) -> List[int]:
    """Return the same result as top_k_largest in expected O(n + k log k) time.

    A buffer of at most 2k values is cut back to k whenever it fills up, so the
    extra space is O(k).
    """
    _validate_k(k)
    if k == 0:
        return []
    buffer: List[int] = []
    cutoff: Optional[int] = None
    for value in nums:
        if cutoff is not None and value <= cutoff:
            continue
        buffer.append(value)
        if len(buffer) == 2 * k:
            _partition_largest(buffer, k)
            del buffer[k:]
            cutoff = buffer[-1]
    if len(buffer) > k:
        _partition_largest(buffer, k)
        del buffer[k:]
    buffer.sort(reverse=True)
    return buffer
