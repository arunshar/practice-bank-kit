"""Reference solution for m060: count distinct values in a sorted array."""
from __future__ import annotations

from collections import deque
from typing import Any, Deque, List, Sequence, Tuple


def count_distinct(nums: Sequence[Any]) -> int:
    """Return the number of different values in the sorted sequence nums.

    Return 0 for an empty sequence.
    """
    count = 0
    previous = None  # only compared after count > 0, so None is a safe value
    for value in nums:
        if count == 0 or value != previous:
            count += 1
            previous = value
    return count


def _run_end(nums: Sequence[Any], start: int, value: Any) -> int:
    """Return the first index after start whose element differs from value.

    Return len(nums) when there is none. nums[start] must equal value.
    """
    n = len(nums)
    # Phase 1: jump ahead with doubling steps while the value stays the same.
    same, step = start, 1
    while same + step < n and nums[same + step] == value:
        same += step
        step *= 2
    # Phase 2: binary search. Invariant: nums[same] equals value, and
    # position different either holds another value or is the array end.
    different = min(same + step, n)
    while different - same > 1:
        mid = (same + different) // 2
        if nums[mid] == value:
            same = mid
        else:
            different = mid
    return different


def count_distinct_large(nums: Sequence[Any]) -> int:
    """Return the number of different values in the sorted sequence nums.

    Read far fewer than len(nums) positions when few values are different.
    Use only len(nums) and nums[i] with 0 <= i < len(nums).
    Return 0 for an empty sequence.
    """
    count = 0
    start = 0
    while start < len(nums):
        count += 1  # start is the first position of a new value
        start = _run_end(nums, start, nums[start])
    return count


def count_distinct_large_alt(nums: Sequence[Any]) -> int:
    """Return the same result as count_distinct_large by a different method.

    The input rules and the read targets are the same.
    """
    n = len(nums)
    if n < 2:
        return n
    first, last = nums[0], nums[n - 1]
    # Count the borders between neighbors, not the values. Two halves share
    # the position mid, and every border lies in exactly one half.
    borders = 0
    # Each entry is (lo, hi, nums[lo], nums[hi]) with two different end values.
    queue: Deque[Tuple[int, int, Any, Any]] = deque()
    if first != last:
        queue.append((0, n - 1, first, last))
    while queue:
        lo, hi, low_value, high_value = queue.popleft()
        if hi - lo == 1:
            borders += 1
            continue
        mid = (lo + hi) // 2
        middle = nums[mid]
        # A range with equal ends is constant, so it holds no border.
        if low_value != middle:
            queue.append((lo, mid, low_value, middle))
        if middle != high_value:
            queue.append((mid, hi, middle, high_value))
    return borders + 1


def distinct_runs(nums: Sequence[Any]) -> List[Tuple[Any, int]]:
    """Return (value, count) for each different value, in array order.

    The input rules and the read targets match count_distinct_large.
    Return an empty list for an empty sequence.
    """
    runs: List[Tuple[Any, int]] = []
    start = 0
    while start < len(nums):
        value = nums[start]
        end = _run_end(nums, start, value)
        runs.append((value, end - start))
        start = end
    return runs


def count_distinct_in_pieces(pieces: Sequence[Sequence[Any]]) -> int:
    """Return the number of different values in all the pieces together.

    The pieces, joined in order, form one sorted sequence. A piece may be empty.
    """
    total = 0
    previous_last = None  # only compared after total > 0
    for piece in pieces:
        if len(piece) == 0:
            continue
        # The first value may continue the last value of the piece before it.
        if total > 0 and piece[0] == previous_last:
            total -= 1
        total += count_distinct_large(piece)
        previous_last = piece[len(piece) - 1]
    return total
