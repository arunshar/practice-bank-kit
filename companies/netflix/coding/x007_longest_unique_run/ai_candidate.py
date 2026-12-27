"""Longest contiguous block without repeated items.

The core is a linear sliding window that remembers the latest index of each item.
The module also covers the program form, small integer ids, the "at most k copies"
rule and a streaming version.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from typing import Hashable, Iterable, Sequence


def _find_window(items: Sequence[Hashable]) -> tuple[int, int]:
    """Return (start, end) of the first longest block without a repeat, end exclusive."""
    last_seen: dict[Hashable, int] = {}
    start = best_start = best_end = 0
    for i, item in enumerate(items):
        previous = last_seen.get(item)
        if previous is not None and previous >= start:
            start = previous + 1
        last_seen[item] = i
        if i + 1 - start > best_end - best_start:
            best_start, best_end = start, i + 1
    return best_start, best_end


def longest_unique_length(items: Sequence[Hashable]) -> int:
    """Return the length of the longest contiguous block with no repeated item."""
    start, end = _find_window(items)
    return end - start


def longest_unique_block(items: Sequence[Hashable]) -> Sequence[Hashable]:
    """Return the longest contiguous block with no repeated item.

    The earliest block wins a tie, and the result has the same type as the input.
    """
    start, end = _find_window(items)
    return items[start:end]


def longest_unique_block_alt(items: Sequence[Hashable]) -> Sequence[Hashable]:
    """Return the same block as longest_unique_block, using a set as the window.

    Each item enters and leaves the set at most once, so the scan is O(n).
    """
    window: set[Hashable] = set()
    best = items[:0]
    left = 0
    for right, item in enumerate(items):
        while item in window:
            window.remove(items[left])
            left += 1
        window.add(item)
        if len(window) > len(best):
            best = items[left:right + 1]
    return best


def answer_for_input(text: str) -> int:
    """Parse the program input and return the length of the longest block.

    Line 1 holds the number of names and line 2 holds the names separated by
    spaces. Raise ValueError when the input does not follow this layout.
    """
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    header = lines[0].strip(" ")
    if not (header.isascii() and header.isdigit()):
        raise ValueError(f"line 1 must be a non-negative whole number, got {header!r}")
    count = int(header)

    names_line = lines[1] if len(lines) > 1 else ""
    trailing = lines[2] if len(lines) > 2 else ""
    if trailing.strip(" "):
        raise ValueError("unexpected text after line 2")

    names = [name for name in names_line.split(" ") if name]
    if len(names) != count:
        raise ValueError(f"expected {count} names, got {len(names)}")
    return longest_unique_length(names)


def longest_unique_length_small_ids(ids: Sequence[int], id_count: int) -> int:
    """Return the longest block length when every id is an int in range(id_count).

    The window is stored as a bit mask, so the extra memory is id_count bits.
    Raise ValueError for a negative id_count or an invalid id.
    """
    if id_count < 0:
        raise ValueError("id_count must not be negative")
    seen = 0
    left = best = 0
    for right, show_id in enumerate(ids):
        if type(show_id) is not int or not 0 <= show_id < id_count:
            raise ValueError(f"invalid id at index {right}: {show_id!r}")
        bit = 1 << show_id
        while seen & bit:
            seen &= ~(1 << ids[left])
            left += 1
        seen |= bit
        best = max(best, right - left + 1)
    return best


def longest_at_most_k_copies(items: Sequence[Hashable], k: int) -> int:
    """Return the length of the longest block with at most k copies of any item.

    Raise ValueError when k is negative.
    """
    if k < 0:
        raise ValueError("k must not be negative")
    counts: defaultdict[Hashable, int] = defaultdict(int)
    left = best = 0
    for right, item in enumerate(items):
        counts[item] += 1
        while counts[item] > k:
            counts[items[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best


class LongestUniqueStream:
    """Track the longest block without a repeat while items arrive in batches."""

    def __init__(self) -> None:
        self._last_seen: dict[Hashable, int] = {}
        self._start = 0
        self._count = 0
        self._best = 0

    def feed(self, batch: Iterable[Hashable]) -> int:
        """Consume a batch and return the best length over everything received."""
        for item in batch:
            if item in self._last_seen:
                self._start = self._last_seen[item] + 1
            self._last_seen[item] = self._count
            self._count += 1
            self._best = max(self._best, self._count - self._start)
        return self._best


if __name__ == "__main__":
    print(answer_for_input(sys.stdin.read()))
