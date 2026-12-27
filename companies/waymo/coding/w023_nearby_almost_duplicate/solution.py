"""Nearby indices with nearby values (w023)."""

from __future__ import annotations

import math
from bisect import bisect_left, insort
from collections.abc import Sequence


def _is_int(value: object) -> bool:
    """Accept int but not bool, because bool is a subclass of int."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_limit(name: str, limit: object) -> None:
    if not _is_int(limit) or limit < 0:
        raise ValueError(f"{name} must be an integer that is zero or larger")


def _check_ints(nums: Sequence[int]) -> None:
    if not all(_is_int(value) for value in nums):
        raise ValueError("every value must be an integer")


def has_nearby_similar_pair(
    nums: Sequence[int], index_diff: int, value_diff: int
) -> bool:
    """Return True if two different positions are close in index and in value.

    Positions i and j match when abs(i - j) <= index_diff and
    abs(nums[i] - nums[j]) <= value_diff. Raise ValueError for a negative or
    non-integer limit and for a non-integer value.
    """
    return find_nearby_similar_pair(nums, index_diff, value_diff) is not None


def has_nearby_similar_reals(
    nums: Sequence[int] | Sequence[float], index_diff: int, value_diff: float
) -> bool:
    """Return the same answer as has_nearby_similar_pair, for real numbers.

    nums holds only ints or only finite floats, and value_diff is a finite
    int or float. Raise ValueError for any other value, for a mixed array and
    for a negative limit.
    """
    _check_limit("index_diff", index_diff)
    if not _is_int(value_diff) and not (
        isinstance(value_diff, float) and math.isfinite(value_diff)
    ):
        raise ValueError("value_diff must be a finite number")
    if value_diff < 0:
        raise ValueError("value_diff must be zero or larger")
    all_ints = all(_is_int(value) for value in nums)
    all_floats = all(isinstance(v, float) and math.isfinite(v) for v in nums)
    if not (all_ints or all_floats):
        raise ValueError("values must be all ints or all finite floats")

    window: list[float] = []  # the last index_diff values, in sorted order
    for j, value in enumerate(nums):
        if j > index_diff:
            window.pop(bisect_left(window, nums[j - index_diff - 1]))
        # Only the closest value on each side can matter.
        place = bisect_left(window, value)
        if place < len(window) and window[place] - value <= value_diff:
            return True
        if place > 0 and value - window[place - 1] <= value_diff:
            return True
        insort(window, value)
    return False


def find_nearby_similar_pair(
    nums: Sequence[int], index_diff: int, value_diff: int
) -> tuple[int, int] | None:
    """Return positions (i, j) of one matching pair, or None if there is none.

    A pair matches when i < j, j - i <= index_diff and
    abs(nums[i] - nums[j]) <= value_diff. Among all matches, return the one
    with the smallest j, and then with the largest i. Raise ValueError for a
    negative or non-integer limit and for a non-integer value.
    """
    _check_limit("index_diff", index_diff)
    _check_limit("value_diff", value_diff)
    _check_ints(nums)

    # Two integers in one bucket of this width differ by at most value_diff.
    width = value_diff + 1
    # Bucket id -> index of the only recent value in that bucket. One slot is
    # enough, because a second value in the same bucket ends the search.
    index_in_bucket: dict[int, int] = {}

    for j, value in enumerate(nums):
        # Drop the index that is now too far away, before looking for a match.
        if j > index_diff:
            del index_in_bucket[nums[j - index_diff - 1] // width]

        bucket = value // width  # Python's // rounds toward minus infinity
        best = -1
        for candidate in (bucket - 1, bucket, bucket + 1):
            i = index_in_bucket.get(candidate)
            if i is not None and abs(nums[i] - value) <= value_diff:
                best = max(best, i)
        if best >= 0:
            return best, j
        index_in_bucket[bucket] = j
    return None


def has_similar_pair(nums: Sequence[int], value_diff: int) -> bool:
    """Return True if any two different positions hold similar values.

    Values a and b are similar when abs(a - b) <= value_diff. There is no
    limit on the distance between the positions. Raise ValueError for a
    negative or non-integer limit and for a non-integer value.
    """
    _check_limit("value_diff", value_diff)
    _check_ints(nums)
    ordered = sorted(nums)
    # The smallest gap in sorted order is always between two neighbors.
    return any(b - a <= value_diff for a, b in zip(ordered, ordered[1:]))
