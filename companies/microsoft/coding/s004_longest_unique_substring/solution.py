"""Reference solution for s004: longest substring without repeating characters,
returning the substring.
"""
from __future__ import annotations

from typing import Iterable


def _check_text(text: str) -> None:
    if not isinstance(text, str):
        raise ValueError(f"expected a str, got {type(text).__name__}")


def _best_window(text: str) -> tuple[int, int]:
    """Return (start, length) of the first longest window with distinct characters."""
    last_seen: dict[str, int] = {}
    left = 0  # the window is text[left..right], and left never moves back
    best_start = best_length = 0
    for right, character in enumerate(text):
        # A copy before `left` is already outside the window, so max ignores it.
        left = max(left, last_seen.get(character, -1) + 1)
        last_seen[character] = right
        length = right - left + 1
        if length > best_length:  # strict, so the earliest window wins a tie
            best_start, best_length = left, length
    return best_start, best_length


def longest_distinct_length(text: str) -> int:
    """Return the length of the longest contiguous piece with no repeated character.

    Raise ValueError when text is not a str.
    """
    _check_text(text)
    return _best_window(text)[1]


def longest_distinct_substring(text: str) -> str:
    """Return the longest contiguous piece with no repeated character.

    The piece that starts first wins a tie. Raise ValueError when text is not a str.
    """
    _check_text(text)
    start, length = _best_window(text)
    return text[start:start + length]


def longest_distinct_substring_first_version(text: str) -> str:
    """Return the same piece as longest_distinct_substring, for every input.

    This is the version to write first and then improve. Raise ValueError when text
    is not a str.
    """
    _check_text(text)
    window: set[str] = set()  # exactly the characters of text[left..right]
    left = 0
    best_start = best_length = 0
    for right, character in enumerate(text):
        # left makes at most n moves in total, so the whole scan makes at most 2n.
        while character in window:
            window.remove(text[left])
            left += 1
        window.add(character)
        length = right - left + 1
        if length > best_length:
            best_start, best_length = left, length
    return text[best_start:best_start + best_length]


def longest_with_limit(text: str, limit: int) -> int:
    """Return the greatest length of a contiguous piece in which every character
    occurs at most limit times.

    Raise ValueError when text is not a str or limit is not an int of at least 1.
    """
    _check_text(text)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError(f"limit must be an int of at least 1, got {limit!r}")
    counts: dict[str, int] = {}
    left = best = 0
    for right, character in enumerate(text):
        counts[character] = counts.get(character, 0) + 1
        # Only the new character can be over the limit, so watch that one count.
        while counts[character] > limit:
            counts[text[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best


class DistinctStream:
    """Characters arrive one at a time, and the best length so far can be read
    at any moment."""

    def __init__(self) -> None:
        self._last_seen: dict[str, int] = {}
        self._position = 0  # index of the next character
        self._left = 0
        self._best = 0

    def add(self, character: str) -> None:
        """Append one character. Raise ValueError, and change nothing, when the
        argument is not a str of length 1."""
        if not isinstance(character, str) or len(character) != 1:
            raise ValueError(f"expected one character, got {character!r}")
        self._left = max(self._left, self._last_seen.get(character, -1) + 1)
        self._last_seen[character] = self._position
        self._position += 1
        self._best = max(self._best, self._position - self._left)

    def best(self) -> int:
        """Return the length of the longest contiguous piece without a repeated
        character among all characters added so far, or 0 when there are none."""
        return self._best


def _distinct_prefix(text: str) -> str:
    """Return the longest prefix of text without a repeated character."""
    seen: set[str] = set()
    for index, character in enumerate(text):
        if character in seen:
            return text[:index]
        seen.add(character)
    return text


# A block summary is (best length, longest distinct prefix, longest distinct
# suffix, whether the whole block is distinct).
_Summary = tuple[int, str, str, bool]


def _summarize(block: str) -> _Summary:
    prefix = _distinct_prefix(block)
    suffix = _distinct_prefix(block[::-1])[::-1]
    return _best_window(block)[1], prefix, suffix, len(prefix) == len(block)


def _merge(a: _Summary, b: _Summary) -> _Summary:
    """Combine the summaries of two neighboring blocks, with a before b."""
    best_a, prefix_a, suffix_a, whole_a = a
    best_b, prefix_b, suffix_b, whole_b = b
    # A window across the cut is a suffix of a plus a prefix of b, both distinct.
    crossing = _best_window(suffix_a + prefix_b)[1]
    # The prefix can grow into b only when all of a is distinct, and vice versa.
    prefix = _distinct_prefix(prefix_a + prefix_b) if whole_a else prefix_a
    suffix = (
        _distinct_prefix((suffix_a + suffix_b)[::-1])[::-1] if whole_b else suffix_b
    )
    whole = whole_a and whole_b and len(prefix) == len(prefix_a) + len(prefix_b)
    return max(best_a, best_b, crossing), prefix, suffix, whole


def longest_distinct_in_blocks(blocks: Iterable[str]) -> int:
    """Return the length of the longest contiguous piece with no repeated character
    in the text that the blocks form when they are joined in order.

    A piece may cross block borders. Raise ValueError when a block is not a str.
    """
    summaries: list[_Summary] = []
    for block in blocks:
        _check_text(block)
        summaries.append(_summarize(block))
    # Merge neighbors in rounds, as a group of machines would do in a tree.
    while len(summaries) > 1:
        merged = [
            _merge(summaries[i], summaries[i + 1])
            for i in range(0, len(summaries) - 1, 2)
        ]
        if len(summaries) % 2:
            merged.append(summaries[-1])  # the last one has no partner this round
        summaries = merged
    return summaries[0][0] if summaries else 0
