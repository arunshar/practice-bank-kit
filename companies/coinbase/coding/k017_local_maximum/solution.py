"""Reference solution for k017: find a local maximum in an array."""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple


def _require_values(nums: Sequence[int]) -> None:
    if len(nums) == 0:
        raise ValueError("the input must hold at least one value")


def find_local_maximum(nums: Sequence[int]) -> int:
    """Return any index whose value is strictly larger than each neighbor.

    The first and last positions count, and a missing neighbor is ignored.
    If adjacent values can be equal, return any index whose value is at least as
    large as each neighbor. Raise ValueError when nums is empty.
    """
    _require_values(nums)
    lo, hi = 0, len(nums) - 1
    # Invariant: the value just left of lo is smaller than nums[lo], and the value
    # just right of hi is not larger than nums[hi]. Missing values satisfy both.
    while lo < hi:
        mid = (lo + hi) // 2  # mid < hi, so mid + 1 is a valid index
        if nums[mid] < nums[mid + 1]:
            lo = mid + 1  # the values rise to the right
        else:
            hi = mid  # no rise to the right, and mid may be the answer
    return lo


def local_maximum_value(nums: Sequence[int]) -> int:
    """Return the value at an index that find_local_maximum may return.

    Raise ValueError when nums is empty.
    """
    return nums[find_local_maximum(nums)]


def find_all_local_maxima(nums: Sequence[int], count_ends: bool = True) -> List[int]:
    """Return every index whose value is strictly larger than each neighbor.

    The indices are in increasing order, and the list may be empty. A missing
    neighbor is ignored. When count_ends is False, the first and last positions
    never count. Raise ValueError when nums is empty.
    """
    _require_values(nums)
    last = len(nums) - 1
    candidates = range(len(nums)) if count_ends else range(1, last)
    return [
        i
        for i in candidates
        if (i == 0 or nums[i - 1] < nums[i]) and (i == last or nums[i] > nums[i + 1])
    ]


def find_first_local_maximum(nums: Sequence[int]) -> Optional[int]:
    """Return the smallest index whose value is strictly larger than each neighbor.

    A missing neighbor is ignored. Return None when no such index exists.
    Raise ValueError when nums is empty.
    """
    _require_values(nums)
    came_up = True  # index 0 has no left neighbor that could rule it out
    for i in range(len(nums) - 1):
        if came_up and nums[i] > nums[i + 1]:
            return i
        came_up = nums[i] < nums[i + 1]
    return len(nums) - 1 if came_up else None


def find_flat_tops(nums: Sequence[int]) -> List[Tuple[int, int]]:
    """Return (first, last) for every longest run of equal values that is a top.

    A run is a top when the values just outside it are strictly smaller. A missing
    neighbor is ignored, and a run of one value counts. The pairs are in increasing
    order. Raise ValueError when nums is empty.
    """
    _require_values(nums)
    tops = []
    start, n = 0, len(nums)
    while start < n:
        end = start
        while end + 1 < n and nums[end + 1] == nums[start]:
            end += 1
        left_ok = start == 0 or nums[start - 1] < nums[start]
        right_ok = end == n - 1 or nums[end + 1] < nums[end]
        if left_ok and right_ok:
            tops.append((start, end))
        start = end + 1
    return tops


def find_local_minimum(nums: Sequence[int]) -> int:
    """Return any index whose value is strictly smaller than each neighbor.

    The first and last positions count, and a missing neighbor is ignored.
    If adjacent values can be equal, return any index whose value is at most as
    large as each neighbor. Raise ValueError when nums is empty.
    """
    _require_values(nums)
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] > nums[mid + 1]:
            lo = mid + 1
        else:
            hi = mid
    return lo
