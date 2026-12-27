"""f038: Find all anagrams in a string.

Rules shared by every function (see Assumptions in question.md):
  * Positions are zero-based, and matching is exact.
  * Any character is allowed.
  * Bad input raises ValueError.
"""

from __future__ import annotations

from collections import Counter, deque
from typing import Iterator, Optional


def _check_strings(s: str, p: str) -> None:
    if not isinstance(s, str):
        raise ValueError(f"s must be a string, got {s!r}")
    if not isinstance(p, str) or not p:
        raise ValueError(f"p must be a non-empty string, got {p!r}")


class _Balance:
    """Compares the characters of a window with the characters of p.

    need[c] = (copies of c in p) - (copies of c in the window).
    missing = sum of the positive values of need.
    """

    __slots__ = ("need", "missing")

    def __init__(self, p: str) -> None:
        self.need = dict(Counter(p))
        self.missing = len(p)

    def remove(self, char: str) -> None:
        # Characters outside p have no entry, so the map never grows.
        if char in self.need:
            self.need[char] += 1
            if self.need[char] > 0:  # the window lost a copy that p needs
                self.missing += 1

    def add(self, char: str) -> None:
        if char in self.need:
            if self.need[char] > 0:  # this copy fills a gap
                self.missing -= 1
            self.need[char] -= 1


def _missing_by_start(s: str, p: str) -> Iterator[tuple[int, int]]:
    """Yield (start, missing) for every full window of s, from left to right."""
    size = len(p)
    balance = _Balance(p)
    for end, char in enumerate(s):
        if end >= size:
            balance.remove(s[end - size])
        balance.add(char)
        if end >= size - 1:
            yield end - size + 1, balance.missing


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------
def find_anagrams(s: str, p: str) -> list[int]:
    """Return, in increasing order, every start position of an anagram of p in s.

    Overlapping anagrams are all reported. Raise ValueError when p is empty or
    when either argument is not a string.
    """
    _check_strings(s, p)
    return [start for start, missing in _missing_by_start(s, p) if missing == 0]


# --------------------------------------------------------------------------
# Variant 1: yes or no
# --------------------------------------------------------------------------
def contains_anagram(s: str, p: str) -> bool:
    """Return True when at least one anagram of p appears in s.

    Raise ValueError when p is empty or when either argument is not a string.
    """
    _check_strings(s, p)
    return any(missing == 0 for _, missing in _missing_by_start(s, p))


# --------------------------------------------------------------------------
# Variant 2: runs that share no character
# --------------------------------------------------------------------------
def find_disjoint_anagrams(s: str, p: str) -> list[int]:
    """Return start positions of anagrams of p in s that do not overlap.

    The text is scanned from the left, and each anagram that shares no
    character with the previous reported one is taken. Raise ValueError when p
    is empty or when either argument is not a string.
    """
    result: list[int] = []
    first_free = 0  # the first position that no reported run uses
    for start in find_anagrams(s, p):
        if start >= first_free:
            result.append(start)
            first_free = start + len(p)
    return result


# --------------------------------------------------------------------------
# Variant 3: at most max_changes replacements
# --------------------------------------------------------------------------
def find_near_anagrams(s: str, p: str, max_changes: int) -> list[int]:
    """Return the start of every run of s that is within max_changes of an anagram.

    A run has the length of p. It counts when replacing at most max_changes of
    its characters gives an anagram of p. The positions are in increasing
    order. Raise ValueError for bad strings, and when max_changes is not an
    integer of 0 or more.
    """
    _check_strings(s, p)
    if isinstance(max_changes, bool) or not isinstance(max_changes, int) or max_changes < 0:
        raise ValueError(f"max_changes must be an integer >= 0, got {max_changes!r}")
    return [start for start, missing in _missing_by_start(s, p) if missing <= max_changes]


# --------------------------------------------------------------------------
# Variant 4: one character at a time
# --------------------------------------------------------------------------
class AnagramStream:
    """Watches a character stream for anagrams of one fixed pattern."""

    def __init__(self, p: str) -> None:
        """Start with an empty stream. Raise ValueError for a bad pattern."""
        _check_strings("", p)
        self._size = len(p)
        self._balance = _Balance(p)
        self._recent: deque[str] = deque()  # at most len(p) characters
        self._count = 0  # characters accepted so far

    def feed(self, char: str) -> Optional[int]:
        """Accept the next character of the stream.

        Return the start position of the anagram that ends at this character,
        or None when there is none. Raise ValueError, and leave the stream as
        it was, when char is not a string of length 1.
        """
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError(f"expected one character, got {char!r}")
        if len(self._recent) == self._size:
            self._balance.remove(self._recent.popleft())
        self._recent.append(char)
        self._balance.add(char)
        self._count += 1
        # missing can reach 0 only when the window is full.
        return self._count - self._size if self._balance.missing == 0 else None
