"""b094: quicksort.

The base answer sorts in place with a random pivot and a three-way partition.
Every routine is iterative. A list of pending ranges replaces the call stack,
so Python's default recursion limit of 1000 does not matter.

The in-place drivers defer the larger side and continue with the smaller one.
That rule keeps at most log2(n) ranges pending, even when each pivot is bad.
"""
from __future__ import annotations

import random
from typing import Any, Callable, List, Optional, Sequence, Tuple, TypeVar, Union

Number = Union[int, float]
T = TypeVar("T")

# choose_index(lo, hi) returns a pivot position with lo <= position <= hi.
PivotRule = Callable[[int, int], int]
# split(items, lo, hi) partitions a range that has at least two items. It
# returns (left_hi, right_lo): items[lo..left_hi] and items[right_lo..hi]
# still need sorting, and everything between them is in its final place.
_Split = Callable[[List[Any], int, int], Tuple[int, int]]

_INSERTION_CUTOFF = 16  # introsort finishes ranges up to this size directly


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------

def _reject_nan(items: Sequence[Any], lo: int, hi: int) -> None:
    """Raise ValueError when items[lo..hi] holds a NaN, the value != itself."""
    for index in range(lo, hi + 1):
        if items[index] != items[index]:
            raise ValueError("NaN has no position in the order")


def _pick(choose_index: PivotRule, lo: int, hi: int) -> int:
    """Ask the pivot rule for a position, and check the answer."""
    index = choose_index(lo, hi)
    if not lo <= index <= hi:
        raise ValueError(f"pivot index {index} is outside {lo}..{hi}")
    return index


# --------------------------------------------------------------------------
# Partition steps
# --------------------------------------------------------------------------

def _partition_three_way(
    items: List[Any], lo: int, hi: int, pivot: Any
) -> Tuple[int, int]:
    """Rearrange items[lo..hi] into: smaller than pivot, equal, larger.

    Return (left_hi, right_lo), the borders just outside the equal block.
    """
    first_equal = lo   # items[lo:first_equal] are smaller than the pivot
    scan = lo          # items[first_equal:scan] are equal to the pivot
    last_unread = hi   # items[last_unread + 1:hi + 1] are larger
    while scan <= last_unread:
        value = items[scan]
        if value < pivot:
            items[scan], items[first_equal] = items[first_equal], value
            first_equal += 1
            scan += 1
        elif value > pivot:
            # The value that arrives from the right is unread, so scan stays.
            items[scan], items[last_unread] = items[last_unread], value
            last_unread -= 1
        else:
            scan += 1
    return first_equal - 1, last_unread + 1


def _partition_hoare(items: List[Any], lo: int, hi: int) -> Tuple[int, int]:
    """Partition items[lo..hi] around the value at lo with two pointers.

    Afterwards no value in items[lo..j] is larger than any value in
    items[j+1..hi]. The pivot sits at lo, which guarantees lo <= j < hi, so
    both sides are non-empty and the sort makes progress.
    """
    pivot = items[lo]
    i, j = lo - 1, hi + 1
    while True:
        i += 1
        while items[i] < pivot:
            i += 1
        j -= 1
        while items[j] > pivot:
            j -= 1
        if i >= j:
            return j, j + 1
        items[i], items[j] = items[j], items[i]


# --------------------------------------------------------------------------
# Shared driver
# --------------------------------------------------------------------------

def _sort_range(items: List[Any], lo: int, hi: int, split: _Split) -> None:
    """Sort items[lo..hi] in place with the given partition step."""
    pending: List[Tuple[int, int]] = []
    while True:
        while lo < hi:
            left_hi, right_lo = split(items, lo, hi)
            if left_hi - lo < hi - right_lo:   # the left side is smaller
                pending.append((right_lo, hi))
                hi = left_hi
            else:
                pending.append((lo, left_hi))
                lo = right_lo
        if not pending:
            return
        lo, hi = pending.pop()


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------

def quicksort_in_place(
    items: List[Number], choose_index: Optional[PivotRule] = None
) -> None:
    """Sort items in ascending order in place, and return nothing.

    The default pivot is a random position. Expected time is O(n log n) for
    every input, and extra memory is O(log n).
    """
    quicksort_range(items, 0, len(items) - 1, choose_index)


def quicksort(
    values: Sequence[Number], choose_index: Optional[PivotRule] = None
) -> List[Number]:
    """Return a new ascending list and leave the input unchanged."""
    result = list(values)
    quicksort_in_place(result, choose_index)
    return result


# --------------------------------------------------------------------------
# Variant 1: sort only items[lo..hi], both ends included
# --------------------------------------------------------------------------

def quicksort_range(
    items: List[Number],
    lo: int,
    hi: int,
    choose_index: Optional[PivotRule] = None,
) -> None:
    """Sort items[lo..hi] in place. The empty range has lo == hi + 1."""
    for bound in (lo, hi):
        if isinstance(bound, bool) or not isinstance(bound, int):
            raise ValueError("range bounds must be integers")
    if lo < 0 or hi >= len(items) or lo > hi + 1:
        raise ValueError(f"bad range {lo}..{hi} for length {len(items)}")
    _reject_nan(items, lo, hi)
    rule: PivotRule = random.randint if choose_index is None else choose_index

    def split(data: List[Any], left: int, right: int) -> Tuple[int, int]:
        pivot = data[_pick(rule, left, right)]
        return _partition_three_way(data, left, right, pivot)

    _sort_range(items, lo, hi, split)


