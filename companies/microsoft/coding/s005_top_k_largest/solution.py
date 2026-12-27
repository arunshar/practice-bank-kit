"""s005: top-K selection in three forms (keep in order, rank stores, return the largest)."""

import heapq
import random
from itertools import islice
from typing import List, NamedTuple, Sequence, Tuple


class Store(NamedTuple):
    """One business candidate."""

    score: float
    distance: float
    is_open: bool


def _check_k(k: int) -> None:
    """Raise ValueError unless k is a plain integer that is at least 0."""
    if type(k) is not int or k < 0:  # type() also keeps out True and False
        raise ValueError("k must be an integer that is at least 0")


# ---------------------------------------------------------------- form 1


def keep_k_largest(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums in their original order.

    When equal values compete for the last places, the earlier ones stay.
    Return all values when k is larger than len(nums). nums is not changed.
    Raise ValueError when k is not an integer that is at least 0.
    """
    _check_k(k)
    if k == 0:
        return []
    # A min-heap of (value, -index). On equal values a later index gives a
    # smaller pair, so later copies are the weaker ones.
    heap: List[Tuple[int, int]] = []
    for index, value in enumerate(nums):
        entry = (value, -index)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    kept_positions = sorted(-negative_index for _, negative_index in heap)
    return [nums[position] for position in kept_positions]


def keep_k_largest_with_ties(nums: Sequence[int], k: int) -> List[int]:
    """Return, in original order, every value that is at least as large as
    the k-th largest value of nums. The result may hold more than k values.

    Return all values when k is larger than len(nums), and [] when k is 0.
    nums is not changed.
    Raise ValueError when k is not an integer that is at least 0.
    """
    _check_k(k)
    if k == 0:
        return []
    if k >= len(nums):
        return list(nums)
    work = list(nums)
    _move_largest_to_front(work, k)
    threshold = work[k - 1]
    return [value for value in nums if value >= threshold]


def keep_k_largest_tighter(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums in their original order.

    The contract is the same as for keep_k_largest.
    Raise ValueError when k is not an integer that is at least 0.
    """
    _check_k(k)
    if k == 0:
        return []
    if k >= len(nums):
        return list(nums)
    work = list(nums)
    _move_largest_to_front(work, k)
    threshold = work[k - 1]
    # Everything above the threshold stays. Of the values equal to it, only as
    # many stay as there are copies among the k largest.
    places_for_ties = work[:k].count(threshold)
    result: List[int] = []
    for value in nums:
        if value > threshold:
            result.append(value)
        elif value == threshold and places_for_ties > 0:
            result.append(value)
            places_for_ties -= 1
    return result


# ---------------------------------------------------------------- form 2


def rank_stores(
    stores: Sequence[Store], k: int, open_rule: str = "filter"
) -> List[Store]:
    """Return the best k stores, best first.

    A higher score is better, and a smaller distance is better when scores are
    equal. open_rule is one of these texts:
      "filter"   closed stores are left out
      "ignore"   the is_open field has no effect
      "tiebreak" open comes before closed when score and distance are equal
    Stores that are still equal stay in input order. Return every eligible
    store when k is larger than their number. stores is not changed.
    Raise ValueError when k is not an integer that is at least 0, when
    open_rule is unknown, or when a store has a NaN score, a NaN or negative
    distance, or an is_open value that is not a boolean.
    """
    _check_k(k)
    if open_rule not in ("filter", "ignore", "tiebreak"):
        raise ValueError(f"unknown open_rule: {open_rule!r}")

    # Min-heap of keys in which a larger key means a better store. The index is
    # unique, so two keys are never equal.
    heap: List[Tuple[float, float, bool, int]] = []
    for index, (score, distance, is_open) in enumerate(stores):
        if score != score or distance != distance:  # only NaN differs from itself
            raise ValueError(f"store {index} has a NaN field")
        if distance < 0:
            raise ValueError(f"store {index} has a negative distance")
        if type(is_open) is not bool:
            raise ValueError(f"store {index} needs a boolean is_open")
        if open_rule == "filter" and not is_open:
            continue
        flag = is_open if open_rule == "tiebreak" else True
        key = (score, -distance, flag, -index)
        if len(heap) < k:
            heapq.heappush(heap, key)
        elif k > 0 and key > heap[0]:
            heapq.heapreplace(heap, key)
    heap.sort(reverse=True)
    return [stores[-key[3]] for key in heap]


# ---------------------------------------------------------------- form 3


def top_k_largest(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums, from largest to smallest.

    Equal values take separate places. Return all values when k is larger than
    len(nums). nums is not changed.
    Raise ValueError when k is not an integer that is at least 0.
    """
    _check_k(k)
    if k == 0:
        return []  # kept[0] below needs at least one kept value
    # Invariant: kept is a min-heap with the k largest values read so far, so
    # kept[0] is the value that a newcomer has to beat.
    remaining = iter(nums)
    kept = list(islice(remaining, min(k, len(nums))))  # islice rejects a huge k
    heapq.heapify(kept)
    for candidate in remaining:
        if candidate > kept[0]:
            heapq.heapreplace(kept, candidate)
    kept.sort(reverse=True)  # orders k values, never all n
    return kept


def top_k_distinct(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest different values of nums, from largest to smallest.

    Return all different values when k is larger than their number. nums is
    not changed.
    Raise ValueError when k is not an integer that is at least 0.
    """
    _check_k(k)
    if k == 0:
        return []
    heap: List[int] = []
    members = set()  # the same values as heap, for a fast membership check
    for value in nums:
        if value in members:
            continue
        if len(heap) < k:
            heapq.heappush(heap, value)
            members.add(value)
        elif value > heap[0]:
            members.remove(heapq.heapreplace(heap, value))
            members.add(value)
    heap.sort(reverse=True)
    return heap


def top_k_largest_tighter(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums, from largest to smallest.

    The contract is the same as for top_k_largest.
    Raise ValueError when k is not an integer that is at least 0.
    """
    _check_k(k)
    if k == 0:
        return []
    buffer: List[int] = []  # never holds more than 2k values
    cutoff = None  # the k-th largest value at the time of the last cut
    for value in nums:
        if cutoff is not None and value <= cutoff:
            continue  # k values at least this large are already in the buffer
        buffer.append(value)
        if len(buffer) == 2 * k:
            _move_largest_to_front(buffer, k)
            del buffer[k:]
            cutoff = buffer[k - 1]
    if len(buffer) > k:
        _move_largest_to_front(buffer, k)
        del buffer[k:]
    buffer.sort(reverse=True)
    return buffer


def _move_largest_to_front(values: List[int], k: int) -> None:
    """Quickselect. Reorder values so that values[:k] are the k largest and
    values[k-1] is the smallest of those. Requires 1 <= k <= len(values)."""
    target = k - 1
    low, high = 0, len(values) - 1
    while low < high:
        pivot = values[random.randint(low, high)]
        # Three-way partition: larger | equal | not seen yet | smaller.
        larger_end, scan, smaller_start = low, low, high
        while scan <= smaller_start:
            value = values[scan]
            if value > pivot:
                values[scan], values[larger_end] = values[larger_end], value
                larger_end += 1
                scan += 1
            elif value < pivot:
                values[scan], values[smaller_start] = values[smaller_start], value
                smaller_start -= 1
            else:
                scan += 1
        if target < larger_end:
            high = larger_end - 1
        elif target > smaller_start:
            low = smaller_start + 1
        else:
            return  # the target lies inside the block of equal values
