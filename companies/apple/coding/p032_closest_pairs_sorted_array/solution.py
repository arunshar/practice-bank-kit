"""p032: K closest value pairs in a sorted array."""

from __future__ import annotations

import heapq
import math
import re
from typing import List, Sequence, Tuple, Union

Number = Union[int, float]
Pair = Tuple[Number, Number]


def _check_k(k: int) -> None:
    if not isinstance(k, int) or isinstance(k, bool) or k < 0:
        raise ValueError("k must be an integer that is at least 0")


def _check_sorted(nums: Sequence[Number]) -> None:
    for value in nums:
        # NaN and infinity would make some distances undefined.
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("every number must be finite")
    for i in range(len(nums) - 1):
        if nums[i] > nums[i + 1]:
            raise ValueError("nums must be sorted in non-decreasing order")


def k_closest_pairs(nums: Sequence[Number], k: int) -> List[Pair]:
    """Return the k pairs (nums[i], nums[j]), i < j, with the smallest distances.

    Pairs are ordered by distance, then by i, then by j. A position may appear
    in several pairs. If fewer than k pairs exist, return all of them. Raise
    ValueError for a bad k, for unsorted input and for a non-finite number.
    """
    _check_k(k)
    _check_sorted(nums)
    n = len(nums)
    if k == 0:
        return []

    # Row i is (i, i+1), (i, i+2), ... and its distances never decrease.
    # The heap holds the first unused pair of every row.
    heap = [(nums[i + 1] - nums[i], i, i + 1) for i in range(n - 1)]
    heapq.heapify(heap)

    result: List[Pair] = []
    while heap and len(result) < k:
        _, i, j = heap[0]
        result.append((nums[i], nums[j]))
        if j + 1 < n:
            # One combined pop and push is cheaper than two heap operations.
            heapq.heapreplace(heap, (nums[j + 1] - nums[i], i, j + 1))
        else:
            heapq.heappop(heap)
    return result


def k_closest_adjacent_pairs(nums: Sequence[Number], k: int) -> List[Pair]:
    """Return the k closest pairs of neighboring positions (i, i + 1).

    Pairs are ordered by distance, then by i. If fewer than k such pairs exist,
    return all of them. Raise ValueError for the same bad input as
    k_closest_pairs.
    """
    _check_k(k)
    _check_sorted(nums)
    gaps = ((nums[i + 1] - nums[i], i) for i in range(len(nums) - 1))
    return [(nums[i], nums[i + 1]) for _, i in heapq.nsmallest(k, gaps)]


def disjoint_pairs_min_total(nums: Sequence[Number], k: int) -> List[Pair]:
    """Return k pairs that share no position and have the smallest total distance.

    Pairs are listed from left to right. Any choice with the smallest total is
    valid. If k is above len(nums) // 2, return len(nums) // 2 pairs. Raise
    ValueError for the same bad input as k_closest_pairs.
    """
    _check_k(k)
    _check_sorted(nums)
    n = len(nums)
    k = min(k, n // 2)

    # previous[p] is the smallest total for c - 1 pairs among the first p numbers.
    # Some best answer uses neighboring positions only (see solution.md).
    previous: List[Number] = [0] * (n + 1)
    used_last = [bytearray(n + 1) for _ in range(k + 1)]
    for c in range(1, k + 1):
        current: List[Number] = [math.inf] * (n + 1)
        for p in range(2 * c, n + 1):  # c pairs need 2 * c numbers
            take = previous[p - 2] + (nums[p - 1] - nums[p - 2])
            # With exactly 2 * c numbers, every one of them must be used. The test
            # also keeps a float total that overflows to infinity on the right path.
            if p == 2 * c or take < current[p - 1]:
                current[p] = take
                used_last[c][p] = 1
            else:
                current[p] = current[p - 1]
        previous = current

    # Walk back from the full problem and collect the pairs that were taken.
    result: List[Pair] = []
    c, p = k, n
    while c > 0:
        if used_last[c][p]:
            result.append((nums[p - 2], nums[p - 1]))
            c -= 1
            p -= 2
        else:
            p -= 1
    result.reverse()
    return result


def disjoint_pairs_closest_first(nums: Sequence[Number], k: int) -> List[Pair]:
    """Return k pairs by repeatedly taking the closest pair of unused positions.

    After each step, both positions of the pair are used up. Ties go to the
    smaller i and then to the smaller j. Pairs are listed in the order in which
    they were taken. If k is above len(nums) // 2, return len(nums) // 2 pairs.
    Raise ValueError for the same bad input as k_closest_pairs.
    """
    _check_k(k)
    _check_sorted(nums)
    n = len(nums)
    # Linked list over the unused positions. Here -1 and n mean "no neighbor".
    left = [i - 1 for i in range(n)]
    right = [i + 1 for i in range(n)]
    used = [False] * n

    heap = [(nums[i + 1] - nums[i], i, i + 1) for i in range(n - 1)]
    heapq.heapify(heap)
    result: List[Pair] = []
    while heap and len(result) < k:
        _, i, j = heapq.heappop(heap)
        if used[i] or used[j]:
            continue  # an earlier step took one of the two positions
        used[i] = used[j] = True
        result.append((nums[i], nums[j]))
        before, after = left[i], right[j]
        if before >= 0:
            right[before] = after
        if after < n:
            left[after] = before
        if before >= 0 and after < n:
            heapq.heappush(heap, (nums[after] - nums[before], before, after))
    return result


def kth_smallest_distance(nums: Sequence[int], k: int) -> int:
    """Return the distance of the k-th closest pair, where k counts from 1.

    All pairs of positions i < j count, as in k_closest_pairs. Raise ValueError
    if nums is unsorted or holds a value that is not an integer, or if k is not
    between 1 and the number of pairs.
    """
    _check_k(k)
    if any(not isinstance(v, int) or isinstance(v, bool) for v in nums):
        raise ValueError("every number must be an integer")
    _check_sorted(nums)
    n = len(nums)
    if not 1 <= k <= n * (n - 1) // 2:
        raise ValueError("k must be between 1 and the number of pairs")

    low, high = 0, nums[-1] - nums[0]
    while low < high:
        middle = (low + high) // 2
        # Count the pairs with distance <= middle. start only moves right.
        count = start = 0
        for j in range(n):
            while nums[j] - nums[start] > middle:
                start += 1
            count += j - start
        if count >= k:
            high = middle
        else:
            low = middle + 1
    return low


def solve_text(text: str) -> str:
    """Solve the base problem for text input and return the text output.

    The input is "n k" followed by n integers. The output has one "left right"
    line per pair, with no newline at the end. Raise ValueError if a token is
    not an integer in ASCII digits or if the count of numbers is not n.
    """
    tokens = text.split()
    if any(re.fullmatch(r"[+-]?[0-9]+", token) is None for token in tokens):
        raise ValueError("every token must be an integer")
    if len(tokens) < 2:
        raise ValueError("the input must start with n and k")
    n, k, *nums = map(int, tokens)
    if n != len(nums):
        raise ValueError("the input must hold exactly n numbers")
    return "\n".join(f"{a} {b}" for a, b in k_closest_pairs(nums, k))
