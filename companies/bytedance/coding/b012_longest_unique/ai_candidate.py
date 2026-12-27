"""Longest substring with all distinct characters, plus the practice variants.

The base problem and most variants use a sliding window that is scanned once from left
to right, so they run in linear time. The memory grows with the number of distinct
characters and does not grow with the length of the input.
"""
from __future__ import annotations

import sys

ASCII_SIZE = 128


def longest_unique_length(s: str) -> int:
    """Return the length of the longest contiguous piece with no repeated character."""
    last_seen: dict[str, int] = {}
    left = 0
    best = 0
    for right, ch in enumerate(s):
        if ch in last_seen and last_seen[ch] >= left:
            left = last_seen[ch] + 1
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best


def answer_for_line(line: str) -> int:
    """Return the answer for one raw input line.

    The line ending is removed and every other character, including spaces, is kept.
    Raise ValueError when the input holds more than one line.
    """
    text = line.removesuffix("\n").removesuffix("\r")
    if "\n" in text or "\r" in text:
        raise ValueError("the input must be a single line")
    return longest_unique_length(text)


def longest_unique_length_alt(s: str) -> int:
    """Solve the base problem with a set that holds the characters of the window."""
    window: set[str] = set()
    left = 0
    best = 0
    for ch in s:
        while ch in window:
            window.discard(s[left])
            left += 1
        window.add(ch)
        best = max(best, len(window))
    return best


def longest_unique_length_ascii(s: str) -> int:
    """Solve the base problem for ASCII text with a fixed table of 128 integers.

    Raise ValueError for a character outside ASCII.
    """
    last_seen = [-1] * ASCII_SIZE
    left = 0
    best = 0
    for right, ch in enumerate(s):
        code = ord(ch)
        if code > ASCII_SIZE:
            raise ValueError(f"non-ASCII character at index {right}")
        left = max(left, last_seen[code] + 1)
        last_seen[code] = right
        best = max(best, right - left + 1)
    return best


def longest_unique_substring(s: str) -> str:
    """Return the longest piece with no repeated character. The leftmost piece wins a tie."""
    last_seen: dict[str, int] = {}
    left = 0
    best_start = 0
    best_end = 0
    for right, ch in enumerate(s):
        left = max(left, last_seen.get(ch, -1) + 1)
        last_seen[ch] = right
        if right + 1 - left > best_end - best_start:
            best_start, best_end = left, right + 1
    return s[best_start:best_end]


def longest_at_most_k_copies(s: str, k: int) -> int:
    """Return the length of the longest piece in which no character occurs more than k times.

    Raise ValueError when k is negative.
    """
    if k < 0:
        raise ValueError("k must be zero or more")
    counts: dict[str, int] = {}
    left = 0
    best = 0
    for right, ch in enumerate(s):
        counts[ch] = counts.get(ch, 0) + 1
        if counts[ch] > k:
            counts[s[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best


class LongestUniqueStream:
    """Keep the answer to the base problem current while the text arrives in chunks."""

    def __init__(self) -> None:
        self._last_seen: dict[str, int] = {}
        self._left = 0
        self._count = 0
        self._best = 0

    def feed(self, chunk: str) -> int:
        """Process one chunk, which may be empty, and return the best length so far."""
        for index, ch in enumerate(chunk, start=self._count):
            self._left = max(self._left, self._last_seen.get(ch, -1) + 1)
            self._last_seen[ch] = index
            self._best = max(self._best, index - self._left + 1)
        self._count += len(chunk)
        return self._best


if __name__ == "__main__":
    print(answer_for_line(sys.stdin.readline()))
