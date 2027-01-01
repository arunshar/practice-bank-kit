"""l035: Count subarrays whose first and last elements are the maximum."""

from __future__ import annotations

from typing import Iterable, List, Tuple


def _check_int(value: object, what: str) -> None:
    """Reject anything that is not a plain integer. A bool is a subclass of int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer, got {value!r}")


def count_first_last_max_subarrays(arr: Iterable[int]) -> int:
    """Return how many subarrays start and end with their own largest value.

    An empty input gives 0. Raise ValueError for an entry that is not an integer.
    """
    # Each item is [value, count]. Values strictly decrease from bottom to top.
    # count is the number of positions that hold the value and have seen no
    # strictly larger entry since. Those are the starts that are still usable.
    open_starts: List[List[int]] = []
    total = 0
    for value in arr:
        _check_int(value, "every entry")
        # A smaller start can never reach past this larger entry.
        while open_starts and open_starts[-1][0] < value:
            open_starts.pop()
        if open_starts and open_starts[-1][0] == value:
            open_starts[-1][1] += 1
        else:
            open_starts.append([value, 1])
        # Every usable start with this value pairs with the current end,
        # and the count includes the block made of this entry alone.
        total += open_starts[-1][1]
    return total


class _Group:
    """Usable start positions that share one value."""

    __slots__ = ("value", "positions", "far_enough")

    def __init__(self, value: int) -> None:
        self.value = value
        self.positions: List[int] = []  # increasing
        self.far_enough = 0  # how many leading positions meet the length rule


def count_max_bounded_min_length(nums: Iterable[int], min_length: int) -> int:
    """Return how many subarrays of at least min_length entries start and end
    with their own largest value.

    Raise ValueError when min_length is not an integer of at least 1, or when an
    entry is not an integer.
    """
    _check_int(min_length, "min_length")
    if min_length < 1:
        raise ValueError("min_length must be at least 1")
    stack: List[_Group] = []
    total = 0
    for end, value in enumerate(nums):
        _check_int(value, "every entry")
        while stack and stack[-1].value < value:
            stack.pop()
        if not stack or stack[-1].value != value:
            stack.append(_Group(value))
        group = stack[-1]
        group.positions.append(end)
        # The latest start that still gives min_length entries.
        last_start = end - min_length + 1
        # last_start only grows, so this pointer never moves back.
        while (
            group.far_enough < len(group.positions)
            and group.positions[group.far_enough] <= last_start
        ):
            group.far_enough += 1
        total += group.far_enough
    return total


def longest_max_bounded(nums: Iterable[int]) -> Tuple[int, int]:
    """Return (start, end), both included, for a longest subarray that starts and
    ends with its own largest value.

    The smallest start wins a tie. Raise ValueError for an empty input or an
    entry that is not an integer.
    """
    # Each item is (value, earliest usable start with that value).
    stack: List[Tuple[int, int]] = []
    best_start, best_end = 0, -1  # length 0, so the first entry replaces it
    for end, value in enumerate(nums):
        _check_int(value, "every entry")
        while stack and stack[-1][0] < value:
            stack.pop()
        if not stack or stack[-1][0] != value:
            stack.append((value, end))
        start = stack[-1][1]
        # Ends arrive in order, so among equal lengths the first one found
        # also has the smallest start. A strict comparison keeps it.
        if end - start > best_end - best_start:
            best_start, best_end = start, end
    if best_end < 0:
        raise ValueError("nums must not be empty")
    return best_start, best_end


class MaxBoundedCounter:
    """Count the subarrays that start and end with their own largest value while
    the numbers arrive one at a time."""

    def __init__(self) -> None:
        """Start with no numbers and a total of 0."""
        self._open_starts: List[List[int]] = []
        self._total = 0

    def add(self, value: int) -> int:
        """Append value and return the count for all numbers so far.

        Raise ValueError, and change nothing, when value is not an integer.
        """
        _check_int(value, "value")
        stack = self._open_starts
        while stack and stack[-1][0] < value:
            stack.pop()
        if stack and stack[-1][0] == value:
            stack[-1][1] += 1
        else:
            stack.append([value, 1])
        self._total += stack[-1][1]
        return self._total

    def total(self) -> int:
        """Return the count for all numbers so far."""
        return self._total
