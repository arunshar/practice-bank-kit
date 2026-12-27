"""b089: top K frequent elements.

The base answer counts with a hash table and then groups the values by count.
A count is an integer from 1 to n, so it can be used as an array index and no
sort is needed.

No routine here is recursive, so Python's recursion limit does not matter.
"""
from __future__ import annotations

import heapq
import random
from typing import Dict, Generic, Hashable, Iterable, List, Optional, Sequence
from typing import Tuple, TypeVar

T = TypeVar("T", bound=Hashable)


def _check_int(name: str, value: int, low: int, high: Optional[int] = None) -> None:
    """Raise ValueError unless value is a real integer in low..high."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        limit = f"at least {low}" if high is None else f"between {low} and {high}"
        raise ValueError(f"{name} must be {limit}, got {value}")


def _count(items: Iterable[T]) -> Dict[T, int]:
    """Count each value. The keys keep the order of first occurrence."""
    counts: Dict[T, int] = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return counts


def _count_checked(items: Iterable[T], k: int) -> Dict[T, int]:
    """Count the values and check that k is in 1..number of distinct values."""
    counts = _count(items)
    if not counts:
        raise ValueError("the input must not be empty")
    _check_int("k", k, 1, len(counts))
    return counts


def _group_by_count(counts: Dict[T, int]) -> List[List[T]]:
    """Return buckets where buckets[c] lists the values that occur c times."""
    buckets: List[List[T]] = [[] for _ in range(max(counts.values()) + 1)]
    for value, count in counts.items():
        buckets[count].append(value)
    return buckets


# ---------------------------------------------------------------- base answer

def top_k_frequent(nums: Sequence[T], k: int) -> List[T]:
    """Return the k most frequent values, highest count first.

    Equal counts are ordered by first occurrence. Expected O(n) time.
    """
    buckets = _group_by_count(_count_checked(nums, k))
    result: List[T] = []
    for count in range(len(buckets) - 1, 0, -1):
        for value in buckets[count]:
            result.append(value)
            if len(result) == k:
                return result
    raise AssertionError("k was checked, so the loop must return")


# ---------------------------------------------------- variant 1: bounded heap

def top_k_frequent_heap(nums: Sequence[T], k: int) -> List[T]:
    """Same answer as top_k_frequent, with a min-heap of at most k items."""
    counts = _count_checked(nums, k)
    # The root is the weakest kept value: lowest count, then latest arrival.
    # Ranks are unique, so two values are never compared with each other.
    heap: List[Tuple[int, int, T]] = []
    for rank, (value, count) in enumerate(counts.items()):
        entry = (count, -rank, value)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    return [value for _, _, value in sorted(heap, reverse=True)]


# ------------------------------------------------------ variant 2: quickselect

def top_k_frequent_select(
    nums: Sequence[T], k: int, rng: Optional[random.Random] = None
) -> List[T]:
    """Return some correct set of k values in any order. Expected O(n) time."""
    counts = _count_checked(nums, k)
    chooser = rng if rng is not None else random.Random()
    values = list(counts)
    lo, hi = 0, len(values) - 1
    # Everything left of lo is in the answer. Everything right of hi is not.
    while lo < hi:
        pivot = counts[values[chooser.randint(lo, hi)]]
        first_equal, scan, last_equal = lo, lo, hi
        while scan <= last_equal:
            count = counts[values[scan]]
            if count > pivot:
                values[first_equal], values[scan] = values[scan], values[first_equal]
                first_equal += 1
                scan += 1
            elif count < pivot:
                values[last_equal], values[scan] = values[scan], values[last_equal]
                last_equal -= 1
            else:
                scan += 1
        if k <= first_equal:          # the cut lies inside the larger block
            hi = first_equal - 1
        elif k <= last_equal + 1:     # the cut lies inside the equal block
            break
        else:                         # the cut lies inside the smaller block
            lo = last_equal + 1
    return values[:k]


# ------------------------------------------------- variant 3: words, tie rule

def top_k_words(words: Sequence[str], k: int) -> List[str]:
    """Highest count first, then dictionary order by code point."""
    counts = _count_checked(words, k)
    # nsmallest keeps only k candidates, so this is O(d log k) comparisons.
    return heapq.nsmallest(k, counts, key=lambda word: (-counts[word], word))


# ----------------------------------------------------- variant 4: keep all ties

def top_k_with_ties(nums: Sequence[T], k: int) -> List[T]:
    """Return every value whose count is at least the k-th highest count."""
    buckets = _group_by_count(_count_checked(nums, k))
    result: List[T] = []
    count = len(buckets) - 1
    while len(result) < k:            # take whole buckets only
        result.extend(buckets[count])
        count -= 1
    return result


# -------------------------------------- variant 5: live updates, sliding window

class FrequencyTracker(Generic[T]):
    """Keep the present values sorted by count under O(1) updates.

    _order holds the values from the highest count to the lowest, so values
    with one count form one block. _blocks[c] is [first index, last index] of
    the block with count c. A count changes by one at a time. So a value only
    has to move to the edge of its block, and the block border then shifts.
    """

    def __init__(self) -> None:
        self._order: List[T] = []
        self._index: Dict[T, int] = {}
        self._counts: Dict[T, int] = {}
        self._blocks: Dict[int, List[int]] = {}

    def _swap(self, a: int, b: int) -> None:
        order = self._order
        order[a], order[b] = order[b], order[a]
        self._index[order[a]] = a
        self._index[order[b]] = b

    def add(self, value: T) -> None:
        """Record one more occurrence of value."""
        count = self._counts.get(value, 0)
        if count == 0:
            position = len(self._order)
            self._order.append(value)
            self._index[value] = position
        else:
            block = self._blocks[count]
            position = block[0]
            self._swap(self._index[value], position)
            block[0] += 1
            if block[0] > block[1]:
                del self._blocks[count]
        self._counts[value] = count + 1
        # The block above, if it exists, ends right before this position.
        higher = self._blocks.setdefault(count + 1, [position, position])
        higher[1] = position

    def remove(self, value: T) -> None:
        """Drop one occurrence of value. Raise ValueError if it is absent."""
        count = self._counts.get(value, 0)
        if count == 0:
            raise ValueError("cannot remove a value that is not present")
        block = self._blocks[count]
        position = block[1]
        self._swap(self._index[value], position)
        block[1] -= 1
        if block[0] > block[1]:
            del self._blocks[count]
        if count == 1:
            # The block with count 1 is the last one, so this is the last slot.
            self._order.pop()
            del self._index[value]
            del self._counts[value]
            return
        self._counts[value] = count - 1
        lower = self._blocks.setdefault(count - 1, [position, position])
        lower[0] = position

    def count(self, value: T) -> int:
        """Return the current count of value, or 0 if it is absent."""
        return self._counts.get(value, 0)

    def top(self, k: int) -> List[T]:
        """Return up to k values, highest count first. Tied order is free."""
        _check_int("k", k, 1)
        return self._order[:k]


def sliding_window_top_k(nums: Sequence[T], k: int, width: int) -> List[List[T]]:
    """Return the top k values of every full window. O(n k) time in total."""
    if not nums:
        raise ValueError("the input must not be empty")
    _check_int("k", k, 1)
    _check_int("width", width, 1, len(nums))
    tracker: FrequencyTracker[T] = FrequencyTracker()
    answers: List[List[T]] = []
    for end, value in enumerate(nums):
        tracker.add(value)
        if end >= width:
            tracker.remove(nums[end - width])
        if end >= width - 1:
            answers.append(tracker.top(k))
    return answers


# --------------------------------------------------- variant 6: limited memory

def misra_gries(stream: Iterable[T], counters: int) -> Dict[T, int]:
    """Estimate counts with at most the given number of counters.

    For every value: true - n / (counters + 1) <= estimate <= true.
    A value that is missing from the result has estimate 0.
    """
    _check_int("counters", counters, 1)
    kept: Dict[T, int] = {}
    for value in stream:
        if value in kept:
            kept[value] += 1
        elif len(kept) < counters:
            kept[value] = 1
        else:
            # Cancel this arrival together with one unit of every counter.
            for other in list(kept):
                kept[other] -= 1
                if kept[other] == 0:
                    del kept[other]
    return kept


def heavy_hitters(nums: Sequence[T], parts: int) -> List[T]:
    """Return every value that occurs more than len(nums) / parts times.

    The first pass finds at most parts - 1 candidates. The second pass counts
    them exactly. The result is ordered by count, highest first.
    """
    _check_int("parts", parts, 2)
    exact = dict.fromkeys(misra_gries(nums, parts - 1), 0)
    for value in nums:
        if value in exact:
            exact[value] += 1
    # Multiply instead of dividing, so no rounding can happen.
    heavy = [value for value, count in exact.items() if count * parts > len(nums)]
    return sorted(heavy, key=lambda value: -exact[value])
