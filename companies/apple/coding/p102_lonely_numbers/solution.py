"""p102: values that occur once and have no adjacent value."""

from collections import Counter
from typing import Iterable


def _require_int(value: object) -> int:
    """Return value if it is an integer (booleans excluded)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"not an integer: {value!r}")
    return value


def find_lonely_numbers(nums: list[int]) -> list[int]:
    """Return, ascending, the values that occur once and have neither n-1 nor n+1."""
    counts = Counter(_require_int(x) for x in nums)
    # Filter first, so that only the answers are sorted.
    return sorted(
        n for n, c in counts.items()
        if c == 1 and n - 1 not in counts and n + 1 not in counts
    )


def find_lonely_numbers_within(nums: list[int], k: int) -> list[int]:
    """Return, ascending, the values that occur once with no other value within k."""
    if _require_int(k) < 0:
        raise ValueError("k must be 0 or larger")
    ordered = sorted(_require_int(x) for x in nums)
    result = []
    for i, n in enumerate(ordered):
        # A second copy of n has gap 0, which is never greater than k.
        left_ok = i == 0 or n - ordered[i - 1] > k
        right_ok = i == len(ordered) - 1 or ordered[i + 1] - n > k
        if left_ok and right_ok:
            result.append(n)
    return result


def find_lonely_numbers_restricted(nums: list[int]) -> list[int]:
    """Return the same result as find_lonely_numbers, under the tool ban."""
    # After sorting, copies and adjacent values are next to each other.
    return find_lonely_numbers_within(nums, 1)


class LonelyTracker:
    """Receive integers one at a time and report the qualifying values."""

    def __init__(self, values: Iterable[int] = ()) -> None:
        """Start with the given values already added."""
        self._counts: dict[int, int] = {}
        self._lonely: set[int] = set()
        for value in values:
            self.add(value)

    def add(self, value: int) -> None:
        """Add one integer."""
        _require_int(value)
        self._counts[value] = self._counts.get(value, 0) + 1
        # A new value can only change the status of itself and its two neighbors.
        for n in (value - 1, value, value + 1):
            if (self._counts.get(n) == 1
                    and n - 1 not in self._counts
                    and n + 1 not in self._counts):
                self._lonely.add(n)
            else:
                self._lonely.discard(n)

    def lonely(self) -> list[int]:
        """Return, ascending, the values that currently qualify."""
        return sorted(self._lonely)
