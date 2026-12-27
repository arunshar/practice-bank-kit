"""Reference solution for a090: split a string into dictionary words."""

from __future__ import annotations

from typing import Callable, Iterator, Optional

IsWord = Callable[[str], bool]


def _window(max_word_length: Optional[int], length: int) -> int:
    """Return the longest piece worth trying for a text of this length."""
    if max_word_length is None:
        return length
    if max_word_length < 1:
        raise ValueError("max_word_length must be at least 1")
    return min(max_word_length, length)


def _join_cuts(text: str, previous_cut: list[int]) -> list[str]:
    """Walk back from the end of the text and return the pieces in order."""
    pieces: list[str] = []
    end = len(text)
    while end > 0:
        start = previous_cut[end]
        pieces.append(text[start:end])
        end = start
    pieces.reverse()
    return pieces


def split_into_words(
    text: str, is_word: IsWord, max_word_length: Optional[int] = None
) -> list[str]:
    """Return any one list of valid words that joins to text.

    The empty text returns []. Pieces longer than max_word_length are not used.
    Raise ValueError when no valid split exists or max_word_length is below 1.
    """
    pieces = split_or_none(text, is_word, max_word_length)
    if pieces is None:
        raise ValueError("the text has no valid split")
    return pieces


def split_or_none(
    text: str, is_word: IsWord, max_word_length: Optional[int] = None
) -> Optional[list[str]]:
    """Return one list of valid words that joins to text, or None if there is none.

    The empty text returns []. Pieces longer than max_word_length are not used.
    Raise ValueError when max_word_length is below 1.
    """
    n = len(text)
    window = _window(max_word_length, n)
    # previous_cut[end] is where the last word of a valid split of text[:end]
    # starts. The value -1 means that text[:end] has no valid split.
    previous_cut = [-1] * (n + 1)
    previous_cut[0] = 0  # The empty prefix is valid and has no last word.
    for end in range(1, n + 1):
        for start in range(end - 1, end - window - 1, -1):
            if start < 0:
                break
            # The cheap array check comes first, so the helper is called only
            # when the text before the candidate word is already solved.
            if previous_cut[start] != -1 and is_word(text[start:end]):
                previous_cut[end] = start
                break  # One valid split of this prefix is enough.
    if previous_cut[n] == -1:
        return None
    return _join_cuts(text, previous_cut)


def fewest_words_split(text: str, is_word: IsWord) -> Optional[list[str]]:
    """Return a valid split with the fewest words, or None if there is none.

    Any split with the smallest number of words is accepted.
    """
    n = len(text)
    unreachable = n + 1  # A split of n characters has at most n words.
    fewest = [0] + [unreachable] * n
    previous_cut = [0] * (n + 1)
    for end in range(1, n + 1):
        for start in range(end):
            # Skip starts that cannot improve the answer, which saves calls.
            if fewest[start] + 1 < fewest[end] and is_word(text[start:end]):
                fewest[end] = fewest[start] + 1
                previous_cut[end] = start
    if fewest[n] == unreachable:
        return None
    return _join_cuts(text, previous_cut)


def count_splits(text: str, is_word: IsWord) -> int:
    """Return the number of different valid splits. The empty text has one."""
    n = len(text)
    ways = [1] + [0] * n
    for end in range(1, n + 1):
        for start in range(end):
            if ways[start] and is_word(text[start:end]):
                ways[end] += ways[start]
    return ways[n]


def all_splits(text: str, is_word: IsWord) -> list[list[str]]:
    """Return every valid split.

    A split with a shorter first word comes earlier, then the second word
    decides, and so on. The empty text returns [[]].
    """
    n = len(text)
    if n == 0:
        return [[]]
    # next_cuts[start] lists the ends of words that begin at start and leave a
    # remainder that can also be split. An empty list marks a dead end.
    next_cuts: list[list[int]] = [[] for _ in range(n)]
    for start in range(n - 1, -1, -1):
        for end in range(start + 1, n + 1):
            if (end == n or next_cuts[end]) and is_word(text[start:end]):
                next_cuts[start].append(end)

    results: list[list[str]] = []
    cuts = [0]
    # An explicit stack avoids Python's recursion limit on long texts.
    stack: list[Iterator[int]] = [iter(next_cuts[0])]
    while stack:
        end = next(stack[-1], None)
        if end is None:
            stack.pop()
            cuts.pop()
        elif end == n:
            bounds = cuts + [n]
            results.append([text[a:b] for a, b in zip(bounds, bounds[1:])])
        else:
            cuts.append(end)
            stack.append(iter(next_cuts[end]))
    return results
