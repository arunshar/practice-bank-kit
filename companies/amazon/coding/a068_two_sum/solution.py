"""Reference solution for a068: Two Sum and the two-movie flight variant."""
from __future__ import annotations

import re
from collections import Counter
from typing import Optional, Sequence

_INTEGER = re.compile(r"[+-]?[0-9]+")  # ASCII digits only


def _check_minutes(name: str, value: int) -> None:
    """Reject anything that is not a positive int. A bool is rejected too."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _find_pair(nums: Sequence[int], target: int) -> Optional[tuple[int, int]]:
    """Return the first pair (i, j) with i < j found while j moves right, or None."""
    first_index: dict[int, int] = {}  # value -> earliest index, for indices before j
    for j, value in enumerate(nums):
        i = first_index.get(target - value)
        if i is not None:  # index 0 is falsy, so compare with None
            return i, j
        # Insert only after the lookup, so an element never pairs with itself.
        first_index.setdefault(value, j)
    return None


# ------------------------------------------------------------------ base problem

def two_sum(nums: Sequence[int], target: int) -> tuple[int, int]:
    """Return positions (i, j) with i < j and nums[i] + nums[j] == target.

    If several pairs fit, return the one with the smallest j, then the smallest i.
    Raise ValueError when no pair fits.
    """
    pair = _find_pair(nums, target)
    if pair is None:
        raise ValueError("no two elements add up to the target")
    return pair


def two_sum_text(text: str) -> str:
    """Read n, then n integers, then the target, and return the two positions as 'i j'.

    Raise ValueError for malformed text or when no pair fits.
    """
    tokens = text.split()
    for token in tokens:
        if not _INTEGER.fullmatch(token):
            raise ValueError(f"not an integer: {token!r}")
    numbers = [int(token) for token in tokens]
    if not numbers or numbers[0] < 2:
        raise ValueError("the length must be at least 2")
    n = numbers[0]
    if len(numbers) != n + 2:
        raise ValueError(f"expected {n} values and a target")
    i, j = two_sum(numbers[1:n + 1], numbers[n + 1])
    return f"{i} {j}"


# ---------------------------------------------------------------- flight version

def recommend_movies(
    movies: Sequence[tuple[str, int]], flight_minutes: int = 720
) -> Optional[tuple[str, str]]:
    """Return the titles of two different movies that fill the flight exactly, or None.

    Titles come back in list order. If several pairs fit, return the one whose later
    movie comes first in the list, then the one whose earlier movie comes first.
    Raise ValueError when a runtime or the flight length is not a positive integer.
    """
    _check_minutes("flight_minutes", flight_minutes)
    runtimes = [minutes for _, minutes in movies]
    for minutes in runtimes:
        _check_minutes("runtime", minutes)
    pair = _find_pair(runtimes, flight_minutes)
    return None if pair is None else (movies[pair[0]][0], movies[pair[1]][0])


def longest_pair_within(runtimes: Sequence[int], limit: int) -> Optional[tuple[int, int]]:
    """Return positions (i, j), i < j, with the largest total that is at most limit, or None.

    On equal totals, prefer the pair that holds the longest single runtime. When runtimes
    repeat, use the earliest positions that hold them. Raise ValueError when a runtime or
    the limit is not a positive integer.
    """
    _check_minutes("limit", limit)
    for minutes in runtimes:
        _check_minutes("runtime", minutes)
    ordered = sorted(runtimes)
    left, right = 0, len(ordered) - 1
    best_total = 0
    best: Optional[tuple[int, int]] = None  # two runtimes, shorter first
    while left < right:
        total = ordered[left] + ordered[right]
        if total > limit:
            right -= 1  # even the shortest remaining partner is too long
            continue
        # A strict comparison keeps the earlier find, which has the longer single movie.
        if total > best_total:
            best_total, best = total, (ordered[left], ordered[right])
        left += 1  # ordered[left] has already met its longest allowed partner
    if best is None:
        return None
    short, long = best
    i = runtimes.index(short)
    j = runtimes.index(long, i + 1) if short == long else runtimes.index(long)
    return min(i, j), max(i, j)


# ---------------------------------------------------------------- other variants

def two_sum_sorted(nums: Sequence[int], target: int) -> tuple[int, int]:
    """Return positions (i, j), i < j, that add up to target in an ascending list.

    Any valid pair is accepted. Raise ValueError when the list is not in ascending order
    or when no pair fits.
    """
    for k in range(1, len(nums)):
        if nums[k - 1] > nums[k]:
            raise ValueError("nums must be in ascending order")
    left, right = 0, len(nums) - 1
    while left < right:
        total = nums[left] + nums[right]
        if total == target:
            return left, right
        if total < target:
            left += 1
        else:
            right -= 1
    raise ValueError("no two elements add up to the target")


def count_pairs(nums: Sequence[int], target: int) -> int:
    """Return the number of position pairs i < j with nums[i] + nums[j] == target."""
    seen: Counter[int] = Counter()
    pairs = 0
    for value in nums:
        pairs += seen[target - value]  # every earlier partner makes one new pair
        seen[value] += 1
    return pairs


def distinct_value_pairs(nums: Sequence[int], target: int) -> list[tuple[int, int]]:
    """Return each pair (smaller, larger) of values that adds up to target once, ascending.

    A pair of equal values counts only when that value occurs at two positions.
    """
    seen: set[int] = set()
    pairs: set[tuple[int, int]] = set()
    for value in nums:
        partner = target - value
        if partner in seen:
            pairs.add((min(value, partner), max(value, partner)))
        seen.add(value)
    return sorted(pairs)


class PairStore:
    """Hold integers that arrive one at a time and answer questions about pairs of them."""

    def __init__(self) -> None:
        self._counts: Counter[int] = Counter()

    def add(self, value: int) -> None:
        """Add one value. Adding an equal value again counts as a second item."""
        self._counts[value] += 1

    def has_pair(self, target: int) -> bool:
        """Return True when two different added items sum to target."""
        for value, count in self._counts.items():
            partner = target - value
            if partner == value:
                if count >= 2:
                    return True
            elif partner in self._counts:  # "in" does not insert a zero entry
                return True
        return False