# --------------------------------------------------------------------------
# Variant 2: Hoare's two-way partition
# --------------------------------------------------------------------------

def quicksort_hoare(
    items: List[Number], choose_index: Optional[PivotRule] = None
) -> None:
    """Sort items in place with the two-pointer partition."""
    _reject_nan(items, 0, len(items) - 1)
    rule: PivotRule = random.randint if choose_index is None else choose_index

    def split(data: List[Any], left: int, right: int) -> Tuple[int, int]:
        index = _pick(rule, left, right)
        data[left], data[index] = data[index], data[left]
        return _partition_hoare(data, left, right)

    _sort_range(items, 0, len(items) - 1, split)


# --------------------------------------------------------------------------
# Variant 3: introsort, with worst-case O(n log n) time
# --------------------------------------------------------------------------

def _insertion_sort(items: List[Any], lo: int, hi: int) -> None:
    """Sort a short range items[lo..hi] by shifting larger values right."""
    for index in range(lo + 1, hi + 1):
        value = items[index]
        hole = index
        while hole > lo and items[hole - 1] > value:
            items[hole] = items[hole - 1]
            hole -= 1
        items[hole] = value


def _heap_sort(items: List[Any], lo: int, hi: int) -> None:
    """Sort items[lo..hi] with a max-heap whose root is stored at lo."""

    def sift_down(root: int, size: int) -> None:
        value = items[lo + root]
        while True:
            child = 2 * root + 1
            if child >= size:
                break
            if child + 1 < size and items[lo + child] < items[lo + child + 1]:
                child += 1
            if not value < items[lo + child]:
                break
            items[lo + root] = items[lo + child]
            root = child
        items[lo + root] = value

    size = hi - lo + 1
    for root in range(size // 2 - 1, -1, -1):
        sift_down(root, size)
    for last in range(size - 1, 0, -1):
        items[lo], items[lo + last] = items[lo + last], items[lo]
        sift_down(0, last)


def _median_of_three(first: Any, middle: Any, last: Any) -> Any:
    """Return the median of three values."""
    if middle < first:
        first, middle = middle, first
    if last < middle:
        middle = first if last < first else last
    return middle


def introsort(items: List[Number]) -> None:
    """Sort items in place in worst-case O(n log n) time.

    Each range carries a budget of partition rounds. A range that spends its
    whole budget goes to heap sort, so bad pivots cannot cost O(n^2).
    """
    n = len(items)
    _reject_nan(items, 0, n - 1)
    lo, hi = 0, n - 1
    budget = 2 * n.bit_length()   # about 2 * log2(n) rounds
    pending: List[Tuple[int, int, int]] = []
    while True:
        while hi - lo + 1 > _INSERTION_CUTOFF:
            if budget == 0:
                _heap_sort(items, lo, hi)
                break
            budget -= 1
            middle = lo + (hi - lo) // 2
            pivot = _median_of_three(items[lo], items[middle], items[hi])
            left_hi, right_lo = _partition_three_way(items, lo, hi, pivot)
            if left_hi - lo < hi - right_lo:
                pending.append((right_lo, hi, budget))
                hi = left_hi
            else:
                pending.append((lo, left_hi, budget))
                lo = right_lo
        else:
            # The loop ended without a break, so the range is short.
            _insertion_sort(items, lo, hi)
        if not pending:
            return
        lo, hi, budget = pending.pop()


# --------------------------------------------------------------------------
# Variant 4: stable quicksort by key, with O(n) extra memory
# --------------------------------------------------------------------------

def quicksort_stable(
    records: Sequence[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
    choose_index: Optional[PivotRule] = None,
) -> List[T]:
    """Return the records ordered by key. Ties keep their input order.

    With reverse=True the keys descend, and ties still keep their input order.
    """
    rule: PivotRule = random.randint if choose_index is None else choose_index
    keyed = [(record if key is None else key(record), record)
             for record in records]
    for value, _ in keyed:
        if value != value:
            raise ValueError("NaN has no position in the order")

    result: List[T] = []
    # The top bucket holds the next output records. The flag says whether all
    # keys in the bucket are already known to be equal.
    pending: List[Tuple[List[Tuple[Any, T]], bool]] = [(keyed, False)]
    while pending:
        bucket, finished = pending.pop()
        if finished or len(bucket) <= 1:
            result.extend(record for _, record in bucket)
            continue
        pivot = bucket[_pick(rule, 0, len(bucket) - 1)][0]
        smaller: List[Tuple[Any, T]] = []
        equal: List[Tuple[Any, T]] = []
        larger: List[Tuple[Any, T]] = []
        # One left-to-right pass keeps the input order inside each bucket.
        for pair in bucket:
            if pair[0] < pivot:
                smaller.append(pair)
            elif pair[0] > pivot:
                larger.append(pair)
            else:
                equal.append(pair)
        first, last = (larger, smaller) if reverse else (smaller, larger)
        pending.extend(((last, False), (equal, True), (first, False)))
    return result
