"""u138: can range queries bring every number of an array down to zero?"""

import heapq
from typing import Sequence


def _check_int(value: int, lowest: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < lowest:
        raise ValueError(f"{name} must be an integer of at least {lowest}")


def _check_nums(nums: Sequence[int]) -> None:
    for value in nums:
        _check_int(value, 0, "every number in nums")


def _check_range(left: int, right: int, size: int) -> None:
    _check_int(left, 0, "a left end")
    _check_int(right, left, "a right end")
    if right >= size:
        raise ValueError("a right end must be a valid index of nums")


def _check_queries(queries: Sequence[Sequence[int]], size: int) -> None:
    for query in queries:
        if len(query) != 3:
            raise ValueError("every query must be [left, right, value]")
        left, right, value = query
        _check_range(left, right, size)
        _check_int(value, 0, "every query value")


def _enough(nums: Sequence[int], queries: Sequence[Sequence[int]], used: int) -> bool:
    """Say whether the first `used` queries can bring nums down to zero."""
    change = [0] * (len(nums) + 1)
    for i in range(used):
        left, right, value = queries[i]
        change[left] += value
        change[right + 1] -= value
    capacity = 0
    for need, step in zip(nums, change):
        capacity += step  # the total value of the used queries that cover this index
        if capacity < need:
            return False
    return True


def can_reach_zero(nums: Sequence[int], queries: Sequence[Sequence[int]]) -> bool:
    """Return True when all queries together can turn nums into zeros.

    Raise ValueError for a negative number, a bad range or a negative value.
    """
    _check_nums(nums)
    _check_queries(queries, len(nums))
    return _enough(nums, queries, len(queries))


def fewest_leading_queries(
    nums: Sequence[int], queries: Sequence[Sequence[int]]
) -> int:
    """Variant 1: Return the smallest k such that the first k queries are enough.

    Return -1 when all queries together are not enough. Raise ValueError for
    the same inputs as can_reach_zero.
    """
    _check_nums(nums)
    _check_queries(queries, len(nums))
    if not _enough(nums, queries, len(queries)):
        return -1
    low, high = 0, len(queries)  # high queries are always enough
    while low < high:
        middle = (low + high) // 2
        if _enough(nums, queries, middle):
            high = middle
        else:
            low = middle + 1
    return low


def fewest_leading_queries_second_method(
    nums: Sequence[int], queries: Sequence[Sequence[int]]
) -> int:
    """Return the same answer as fewest_leading_queries by a different method."""
    _check_nums(nums)
    _check_queries(queries, len(nums))
    change = [0] * (len(nums) + 1)
    capacity = 0
    used = 0
    for i, need in enumerate(nums):
        capacity += change[i]
        while capacity < need:
            if used == len(queries):
                return -1
            left, right, value = queries[used]
            used += 1
            if right < i:
                continue  # this range ended before index i, so it cannot help
            if left <= i:
                capacity += value
            else:
                change[left] += value
            change[right + 1] -= value
    return used


def most_removable_queries(
    nums: Sequence[int], ranges: Sequence[Sequence[int]]
) -> int:
    """Variant 2: Return how many ranges can be deleted at most.

    Each range [left, right] lowers every index inside it by 0 or 1, and the
    ranges that stay must still be enough. Return -1 when all of them together
    are not enough. Raise ValueError for a negative number or a bad range.
    """
    _check_nums(nums)
    for pair in ranges:
        if len(pair) != 2:
            raise ValueError("every range must be [left, right]")
        _check_range(pair[0], pair[1], len(nums))
    by_left = sorted(ranges, key=lambda pair: pair[0])
    change = [0] * (len(nums) + 1)
    capacity = kept = started = 0
    open_ends: list[int] = []  # negated right ends of ranges not kept so far
    for i, need in enumerate(nums):
        capacity += change[i]
        while started < len(by_left) and by_left[started][0] <= i:
            heapq.heappush(open_ends, -by_left[started][1])
            started += 1
        while capacity < need:
            if not open_ends or -open_ends[0] < i:
                return -1
            right = -heapq.heappop(open_ends)  # it reaches farthest to the right
            capacity += 1
            kept += 1
            change[right + 1] -= 1
    return len(ranges) - kept
