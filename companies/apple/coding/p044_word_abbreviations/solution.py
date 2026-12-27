"""p044: shortest unique word abbreviations."""

from __future__ import annotations

from typing import Iterable

_ASCII_DIGITS = frozenset("0123456789")


class _Node:
    """One trie node. `count` is the number of words that pass through it."""

    __slots__ = ("count", "children")

    def __init__(self) -> None:
        self.count = 0
        self.children: dict[str, _Node] = {}


def _check_word(word: object) -> None:
    if not isinstance(word, str) or not word:
        raise ValueError("each word must be a non-empty string")
    if any(ch in _ASCII_DIGITS for ch in word):
        raise ValueError("a word must not contain the digits 0 to 9")


def _group_key(word: str) -> tuple[int, str, str]:
    # Only words that agree on all three values can ever collide.
    return len(word), word[0], word[-1]


def abbreviate_words(words: Iterable[str]) -> list[str]:
    """Return the abbreviation of every word, in input order.

    Each result is the shortest prefix that no colliding word shares, then the
    number of hidden letters, then the last letter. A word is returned
    unchanged when its abbreviation would not be shorter than the word.

    Raise ValueError if a word is not a string, is empty, contains one of the
    digits 0 to 9, or appears twice.
    """
    ordered = list(words)
    live = LiveAbbreviator()
    for word in ordered:
        live.add(word)
    return [live.abbreviation(word) for word in ordered]


class LiveAbbreviator:
    """Keeps a growing set of distinct words and abbreviates any of them."""

    def __init__(self) -> None:
        self._words: set[str] = set()
        # The root of each trie stands for the one-letter prefix.
        self._roots: dict[tuple[int, str, str], _Node] = {}

    def add(self, word: str) -> None:
        """Add one word and return None.

        Raise ValueError, and change nothing, if the word is not a string, is
        empty, contains one of the digits 0 to 9, or was added before.
        """
        _check_word(word)
        if word in self._words:
            raise ValueError("words must be distinct")
        self._words.add(word)

        node = self._roots.setdefault(_group_key(word), _Node())
        node.count += 1
        for i in range(1, len(word)):
            child = node.children.get(word[i])
            if child is None:
                child = node.children[word[i]] = _Node()
            child.count += 1
            node = child

    def abbreviation(self, word: str) -> str:
        """Return the abbreviation of `word` among all words added so far.

        Raise KeyError if the word was never added.
        """
        if word not in self._words:
            raise KeyError(word)

        length = len(word)
        node = self._roots[_group_key(word)]
        prefix_len = 1
        # Hiding h letters replaces them with len(str(h)) digits, so the
        # result is shorter than the word only when h >= 2.
        while length - prefix_len - 1 >= 2:
            if node.count == 1:  # no other word shares this prefix
                hidden = length - prefix_len - 1
                return f"{word[:prefix_len]}{hidden}{word[-1]}"
            node = node.children[word[prefix_len]]
            prefix_len += 1
        return word
