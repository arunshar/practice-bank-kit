"""Longest substring without repeating characters.

Every function uses a sliding window over the text. The module covers the length,
the substring itself, a variant with a limit per character, an online version for
streams, and a divide-and-conquer version for text that is split into blocks.
"""
from __future__ import annotations

from typing import Iterable, NamedTuple


def _require_str(value: object) -> None:
    if not isinstance(value, str):
        raise ValueError(f"expected a str, got {type(value).__name__}")


def _longest_window(text: str) -> tuple[int, int]:
    """Return (start, length) of the first longest window of distinct characters."""
    last_index: dict[str, int] = {}
    start = 0
    best_start, best_length = 0, 0
    for end, character in enumerate(text):
        previous = last_index.get(character, -1)
        if previous >= start:
            start = previous + 1
        last_index[character] = end
        if end - start + 1 > best_length:
            best_start, best_length = start, end - start + 1
    return best_start, best_length


def longest_distinct_length(text: str) -> int:
    """Return the length of the longest contiguous piece with no repeated character.

    Raises ValueError when text is not a str.
    """
    _require_str(text)
    _, length = _longest_window(text)
    return length


def longest_distinct_substring(text: str) -> str:
    """Return the longest contiguous piece with no repeated character.

    The earliest piece wins a tie. Raises ValueError when text is not a str.
    """
    _require_str(text)
    start, length = _longest_window(text)
    return text[start:start + length]


def longest_distinct_substring_first_version(text: str) -> str:
    """Return the same piece as longest_distinct_substring, using a set window.

    Each character enters and leaves the window at most once, so the scan takes at
    most 2n steps. Raises ValueError when text is not a str.
    """
    _require_str(text)
    in_window: set[str] = set()
    start = 0
    best_start, best_length = 0, 0
    for end, character in enumerate(text):
        while character in in_window:
            in_window.discard(text[start])
            start += 1
        in_window.add(character)
        if len(in_window) > best_length:
            best_start, best_length = start, len(in_window)
    return text[best_start:best_start + best_length]


def longest_with_limit(text: str, limit: int) -> int:
    """Return the greatest length of a contiguous piece in which every character
    occurs at most limit times.

    Runs in O(n) time with a sliding window of counts. Raises ValueError when text is
    not a str or limit is not an int of at least 1.
    """
    _require_str(text)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError(f"limit must be an int of at least 1, got {limit!r}")
    counts: dict[str, int] = {}
    start = 0
    best = 0
    for end, character in enumerate(text):
        counts[character] = counts.get(character, 0) + 1
        while max(counts.values()) > limit:
            leaving = text[start]
            counts[leaving] -= 1
            if counts[leaving] == 0:
                del counts[leaving]
            start += 1
        best = max(best, end - start + 1)
    return best


class DistinctStream:
    """Track the longest run of distinct characters while characters arrive one at
    a time. Both operations take O(1) expected time."""

    def __init__(self) -> None:
        self._last_index: dict[str, int] = {}
        self._start = 0
        self._count = 0
        self._best = 0

    def add(self, character: str) -> None:
        """Append one character.

        Raises ValueError, and leaves the stream unchanged, when the argument is not a
        str of length 1.
        """
        if not isinstance(character, str) or len(character) != 1:
            raise ValueError(f"expected one character, got {character!r}")
        if character in self._last_index:
            self._start = self._last_index[character] + 1
        self._last_index[character] = self._count
        self._count += 1
        self._best = max(self._best, self._count - self._start)

    def best(self) -> int:
        """Return the best length so far, or 0 before the first character."""
        return self._best


class _Summary(NamedTuple):
    """What one block must report so that neighboring blocks can be merged."""

    best: int
    prefix: str  # longest prefix with distinct characters
    suffix: str  # longest suffix with distinct characters
    all_distinct: bool  # True when the whole block has distinct characters


def _distinct_prefix(text: str) -> str:
    seen: set[str] = set()
    for index, character in enumerate(text):
        if character in seen:
            return text[:index]
        seen.add(character)
    return text


def _distinct_suffix(text: str) -> str:
    return _distinct_prefix(text[::-1])[::-1]


def _summarize(block: str) -> _Summary:
    prefix = _distinct_prefix(block)
    return _Summary(
        best=_longest_window(block)[1],
        prefix=prefix,
        suffix=_distinct_suffix(block),
        all_distinct=len(prefix) == len(block),
    )


def _merge(left: _Summary, right: _Summary) -> _Summary:
    """Combine the summaries of two neighboring blocks."""
    crossing = _longest_window(left.suffix + right.prefix)[1]
    prefix = left.prefix
    if left.all_distinct:
        prefix = _distinct_prefix(left.prefix + right.prefix)
    suffix = right.suffix
    if right.all_distinct:
        suffix = _distinct_suffix(left.suffix + right.suffix)
    return _Summary(
        best=max(left.best, right.best, crossing),
        prefix=prefix,
        suffix=suffix,
        all_distinct=left.all_distinct and right.all_distinct,
    )


def longest_distinct_in_blocks(blocks: Iterable[str]) -> int:
    """Return the length of the longest contiguous piece with no repeated character
    in the text formed by joining the blocks in order.

    The summaries are merged in a balanced tree, as separate machines would do.
    Raises ValueError when a block is not a str.
    """
    level: list[_Summary] = []
    for block in blocks:
        _require_str(block)
        level.append(_summarize(block))
    if not level:
        return 0
    while len(level) > 1:
        next_level = [
            _merge(level[i], level[i + 1]) for i in range(0, len(level) - 1, 2)
        ]
        if len(level) % 2 == 1:
            next_level.append(level[-1])
        level = next_level
    return level[0].best
