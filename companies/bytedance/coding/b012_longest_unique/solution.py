"""b012: longest substring with all distinct characters.

Every function here scans the input from left to right once. None of them uses recursion,
so the input length is not limited by Python's recursion limit.

Shared rule for the base problem: after character i is processed, `left` is the smallest
start for which s[left..i] has no repeated character.
"""
from __future__ import annotations

import sys

ASCII_SIZE = 128


def longest_unique_length(s: str) -> int:
    """Return the length of the longest contiguous piece with no repeated character.

    Time O(n) expected with a hash map. Space O(min(n, alphabet size)).
    """
    last_index: dict[str, int] = {}  # character -> latest position where it was seen
    left = 0
    best = 0
    for i, ch in enumerate(s):
        previous = last_index.get(ch, -1)
        # An old copy before `left` is already outside the window, so `left` never moves back.
        left = max(left, previous + 1)
        last_index[ch] = i
        best = max(best, i - left + 1)
    return best


def answer_for_line(line: str) -> int:
    """Program form: accept one raw input line and return the answer for it.

    Only the line ending is removed. str.strip() would also delete spaces, and spaces count.
    """
    if line.endswith("\r\n"):
        line = line[:-2]
    elif line.endswith("\n"):
        line = line[:-1]
    if "\n" in line or "\r" in line:
        raise ValueError("the input must be a single line")
    return longest_unique_length(line)


def longest_unique_length_alt(s: str) -> int:
    """Variant 1: the same answer from a set that shrinks one step at a time.

    Each character enters the set once and leaves it at most once, so the time is O(n).
    """
    window: set[str] = set()  # exactly the characters of s[left..i-1]
    left = 0
    best = 0
    for i, ch in enumerate(s):
        while ch in window:
            window.remove(s[left])
            left += 1
        window.add(ch)
        best = max(best, i - left + 1)
    return best


def longest_unique_length_ascii(s: str) -> int:
    """Variant 2: ASCII input only, with one table of 128 integers as extra memory.

    Raise ValueError for a character outside ASCII.
    """
    next_start = [0] * ASCII_SIZE  # one past the latest position of each character
    left = 0
    best = 0
    for i, ch in enumerate(s):
        code = ord(ch)
        if code >= ASCII_SIZE:
            raise ValueError(f"character at index {i} is not ASCII")
        left = max(left, next_start[code])
        next_start[code] = i + 1
        best = max(best, i - left + 1)
    return best


def longest_unique_substring(s: str) -> str:
    """Variant 3: return the piece itself. The leftmost longest piece wins a tie."""
    last_index: dict[str, int] = {}
    left = 0
    best_start = 0
    best_length = 0
    for i, ch in enumerate(s):
        left = max(left, last_index.get(ch, -1) + 1)
        last_index[ch] = i
        length = i - left + 1
        if length > best_length:  # a strict comparison keeps the earlier piece on a tie
            best_start = left
            best_length = length
    return s[best_start:best_start + best_length]


def longest_at_most_k_copies(s: str, k: int) -> int:
    """Variant 4: longest piece in which no character occurs more than k times.

    Raise ValueError when k is negative. Time O(n), space O(min(n, alphabet size)).
    """
    if k < 0:
        raise ValueError("k must be zero or more")
    counts: dict[str, int] = {}  # counts inside s[left..i]
    left = 0
    best = 0
    for i, ch in enumerate(s):
        counts[ch] = counts.get(ch, 0) + 1
        # Only `ch` can be over the limit, because the window was legal before this step.
        while counts[ch] > k:
            counts[s[left]] -= 1
            left += 1
        best = max(best, i - left + 1)
    return best


class LongestUniqueStream:
    """Follow-up 3: keep the answer current while the text arrives in chunks.

    The object stores one integer per distinct character and never stores the text.
    """

    def __init__(self) -> None:
        self._last_index: dict[str, int] = {}
        self._left = 0
        self._position = 0  # number of characters received so far
        self._best = 0

    def feed(self, chunk: str) -> int:
        """Add a chunk, which may be empty, and return the best length so far."""
        for ch in chunk:
            self._left = max(self._left, self._last_index.get(ch, -1) + 1)
            self._last_index[ch] = self._position
            self._position += 1
            self._best = max(self._best, self._position - self._left)
        return self._best


if __name__ == "__main__":
    print(answer_for_line(sys.stdin.readline()))
