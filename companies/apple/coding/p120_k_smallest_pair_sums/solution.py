"""p120: pairs with the smallest sums from two sorted arrays, and three variants."""

import heapq
from collections.abc import Iterator, Sequence
from itertools import islice


def k_smallest_pairs(nums1: Sequence[int], nums2: Sequence[int], k: int) -> list[list[int]]:
    """Return the k pairs [u, v] with the smallest sums, u from nums1, v from nums2.

    Smaller sums come first, and the smaller u comes first when sums are equal.
    Both inputs are sorted from small to large, which the caller guarantees.
    Return every pair when there are fewer than k. Raise ValueError when k is not
    an integer of at least 1.
    """
    _check_k(k)
    return [[u, v] for u, v in islice(pairs_by_sum(nums1, nums2), k)]


def pairs_by_sum(nums1: Sequence[int], nums2: Sequence[int]) -> Iterator[tuple[int, int]]:
    """Variant 1: yield every pair (u, v) in the order of k_smallest_pairs.

    The caller may stop at any time, so the work must depend on the number of
    pairs taken and not on the lengths of the inputs.
    """
    if not nums1 or not nums2:
        return
    # Row i holds nums1[i] + nums2[0], nums1[i] + nums2[1], ... in rising order.
    heap = [(nums1[0] + nums2[0], 0, 0)]  # (sum, index in nums1, index in nums2)
    while heap:
        _, i, j = heapq.heappop(heap)
        yield nums1[i], nums2[j]
        if j + 1 < len(nums2):
            heapq.heappush(heap, (nums1[i] + nums2[j + 1], i, j + 1))
        # Row i + 1 cannot start below row i, so it joins only after the first
        # entry of row i has left. Each pair then enters the heap exactly once.
        if j == 0 and i + 1 < len(nums1):
            heapq.heappush(heap, (nums1[i + 1] + nums2[0], i + 1, 0))


def kth_smallest_sum(nums1: Sequence[int], nums2: Sequence[int], k: int) -> int:
    """Variant 2: return the sum at position k, counted from 1, in ascending order.

    Each pair of positions counts once. Both inputs are sorted integers. Raise
    ValueError when k is not an integer from 1 to len(nums1) * len(nums2).
    """
    _check_k(k)
    if k > len(nums1) * len(nums2):
        raise ValueError("k must not be larger than the number of pairs")
    low, high = nums1[0] + nums2[0], nums1[-1] + nums2[-1]
    # Find the smallest limit that at least k sums do not exceed.
    while low < high:
        mid = (low + high) // 2  # floor division, also below zero
        if _count_at_most(nums1, nums2, mid) >= k:
            high = mid
        else:
            low = mid + 1
    return low


def k_smallest_sums(arrays: Sequence[Sequence[int]], k: int) -> list[int]:
    """Variant 3: return, ascending, the k smallest sums with one element per array.

    Every choice of positions counts once. Return all sums when there are fewer
    than k. Raise ValueError when arrays is empty or k is not an integer of at
    least 1.
    """
    _check_k(k)
    if not arrays:
        raise ValueError("at least one array is needed")
    sums = list(arrays[0][:k])
    for nums in arrays[1:]:
        # A partial sum outside the k smallest cannot be needed for the answer.
        sums = [u + v for u, v in islice(pairs_by_sum(sums, nums), k)]
    return sums


def _count_at_most(nums1: Sequence[int], nums2: Sequence[int], limit: int) -> int:
    """Return how many pairs have a sum of at most limit."""
    count = 0
    j = len(nums2)  # nums2[:j] holds the partners that fit the current u
    for u in nums1:
        while j > 0 and u + nums2[j - 1] > limit:
            j -= 1
        if j == 0:
            break
        count += j
    return count


def _check_k(k: int) -> None:
    """Raise ValueError unless k is an integer (no boolean) of at least 1."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer of at least 1")
