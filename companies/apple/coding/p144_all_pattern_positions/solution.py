"""p144: every start position of a pattern in a string, also as a generator."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Iterator


def _check_pattern(pattern: object) -> None:
    if not isinstance(pattern, str):
        raise TypeError("a pattern must be a string")
    if not pattern:
        raise ValueError("a pattern must hold at least one character")


def _borders(pattern: str) -> list[int]:
    """Return, for each prefix, the length of its longest proper border.

    A border is a string that is both the start and the end of the prefix.
    Entry i belongs to pattern[:i + 1].
    """
    border = [0] * len(pattern)
    length = 0
    for i in range(1, len(pattern)):
        while length and pattern[i] != pattern[length]:
            length = border[length - 1]
        if pattern[i] == pattern[length]:
            length += 1
        border[i] = length
    return border


def _generate(chunks: Iterable[str], pattern: str, overlap: bool) -> Iterator[int]:
    border = _borders(pattern)
    size = len(pattern)
    matched = 0  # the longest start of pattern that the text read so far ends with
    position = 0  # index of the next character
    for chunk in chunks:
        if not isinstance(chunk, str):
            raise TypeError("the text must hold strings only")
        for char in chunk:
            while matched and char != pattern[matched]:
                matched = border[matched - 1]
            if char == pattern[matched]:
                matched += 1
            position += 1
            if matched == size:
                yield position - size
                # Fall back at once, so that pattern[matched] stays in range.
                matched = border[size - 1] if overlap else 0


# ---------------------------------------------------------------- base problem
def find_pattern(s: str, pattern: str) -> list[int]:
    """Return every index at which pattern starts in s, in ascending order.

    Matches may overlap. Raise ValueError for an empty pattern, and TypeError
    when an argument is not a string.
    """
    _check_pattern(pattern)
    if not isinstance(s, str):
        raise TypeError("s must be a string")
    if len(pattern) > len(s):
        return []
    return list(_generate((s,), pattern, True))


# ------------------------------- variant A: the generator of the real interview
def iter_pattern(text: Iterable[str], pattern: str) -> Iterator[int]:
    """Yield the start index of each match, as soon as its last character is read.

    text is a string, or any iterable of strings that are pieces of one long
    text. Indexes count characters from the start of the whole text. No piece is
    read before it is needed. Raise ValueError or TypeError for a bad pattern at
    the time of the call, and TypeError when a piece that is not a string is read.
    """
    _check_pattern(pattern)
    return _generate(text, pattern, True)


# ------------------------------------------------ variant B: no shared characters
def find_separate_matches(s: str, pattern: str) -> list[int]:
    """Return the start indexes that a left to right scan picks without overlap.

    After a match is picked, the next one must start behind its last character.
    Raise the same errors as find_pattern.
    """
    _check_pattern(pattern)
    if not isinstance(s, str):
        raise TypeError("s must be a string")
    return list(_generate((s,), pattern, False))


# ------------------------------------------------------ variant C: many patterns
def find_patterns(s: str, patterns: Iterable[str]) -> dict[str, list[int]]:
    """Return a map from each distinct pattern to all its start indexes in s.

    Keys keep the order of their first appearance in patterns, and a pattern
    without a match has an empty list. Raise TypeError when patterns is a single
    string, and the same errors as find_pattern for a bad argument.
    """
    if not isinstance(s, str):
        raise TypeError("s must be a string")
    if isinstance(patterns, str):
        raise TypeError("patterns must be a collection of strings")
    found: dict[str, list[int]] = {}
    for pattern in patterns:
        _check_pattern(pattern)
        found[pattern] = []

    # A trie of all patterns. Node 0 is the empty string.
    children: list[dict[str, int]] = [{}]
    ends: list[str] = [""]  # the pattern that is spelled by the path to a node
    for pattern in found:
        node = 0
        for char in pattern:
            if char not in children[node]:
                children[node][char] = len(children)
                children.append({})
                ends.append("")
            node = children[node][char]
        ends[node] = pattern

    # fail[v]: the longest proper ending of v's string that is also in the trie.
    # shorter[v]: the nearest node on the fail chain of v that ends a pattern.
    fail = [0] * len(children)
    shorter = [0] * len(children)
    queue = deque(children[0].values())
    while queue:
        node = queue.popleft()
        shorter[node] = fail[node] if ends[fail[node]] else shorter[fail[node]]
        for char, child in children[node].items():
            back = fail[node]
            while back and char not in children[back]:
                back = fail[back]
            fail[child] = children[back].get(char, 0)
            queue.append(child)

    node = 0
    for index, char in enumerate(s):
        while node and char not in children[node]:
            node = fail[node]
        node = children[node].get(char, 0)
        hit = node if ends[node] else shorter[node]
        while hit:
            found[ends[hit]].append(index + 1 - len(ends[hit]))
            hit = shorter[hit]
    return found
