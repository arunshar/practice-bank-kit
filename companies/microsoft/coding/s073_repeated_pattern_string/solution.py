"""Reference solution for s073: a block of length m repeated k times in a row."""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable, Sequence


def _check_positive(name: str, value: int) -> None:
    if value < 1:
        raise ValueError(f"{name} must be at least 1")


def contains_repeated_pattern(s: Sequence[Any], m: int, k: int) -> bool:
    """Return True when some length-m block appears at least k times in a row.

    s may be a string or a list. Raise ValueError when m or k is below 1.
    """
    return first_repeated_pattern(s, m, k) != -1


def first_repeated_pattern(s: Sequence[Any], m: int, k: int) -> int:
    """Return the smallest index where k copies in a row of a length-m block begin.

    Return -1 when there is no such index. Raise ValueError when m or k is below 1.
    """
    _check_positive("m", m)
    _check_positive("k", k)
    n = len(s)
    if n < m * k:
        return -1
    # k copies starting at p mean s[i] == s[i + m] for m * (k - 1) values of i in a row.
    needed = m * (k - 1)
    if needed == 0:  # k == 1, and the length check above found room for one block
        return 0
    run = 0
    for i in range(n - m):
        run = run + 1 if s[i] == s[i + m] else 0
        if run == needed:
            return i - needed + 1
    return -1


def max_repeat_count(s: Sequence[Any], m: int) -> int:
    """Return the largest number of copies in a row over all length-m blocks.

    Return 0 when s is shorter than m. Raise ValueError when m is below 1.
    """
    _check_positive("m", m)
    if len(s) < m:
        return 0
    best = run = 0
    for i in range(len(s) - m):
        run = run + 1 if s[i] == s[i + m] else 0
        best = max(best, run)
    # A run of r matches covers r + m characters, which hold r // m + 1 whole copies.
    return best // m + 1


def shortest_repeated_length(s: Sequence[Any], k: int) -> int:
    """Return the smallest block length that has k copies in a row, or 0 if none has.

    Raise ValueError when k is below 1.
    """
    _check_positive("k", k)
    for m in range(1, len(s) // k + 1):
        if first_repeated_pattern(s, m, k) != -1:
            return m
    return 0


def has_frequent_block(s: str, m: int, k: int) -> bool:
    """Return True when some length-m block starts at k or more different indices.

    Copies may overlap or have gaps. Raise ValueError when m or k is below 1.
    """
    _check_positive("m", m)
    _check_positive("k", k)
    if len(s) - m + 1 < k:  # there are too few start positions
        return False
    # names[i] is a small id for s[i:i + size]. Equal ids mean equal blocks.
    # The bits of m, from the top, say how to grow size from 1 to m.
    names = _rename(s)
    size = 1
    for bit in bin(m)[3:]:
        names = _rename(zip(names, names[size:]))
        size *= 2
        if bit == "1":
            names = _rename(zip(names, s[size:]))
            size += 1
    return max(Counter(names).values()) >= k


def _rename(items: Iterable[Any]) -> list[int]:
    """Give equal items the same small id, and different items different ids."""
    ids: dict[Any, int] = {}
    return [ids.setdefault(item, len(ids)) for item in items]


class RepeatWatcher:
    """Report whether the characters received so far contain k copies in a row.

    Raise ValueError when m or k is below 1.
    """

    def __init__(self, m: int, k: int) -> None:
        _check_positive("m", m)
        _check_positive("k", k)
        self._m = m
        self._needed = m * (k - 1)
        self._last: list[str] = []  # ring buffer that grows to the last m characters
        self._slot = 0  # where the character from m steps ago sits, once the ring is full
        self._run = 0
        self._found = False

    def push(self, character: str) -> bool:
        """Add one character and return whether the text so far contains the repeat.

        Raise ValueError when the argument is not a string of exactly one character.
        """
        if not isinstance(character, str) or len(character) != 1:
            raise ValueError("push takes exactly one character")
        if len(self._last) < self._m:
            self._last.append(character)
        else:
            self._run = self._run + 1 if self._last[self._slot] == character else 0
            self._last[self._slot] = character
            self._slot = (self._slot + 1) % self._m
        if len(self._last) == self._m and self._run >= self._needed:
            self._found = True
        return self._found
