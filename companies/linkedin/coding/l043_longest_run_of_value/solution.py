"""l043: Longest run of ones with a constraint."""

from __future__ import annotations

from collections import deque
from typing import Deque, Dict, Iterable, List, Tuple


def _check_int(value: object, what: str) -> None:
    """Reject anything that is not a plain integer. A bool is a subclass of int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer, got {value!r}")


def _check_count(value: object, what: str) -> None:
    """Reject anything that is not an integer of at least 0."""
    _check_int(value, what)
    if value < 0:  # type: ignore[operator]
        raise ValueError(f"{what} must be at least 0, got {value!r}")


def _checked_list(nums: Iterable[int]) -> List[int]:
    """Copy the input into a list and check every entry."""
    values = list(nums)
    for value in values:
        _check_int(value, "every entry")
    return values


def longest_run(nums: Iterable[int], target: int = 1) -> int:
    """Return the length of the longest block of neighboring entries that all
    equal target.

    Return 0 when target does not appear. Raise ValueError when target or an
    entry is not an integer.
    """
    _check_int(target, "target")
    best = current = 0
    for value in nums:
        _check_int(value, "every entry")
        current = current + 1 if value == target else 0
        best = max(best, current)
    return best


def longest_run_with_changes(
    nums: Iterable[int], target: int = 1, max_changes: int = 0
) -> int:
    """Return the greatest length of a block of neighboring entries that can be
    made all target by changing at most max_changes entries.

    An empty input gives 0. Raise ValueError when max_changes is not an integer
    of at least 0, or when target or an entry is not an integer.
    """
    start, end = longest_run_block(nums, target, max_changes)
    return end - start


def longest_run_block(
    nums: Iterable[int], target: int = 1, max_changes: int = 0
) -> Tuple[int, int]:
    """Return (start, end) for the longest block that can be made all target by
    changing at most max_changes entries.

    The block is nums[start:end], so end is not included. Among blocks of the
    greatest length, return the one with the smallest start. Return (0, 0) when
    the greatest length is 0. Raise ValueError when max_changes is not an
    integer of at least 0, or when target or an entry is not an integer.
    """
    _check_int(target, "target")
    _check_count(max_changes, "max_changes")
    values = _checked_list(nums)
    best_start = best_end = 0
    left = 0
    others = 0  # entries in values[left : right + 1] that are not target
    for right, value in enumerate(values):
        if value != target:
            others += 1
        # Restore the rule: at most max_changes other entries in the window.
        while others > max_changes:
            if values[left] != target:
                others -= 1
            left += 1
        # A strict comparison keeps the first longest block.
        if right + 1 - left > best_end - best_start:
            best_start, best_end = left, right + 1
    return best_start, best_end


def longest_run_after_deletion(nums: Iterable[int], target: int = 1) -> int:
    """Return the length of the longest block of target after exactly one entry
    is removed from nums and the gap is closed.

    An empty input gives 0. Raise ValueError when target or an entry is not an
    integer.
    """
    # The best window with at most one other entry loses exactly one entry:
    # that other entry, or one target when the whole list is target.
    return max(0, longest_run_with_changes(nums, target, 1) - 1)


def longest_equal_run(nums: Iterable[int], max_changes: int = 0) -> int:
    """Return the greatest length of a block that can be made all one value by
    changing at most max_changes entries, where that value is free to choose.

    An empty input gives 0. Raise ValueError when max_changes is not an integer
    of at least 0, or when an entry is not an integer.
    """
    _check_count(max_changes, "max_changes")
    values = _checked_list(nums)
    counts: Dict[int, int] = {}
    most_common = 0  # largest count that any window so far has reached
    left = 0
    for right, value in enumerate(values):
        counts[value] = counts.get(value, 0) + 1
        most_common = max(most_common, counts[value])
        # The window keeps its size or grows by one. It never gets shorter,
        # because a shorter window cannot improve the answer.
        if right + 1 - left - most_common > max_changes:
            counts[values[left]] -= 1
            left += 1
    return len(values) - left


class RunTracker:
    """Answer the question with changes for numbers that arrive one at a time.

    Raise ValueError when max_changes is not an integer of at least 0, or when
    target is not an integer.
    """

    def __init__(self, target: int = 1, max_changes: int = 0) -> None:
        _check_int(target, "target")
        _check_count(max_changes, "max_changes")
        self._target = target
        self._max_changes = max_changes
        self._seen = 0
        self._start = 0  # start of the longest valid block that ends here
        self._best = 0
        self._others: Deque[int] = deque()  # positions of others in that block

    def add(self, value: int) -> int:
        """Append value and return the best length over all numbers so far.

        Raise ValueError when value is not an integer, and change nothing then.
        """
        _check_int(value, "value")
        if value != self._target:
            self._others.append(self._seen)
            if len(self._others) > self._max_changes:
                self._start = self._others.popleft() + 1
        self._seen += 1
        self._best = max(self._best, self._seen - self._start)
        return self._best

    def best(self) -> int:
        """Return the best length so far without adding anything. It starts at 0."""
        return self._best
