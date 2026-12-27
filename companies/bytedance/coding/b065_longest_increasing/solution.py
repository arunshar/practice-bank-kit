"""b065: longest increasing subsequence, with two solutions and six variants.

Every function uses loops only, so a long input cannot hit the recursion limit.
No function changes the caller's list.
"""

from bisect import bisect_left, bisect_right
from typing import Iterable, List, Sequence


def _first_at_least(sorted_values: Sequence[int], target: int) -> int:
    """Return the first index whose value is >= target, or the length if none is.

    This is the same rule as bisect.bisect_left. It is written out here because
    an interviewer may ask for the binary search by hand.
    """
    low, high = 0, len(sorted_values)
    while low < high:  # The answer is always inside [low, high].
        middle = (low + high) // 2
        if sorted_values[middle] < target:
            low = middle + 1
        else:
            high = middle
    return low


def lis_length(nums: Sequence[int]) -> int:
    """Fast solution: O(n log n) time and O(n) memory.

    tails[i] is the smallest last value of any strictly increasing
    subsequence of length i + 1 among the values read so far.
    """
    tails: List[int] = []
    for value in nums:
        slot = _first_at_least(tails, value)
        if slot == len(tails):
            tails.append(value)  # value extends the longest one so far.
        else:
            tails[slot] = value  # The same length now ends in a value <= the old one.
    return len(tails)


def lis_length_dp(nums: Sequence[int]) -> int:
    """Dynamic programming solution: O(n^2) time and O(n) memory.

    best[i] is the length of the longest strictly increasing subsequence
    that ends exactly at index i.
    """
    best = [1] * len(nums)  # Each value alone has length 1.
    for i, value in enumerate(nums):
        for j in range(i):
            if nums[j] < value and best[j] + 1 > best[i]:
                best[i] = best[j] + 1
    return max(best, default=0)


def longest_increasing_subsequence(nums: Sequence[int]) -> List[int]:
    """Variant 1: return one longest subsequence in O(n log n) time."""
    tails: List[int] = []
    tail_index: List[int] = []  # tail_index[i] is the position of tails[i] in nums.
    previous: List[int] = []  # previous[i] is the kept index before i, or -1.
    for index, value in enumerate(nums):
        slot = bisect_left(tails, value)
        previous.append(tail_index[slot - 1] if slot > 0 else -1)
        if slot == len(tails):
            tails.append(value)
            tail_index.append(index)
        else:
            tails[slot] = value
            tail_index[slot] = index

    # Walk back from the end of a longest subsequence.
    kept: List[int] = []
    index = tail_index[-1] if tail_index else -1
    while index != -1:
        kept.append(nums[index])
        index = previous[index]
    kept.reverse()
    return kept


def longest_non_decreasing_length(nums: Sequence[int]) -> int:
    """Variant 2: equal neighbors are allowed. O(n log n) time."""
    tails: List[int] = []
    for value in nums:
        # An equal value may be extended, so replace the first strictly larger one.
        slot = bisect_right(tails, value)
        if slot == len(tails):
            tails.append(value)
        else:
            tails[slot] = value
    return len(tails)


def lengths_ending_at_each(nums: Sequence[int]) -> List[int]:
    """Variant 3: the best length ending at every index. O(n log n) time.

    This is the best array of lis_length_dp, computed with the tails list.
    """
    tails: List[int] = []
    lengths: List[int] = []
    for value in nums:
        slot = bisect_left(tails, value)
        if slot == len(tails):
            tails.append(value)
        else:
            tails[slot] = value
        lengths.append(slot + 1)
    return lengths


def count_longest(nums: Sequence[int]) -> int:
    """Variant 4: count the longest subsequences by position. O(n^2) time."""
    if not nums:
        return 1  # Keeping nothing is the only choice.
    best = [1] * len(nums)
    ways = [1] * len(nums)  # ways[i] counts the longest choices that end at i.
    for i, value in enumerate(nums):
        for j in range(i):
            if nums[j] >= value:
                continue
            if best[j] + 1 > best[i]:
                best[i] = best[j] + 1
                ways[i] = ways[j]
            elif best[j] + 1 == best[i]:
                ways[i] += ways[j]
    longest = max(best)
    return sum(way for length, way in zip(best, ways) if length == longest)


def largest_increasing_sum(nums: Sequence[int]) -> int:
    """Variant 5: the largest sum of a strictly increasing choice. O(n^2) time."""
    best_sum = list(nums)  # best_sum[i] is the largest sum that ends at index i.
    for i, value in enumerate(nums):
        for j in range(i):
            if nums[j] < value:
                best_sum[i] = max(best_sum[i], best_sum[j] + value)
    return max(0, max(best_sum, default=0))  # Keeping nothing has sum 0.


def reaches_length(values: Iterable[int], k: int) -> bool:
    """Variant 6: does the stream hold an increasing subsequence of length k?

    Uses O(k) memory and O(log(k + 1)) time per value read. It stops at the first
    value that completes length k.
    """
    if k < 0:
        raise ValueError("k must not be negative")
    if k == 0:
        return True
    tails: List[int] = []
    for value in values:
        slot = bisect_left(tails, value)
        if slot == len(tails):
            tails.append(value)
            if len(tails) == k:
                return True
        else:
            tails[slot] = value
    return False
