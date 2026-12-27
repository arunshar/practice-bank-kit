"""s038: Fewest distinct values whose removal halves the array."""

from collections import Counter
from collections.abc import Sequence


def _half_rounded_up(length: int) -> int:
    """Smallest whole number of elements that is at least half of length."""
    return (length + 1) // 2


def _pick_values(nums: Sequence[int], target: int) -> list[int]:
    """Take values from most to least frequent until target elements are gone."""
    picked: list[int] = []
    removed = 0
    # most_common() sorts the distinct values by count, largest first.
    for value, count in Counter(nums).most_common():
        if removed >= target:
            break
        picked.append(value)
        removed += count
    return picked


def min_values_to_halve(nums: Sequence[int]) -> int:
    """Return the fewest distinct values whose full removal deletes at least
    half of nums. Half of an odd length is rounded up. Return 0 for empty nums.
    """
    return len(_pick_values(nums, _half_rounded_up(len(nums))))


def min_values_to_halve_linear(nums: Sequence[int]) -> int:
    """Return the same number as min_values_to_halve, in expected O(n) time."""
    counts = Counter(nums)
    # Bucket the values by count: how_many[c] values appear exactly c times.
    how_many = Counter(counts.values())
    remaining = _half_rounded_up(len(nums))
    picked = 0
    for count in range(max(how_many, default=0), 0, -1):
        if remaining <= 0:
            break
        # Take only as many values from this bucket as are still needed.
        needed = (remaining + count - 1) // count
        taken = min(needed, how_many[count])  # a missing count reads as 0
        picked += taken
        remaining -= taken * count
    return picked


def choose_values_to_halve(nums: Sequence[int]) -> list[int]:
    """Return one smallest list of distinct values whose full removal deletes
    at least half of nums. Any smallest set is valid, in any order.
    """
    return _pick_values(nums, _half_rounded_up(len(nums)))


def min_values_to_remove(nums: Sequence[int], target: int) -> int:
    """Return the fewest distinct values whose full removal deletes at least
    target elements. Raise ValueError unless 0 <= target <= len(nums).
    """
    if not 0 <= target <= len(nums):
        raise ValueError("target must be between 0 and the length of nums")
    return len(_pick_values(nums, target))
