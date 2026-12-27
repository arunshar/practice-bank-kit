"""Reference solution for m042: group anagrams."""
from __future__ import annotations

from typing import Dict, FrozenSet, Iterable, List, Sequence, Tuple


def _check_words(words: Sequence[str]) -> None:
    """Raise ValueError unless words is a list-like of strings."""
    # A bare string is itself a sequence of strings, so it needs its own check.
    if isinstance(words, str):
        raise ValueError("words must be a list of strings, not one string")
    for word in words:
        if not isinstance(word, str):
            raise ValueError("every word must be a string")


def group_anagrams(words: Sequence[str]) -> List[List[str]]:
    """Return the words split into groups of anagrams.

    Two words share a group exactly when they hold the same characters with
    the same counts. Groups and their members may come in any order.
    Return [] for an empty list. words stays unchanged.
    Raise ValueError when words is a single string or a member is not a string.
    """
    _check_words(words)
    groups: Dict[str, List[str]] = {}
    for word in words:
        # Anagrams become the same string once their characters are sorted.
        key = "".join(sorted(word))
        groups.setdefault(key, []).append(word)
    return list(groups.values())


def group_anagrams_by_size(words: Sequence[str]) -> List[List[str]]:
    """Return the groups of anagrams, largest group first.

    Groups of equal size keep the order in which their first members appear
    in words. Members of a group keep their input order.
    Return [] for an empty list. words stays unchanged.
    Raise ValueError when words is a single string or a member is not a string.
    """
    # The dict keeps first-seen order, and Python's sort is stable even with
    # reverse=True, so ties already follow the required order.
    return sorted(group_anagrams(words), key=len, reverse=True)


def group_lowercase_anagrams(words: Sequence[str]) -> List[List[str]]:
    """Return the groups of anagrams for words made only of letters a to z.

    Groups and their members may come in any order. Return [] for an empty
    list. words stays unchanged. Raise ValueError when words is a single
    string, a member is not a string, or a character is outside a to z.
    """
    _check_words(words)
    groups: Dict[Tuple[int, ...], List[str]] = {}
    for word in words:
        counts = [0] * 26
        for char in word:
            slot = ord(char) - ord("a")
            # Without this check a negative slot would index from the end.
            if not 0 <= slot < 26:
                raise ValueError("every character must be a letter a to z")
            counts[slot] += 1
        # Lists cannot be dictionary keys, so freeze the counts in a tuple.
        groups.setdefault(tuple(counts), []).append(word)
    return list(groups.values())


def group_chunked_words(chunked_words: Iterable[Iterable[str]]) -> List[List[int]]:
    """Return groups of word positions, where each word arrives in pieces.

    Each word is an iterable of strings, and the word is those pieces joined
    in order. Positions count from 0. Groups are ordered by their smallest
    position, and positions rise inside a group. Return [] for no words.
    Raise ValueError when chunked_words is a single string or a piece is not
    a string.
    """
    if isinstance(chunked_words, str):
        raise ValueError("chunked_words must hold words, not one string")
    groups: Dict[FrozenSet[Tuple[str, int]], List[int]] = {}
    for position, pieces in enumerate(chunked_words):
        # Only the counts stay in memory. The pieces are read once and dropped.
        counts: Dict[str, int] = {}
        for piece in pieces:
            if not isinstance(piece, str):
                raise ValueError("every piece must be a string")
            for char in piece:
                counts[char] = counts.get(char, 0) + 1
        # A frozenset ignores the order in which characters were first seen.
        groups.setdefault(frozenset(counts.items()), []).append(position)
    return list(groups.values())
