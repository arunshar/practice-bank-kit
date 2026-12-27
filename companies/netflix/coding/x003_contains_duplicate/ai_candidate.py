"""Duplicate detection with optional index and value limits (x003).

Covers the base problem, its text-input form, and the variants that limit how far
apart two positions may be and how much their values may differ.
"""

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Sequence


def _is_int(value: object) -> bool:
    """Return True for a real int. bool is excluded."""
    return isinstance(value, int) and not isinstance(value, bool)


def _require_limit(limit: object, name: str) -> None:
    if not _is_int(limit) or limit < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _require_items(items: Sequence[str] | Sequence[int]) -> None:
    """Require a list made up entirely of strings or entirely of integers."""
    if isinstance(items, str):
        raise ValueError("items must be a list, not a single string")
    all_strings = all(isinstance(item, str) for item in items)
    if not all_strings and not all(_is_int(item) for item in items):
        raise ValueError("items must be all strings or all integers")


def contains_duplicate(items: Sequence[str] | Sequence[int]) -> bool:
    """Return True if any item appears at least twice."""
    _require_items(items)
    return len(set(items)) < len(items)


def answer_from_text(text: str) -> str:
    """Parse the count line and the names line, then answer "true" or "false"."""
    first, *rest = [line.strip(" \r") for line in text.split("\n")]
    if not (first.isascii() and first.isdigit()):
        raise ValueError("the first line must be a non-negative count")
    names = [name for name in rest[0].split(" ") if name] if rest else []
    if any(rest[1:]):
        raise ValueError("unexpected text after the names line")
    if len(names) != int(first):
        raise ValueError("the count does not match the number of names")
    return "true" if contains_duplicate(names) else "false"


def has_nearby_duplicate(
    items: Sequence[str] | Sequence[int], index_diff: int
) -> bool:
    """Return True if two equal items are at most index_diff positions apart.

    Uses a sliding window of recent items, so it runs in O(n) expected time.
    """
    _require_limit(index_diff, "index_diff")
    _require_items(items)

    window: set[str | int] = set()
    for j, item in enumerate(items):
        if item in window:
            return True
        window.add(item)
        if j > index_diff:
            window.remove(items[j - index_diff - 1])
    return False


def has_nearby_similar_pair(
    nums: Sequence[int], index_diff: int, value_diff: int
) -> bool:
    """Return True if two positions are within both the index and value limits."""
    return find_nearby_similar_pair(nums, index_diff, value_diff) is not None


def has_nearby_similar_reals(
    nums: Sequence[int] | Sequence[float], index_diff: int, value_diff: float
) -> bool:
    """Real-valued version of has_nearby_similar_pair.

    Keeps the recent values in sorted order and compares each new value with its
    closest neighbor on either side.
    """
    _require_limit(index_diff, "index_diff")
    if not _is_int(value_diff) and not (
        isinstance(value_diff, float) and math.isfinite(value_diff)
    ):
        raise ValueError("value_diff must be a finite number")
    if value_diff < 0:
        raise ValueError("value_diff must be non-negative")
    if not all(_is_int(v) for v in nums) and not all(
        isinstance(v, float) and math.isfinite(v) for v in nums
    ):
        raise ValueError("nums must be all integers or all finite floats")

    recent: list[float] = []
    for j, value in enumerate(nums):
        if j > index_diff:
            del recent[bisect_left(recent, nums[j - index_diff - 1])]
        pos = bisect_left(recent, value)
        if pos < len(recent) and recent[pos] - value <= value_diff:
            return True
        if pos > 0 and value - recent[pos - 1] <= value_diff:
            return True
        recent.insert(pos, value)
    return False


def find_nearby_similar_pair(
    nums: Sequence[int], index_diff: int, value_diff: int
) -> tuple[int, int] | None:
    """Return the positions (i, j) of a matching pair with i < j, or None.

    Values are grouped into buckets of width value_diff + 1. Two values in the
    same bucket always match, and values in adjacent buckets need a comparison.
    Runs in O(n) expected time.
    """
    _require_limit(index_diff, "index_diff")
    _require_limit(value_diff, "value_diff")
    if not all(_is_int(value) for value in nums):
        raise ValueError("nums must contain only integers")

    width = value_diff + 1
    buckets: dict[int, int] = {}
    for j, value in enumerate(nums):
        if j > index_diff:
            del buckets[nums[j - index_diff - 1] // width]

        bucket = value // width
        if bucket in buckets:
            return buckets[bucket], j
        for neighbor in (bucket - 1, bucket + 1):
            i = buckets.get(neighbor)
            if i is not None and abs(nums[i] - value) <= value_diff:
                return i, j
        buckets[bucket] = j
    return None


def has_similar_pair(nums: Sequence[int], value_diff: int) -> bool:
    """Return True if any two positions hold values within value_diff.

    After sorting, the closest pair is always adjacent, so this is O(n log n).
    """
    _require_limit(value_diff, "value_diff")
    if not all(isinstance(value, int) for value in nums):
        raise ValueError("nums must contain only integers")

    ordered = sorted(nums)
    return any(
        high - low <= value_diff for low, high in zip(ordered, ordered[1:])
    )
