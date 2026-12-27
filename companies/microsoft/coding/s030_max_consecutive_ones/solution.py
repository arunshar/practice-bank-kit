"""s030: Longest run of ones after flipping at most K zeros."""

from __future__ import annotations

import json
from collections import deque
from typing import Deque, List, Sequence, Tuple


def _check_bit(value: object) -> None:
    """Reject anything that is not the integer 0 or 1. A bool is a subclass of int."""
    if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
        raise ValueError(f"every entry must be 0 or 1, got {value!r}")


def _check_count(value: object, what: str) -> None:
    """Reject anything that is not an integer of at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{what} must be an integer of at least 0, got {value!r}")


def longest_ones(nums: Sequence[int], k: int) -> int:
    """Return the length of the longest block of ones that at most k flips of a
    zero into a one can create.

    An empty list gives 0. Raise ValueError when an entry is not the integer 0
    or 1, or when k is not an integer of at least 0.
    """
    _check_count(k, "k")
    best = 0
    left = 0
    zeros = 0  # zeros in nums[left : right + 1]
    for right, bit in enumerate(nums):
        _check_bit(bit)
        if bit == 0:
            zeros += 1
        # Restore the rule: at most k zeros in the window.
        while zeros > k:
            if nums[left] == 0:
                zeros -= 1
            left += 1
        best = max(best, right - left + 1)
    return best


def solve_json(text: str) -> int:
    """Return the answer for a JSON object that holds the keys nums and k.

    Raise ValueError when the text is not such an object, when nums is not a
    list, or when a value breaks the rules of longest_ones.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a kind of ValueError
    except RecursionError:  # very deep nesting raises this error instead
        raise ValueError("the input is nested too deeply") from None
    if not isinstance(data, dict) or "nums" not in data or "k" not in data:
        raise ValueError("the input must be a JSON object with the keys nums and k")
    if not isinstance(data["nums"], list):
        raise ValueError("nums must be a JSON list")
    return longest_ones(data["nums"], data["k"])


def longest_ones_block(nums: Sequence[int], k: int) -> Tuple[int, int]:
    """Return (start, end) for the longest block that at most k flips can turn
    into all ones. The block is nums[start:end], so end is not included.

    Among blocks of the greatest length, return the one with the smallest start.
    Return (0, 0) when the greatest length is 0. Raise ValueError for the same
    inputs as longest_ones.
    """
    _check_count(k, "k")
    best_start = best_end = 0
    left = 0
    zeros = 0
    for right, bit in enumerate(nums):
        _check_bit(bit)
        if bit == 0:
            zeros += 1
        while zeros > k:
            if nums[left] == 0:
                zeros -= 1
            left += 1
        # A strict comparison keeps the first longest block.
        if right + 1 - left > best_end - best_start:
            best_start, best_end = left, right + 1
    return best_start, best_end


def longest_ones_after_deletion(nums: Sequence[int]) -> int:
    """Return the length of the longest block of ones after exactly one entry is
    removed and the gap is closed.

    An empty list gives 0. Raise ValueError when an entry is not the integer 0
    or 1.
    """
    # The best window with at most one zero loses exactly one entry: that zero,
    # or a one when the whole list is ones.
    return max(0, longest_ones(nums, 1) - 1)


def longest_ones_for_limits(nums: Sequence[int], limits: Sequence[int]) -> List[int]:
    """Return the answer of longest_ones(nums, k) for every k in limits, in the
    same order.

    Raise ValueError when an entry is not the integer 0 or 1, or when a limit is
    not an integer of at least 0.
    """
    # Positions of the zeros, with one border before the list and one after it.
    borders = [-1]
    for index, bit in enumerate(nums):
        _check_bit(bit)
        if bit == 0:
            borders.append(index)
    borders.append(len(nums))
    zero_count = len(borders) - 2

    answers = []
    for k in limits:
        _check_count(k, "every limit")
        if k >= zero_count:
            answers.append(len(nums))
            continue
        # A best block lies strictly between two borders that are k + 1 apart.
        answers.append(
            max(
                borders[i + k + 1] - borders[i] - 1
                for i in range(len(borders) - k - 1)
            )
        )
    return answers


class OnesTracker:
    """Answer the question for entries that arrive one at a time.

    Raise ValueError when k is not an integer of at least 0.
    """

    def __init__(self, k: int) -> None:
        _check_count(k, "k")
        self._k = k
        self._seen = 0
        self._start = 0  # start of the longest valid block that ends here
        self._best = 0
        self._zeros: Deque[int] = deque()  # positions of the zeros in that block

    def add(self, bit: int) -> int:
        """Append bit and return the best length over all entries so far.

        Raise ValueError when bit is not the integer 0 or 1, and change nothing
        then.
        """
        _check_bit(bit)
        if bit == 0:
            self._zeros.append(self._seen)
            if len(self._zeros) > self._k:
                self._start = self._zeros.popleft() + 1
        self._seen += 1
        self._best = max(self._best, self._seen - self._start)
        return self._best

    def best(self) -> int:
        """Return the best length so far without adding anything. It starts at 0."""
        return self._best
