"""x007: longest contiguous run without repeats."""
from __future__ import annotations

import sys
from typing import Hashable, Iterable, Sequence

_ASCII_DIGITS = frozenset("0123456789")


def _best_window(items: Sequence[Hashable]) -> tuple[int, int]:
    """Return (start, length) of the first longest window without a repeat.

    After index i is processed, `left` is the smallest start for which
    items[left..i] has no repeat.
    """
    last_index: dict[Hashable, int] = {}  # item -> latest index where it was seen
    left = best_start = best_length = 0
    for i, item in enumerate(items):
        # A copy before `left` is already outside the window, so `left` never moves back.
        left = max(left, last_index.get(item, -1) + 1)
        last_index[item] = i
        length = i - left + 1
        if length > best_length:  # strict, so the earlier block wins a tie
            best_start, best_length = left, length
    return best_start, best_length


def longest_unique_length(items: Sequence[Hashable]) -> int:
    """Return the length of the longest contiguous block of items in which no
    item occurs twice. Return 0 for an empty sequence.

    items may be a list of show names, a list of ids, or a string of characters.
    """
    return _best_window(items)[1]


def longest_unique_block(items: Sequence[Hashable]) -> Sequence[Hashable]:
    """Return the longest contiguous block of items in which no item occurs twice.

    The block that starts first wins a tie. The result has the same type as the
    input, so a list gives a new list and a string gives a string.
    """
    start, length = _best_window(items)
    # One slice at the end. A slice at every improvement can cost O(n^2) in total.
    return items[start:start + length]


def longest_unique_block_alt(items: Sequence[Hashable]) -> Sequence[Hashable]:
    """Return the same result as longest_unique_block, computed in a second way."""
    window: set[Hashable] = set()  # exactly the items of items[left..i-1]
    left = best_start = best_length = 0
    for i, item in enumerate(items):
        while item in window:  # make room first, and add the new item afterwards
            window.remove(items[left])
            left += 1
        window.add(item)
        if len(window) > best_length:
            best_start, best_length = left, len(window)
    return items[best_start:best_start + best_length]


def answer_for_input(text: str) -> int:
    """Return the answer for the program form of the question.

    Line 1 of text holds N, and line 2 holds N show names separated by spaces.
    Line 2 may be blank or missing when N is 0. Raise ValueError when N is not
    written with the digits 0 to 9, when the number of names differs from N, or
    when there is text after line 2.
    """
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    count_text = lines[0].strip(" ")
    # int() would also accept signs, underscores and digits outside ASCII.
    if not count_text or not _ASCII_DIGITS.issuperset(count_text):
        raise ValueError("line 1 must be a whole number of zero or more")
    if any(line.strip(" ") for line in lines[2:]):
        raise ValueError("there must be no text after line 2")
    second_line = lines[1] if len(lines) > 1 else ""
    names = [name for name in second_line.split(" ") if name]
    if len(names) != int(count_text):
        raise ValueError(f"line 1 promises {count_text} names, line 2 has {len(names)}")
    return longest_unique_length(names)


def longest_unique_length_small_ids(ids: Sequence[int], id_count: int) -> int:
    """Return the length of the longest contiguous block in which no id occurs
    twice, when every id is an int from 0 to id_count - 1.

    Raise ValueError when id_count is negative or an id is not an int in that range.
    """
    if id_count < 0:
        raise ValueError("id_count must be zero or more")
    mask = 0  # bit x is 1 exactly when id x is inside the window
    left = best = 0
    for i, show in enumerate(ids):
        if type(show) is not int or not 0 <= show < id_count:
            raise ValueError(f"id at index {i} is not an int from 0 to {id_count - 1}")
        bit = 1 << show
        while mask & bit:
            mask ^= 1 << ids[left]  # that bit is 1, so XOR clears it
            left += 1
        mask |= bit
        best = max(best, i - left + 1)
    return best


def longest_at_most_k_copies(items: Sequence[Hashable], k: int) -> int:
    """Return the length of the longest contiguous block in which no item occurs
    more than k times. Raise ValueError when k is negative."""
    if k < 0:
        raise ValueError("k must be zero or more")
    counts: dict[Hashable, int] = {}  # counts inside items[left..i]
    left = best = 0
    for i, item in enumerate(items):
        counts[item] = counts.get(item, 0) + 1
        # Only `item` can be over the limit, because the window was legal before.
        while counts[item] > k:
            counts[items[left]] -= 1
            left += 1
        best = max(best, i - left + 1)
    return best


class LongestUniqueStream:
    """Report the longest block without a repeat while the items arrive in batches."""

    def __init__(self) -> None:
        self._last_index: dict[Hashable, int] = {}
        self._left = 0
        self._position = 0  # number of items received so far
        self._best = 0

    def feed(self, batch: Iterable[Hashable]) -> int:
        """Add a batch, which may be empty, after all earlier items. Return the
        length of the longest contiguous block without a repeat so far."""
        for item in batch:
            self._left = max(self._left, self._last_index.get(item, -1) + 1)
            self._last_index[item] = self._position
            self._position += 1
            self._best = max(self._best, self._position - self._left)
        return self._best


if __name__ == "__main__":
    print(answer_for_input(sys.stdin.read()))
