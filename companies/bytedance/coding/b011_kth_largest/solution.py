"""b011: k-th largest value without a heap.

The base answer is quickselect with a random pivot and a three-way partition.
Every routine sorts "from the large side", so rank k is index k - 1.
No routine here uses a heap.

Only the median-of-medians pivot recurses. Its depth is about log base 5 of n,
so Python's default recursion limit of 1000 is not a concern.
"""
from __future__ import annotations

import random
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

GROUP_SIZE = 5            # group width of the median-of-medians pivot rule
SCAN_BUDGET_FACTOR = 8    # random passes may scan at most this many times n
DEFAULT_MAX_RANGE = 10_000_000

PivotRule = Callable[[List[int], int, int], int]


def _check_rank(k: int, size: int) -> None:
    """Reject a rank that is not an integer in 1..size."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    if not 1 <= k <= size:
        raise ValueError(f"k must be between 1 and {size}, got {k}")


def _partition_descending(
    items: List[int], lo: int, hi: int, pivot: int
) -> Tuple[int, int]:
    """Rearrange items[lo..hi] into: larger than pivot, equal, smaller.

    Return the first and the last index of the equal block.
    """
    first_equal = lo      # items[lo:first_equal] are larger than the pivot
    scan = lo             # items[first_equal:scan] are equal to the pivot
    last_equal = hi       # items[last_equal + 1:hi + 1] are smaller
    while scan <= last_equal:
        value = items[scan]
        if value > pivot:
            items[scan], items[first_equal] = items[first_equal], value
            first_equal += 1
            scan += 1
        elif value < pivot:
            # The value that arrives from the right is unread, so scan stays.
            items[scan], items[last_equal] = items[last_equal], value
            last_equal -= 1
        else:
            scan += 1
    return first_equal, last_equal


def _select(
    items: List[int], lo: int, hi: int, target: int, choose_pivot: PivotRule
) -> int:
    """Return the value that descending order would put at index target.

    Requires lo <= target <= hi. It reorders items[lo..hi] in place so that
    everything left of target is at least as large as items[target].
    """
    while lo < hi:
        pivot = choose_pivot(items, lo, hi)
        first_equal, last_equal = _partition_descending(items, lo, hi, pivot)
        if target < first_equal:
            hi = first_equal - 1
        elif target > last_equal:
            lo = last_equal + 1
        else:
            return pivot
    return items[lo]


def _random_pivot_rule(rng: Optional[random.Random]) -> PivotRule:
    source = rng if rng is not None else random

    def choose(items: List[int], lo: int, hi: int) -> int:
        return items[source.randint(lo, hi)]

    return choose


def _median_of_medians(items: List[int], lo: int, hi: int) -> int:
    """Return a pivot with about 30 percent of items[lo..hi] on each side."""
    count = 0
    for start in range(lo, hi + 1, GROUP_SIZE):
        stop = min(start + GROUP_SIZE, hi + 1)
        items[start:stop] = sorted(items[start:stop], reverse=True)
        middle = start + (stop - start - 1) // 2
        # Collect the group medians at the front of the range.
        items[lo + count], items[middle] = items[middle], items[lo + count]
        count += 1
    return _select(
        items, lo, lo + count - 1, lo + (count - 1) // 2, _median_of_medians
    )


def find_kth_largest_in_place(
    nums: List[int], k: int, rng: Optional[random.Random] = None
) -> int:
    """Base answer with O(1) extra space. It reorders nums.

    Expected O(n) time and O(n^2) worst-case time. Afterwards nums[:k] holds
    k largest values and nums[k - 1] is the answer.
    """
    _check_rank(k, len(nums))
    return _select(nums, 0, len(nums) - 1, k - 1, _random_pivot_rule(rng))


def find_kth_largest(
    nums: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> int:
    """Base answer. It works on a copy, so the caller's array is unchanged."""
    return find_kth_largest_in_place(list(nums), k, rng)


def find_kth_largest_linear(nums: Sequence[int], k: int) -> int:
    """Worst-case O(n) time with the median-of-medians pivot."""
    _check_rank(k, len(nums))
    items = list(nums)
    return _select(items, 0, len(items) - 1, k - 1, _median_of_medians)


def find_kth_largest_introselect(
    nums: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> int:
    """Random pivots first, then median of medians after a scan budget.

    The random phase scans at most SCAN_BUDGET_FACTOR * n items in total, so
    the worst case is O(n) and the usual case is as fast as quickselect.
    """
    _check_rank(k, len(nums))
    items = list(nums)
    random_pivot = _random_pivot_rule(rng)
    remaining = SCAN_BUDGET_FACTOR * len(items)

    def choose(values: List[int], lo: int, hi: int) -> int:
        nonlocal remaining
        remaining -= hi - lo + 1
        if remaining >= 0:
            return random_pivot(values, lo, hi)
        return _median_of_medians(values, lo, hi)

    return _select(items, 0, len(items) - 1, k - 1, choose)


def top_k_largest(
    nums: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> List[int]:
    """Return k largest values in no particular order, in expected O(n)."""
    items = list(nums)
    find_kth_largest_in_place(items, k, rng)
    return items[:k]


def kth_largest_distinct(
    nums: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> int:
    """Return the k-th largest value when repeated values count once."""
    return find_kth_largest(list(set(nums)), k, rng)


def kth_largest_counting(
    nums: Sequence[int], k: int, max_range: int = DEFAULT_MAX_RANGE
) -> int:
    """Integers in a small range: O(n + R) time and O(R) space.

    R is max - min + 1. A range above max_range raises ValueError, because the
    counter array would use too much memory.
    """
    _check_rank(k, len(nums))
    low, high = min(nums), max(nums)
    size = high - low + 1
    if size > max_range:
        raise ValueError("the value range is too wide for counting")
    counts = [0] * size
    for value in nums:
        counts[value - low] += 1
    offset = size - 1
    seen = counts[offset]
    while seen < k:
        offset -= 1
        seen += counts[offset]
    return low + offset


def kth_largest_read_only(nums: Sequence[int], k: int) -> int:
    """Integers in a read-only array: O(1) extra space, O(n log R) time.

    It binary-searches the answer. The answer is the largest integer v such
    that at least k items are greater than or equal to v.
    """
    _check_rank(k, len(nums))
    low, high = min(nums), max(nums)
    while low < high:
        middle = low + (high - low + 1) // 2      # round up so low advances
        if sum(1 for value in nums if value >= middle) >= k:
            low = middle
        else:
            high = middle - 1
    return low


def kth_largest_stream(
    stream: Iterable[int], k: int, rng: Optional[random.Random] = None
) -> int:
    """One pass with at most 2k stored values and expected O(n) total time.

    When the buffer reaches 2k values, one selection keeps the k largest. That
    costs expected O(k) and it is paid for by the k arrivals before it.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")
    buffer: List[int] = []
    for value in stream:
        buffer.append(value)
        if len(buffer) == 2 * k:
            find_kth_largest_in_place(buffer, k, rng)
            del buffer[k:]
    return find_kth_largest_in_place(buffer, k, rng)
