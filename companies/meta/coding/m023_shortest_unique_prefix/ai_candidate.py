"""Shortest unique prefix for every word.

The list functions sort the words. All words that share a prefix sit next to
each other in sorted order, so each word only has to be compared with its two
sorted neighbors. WordRegistry keeps a counting trie, which supports changes.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

END = "$"


class _Node:
    """One trie node, reached by spelling a prefix from the root."""

    __slots__ = ("children", "count")

    def __init__(self) -> None:
        self.children: Dict[str, _Node] = {}
        self.count = 0


def _check_word(word: str) -> None:
    if not isinstance(word, str):
        raise ValueError("every word must be a string")


def _check_words(words: Sequence[str]) -> None:
    if isinstance(words, str):
        raise ValueError("words must be a list of strings, not one string")
    for word in words:
        _check_word(word)


def _common_length(first: str, second: str) -> int:
    """Return the length of the longest common prefix of two words."""
    length = 0
    for a, b in zip(first, second):
        if a != b:
            break
        length += 1
    return length


def _shared_lengths(words: Sequence[str]) -> List[int]:
    """Return, for each word, the longest prefix length it shares with another entry."""
    order = sorted(range(len(words)), key=words.__getitem__)
    shared = [0] * len(words)
    for left, right in zip(order, order[1:]):
        common = _common_length(words[left], words[right])
        shared[left] = max(shared[left], common)
        shared[right] = max(shared[right], common)
    return shared


def shortest_unique_prefixes(words: Sequence[str]) -> List[str]:
    """Return the shortest identifying prefix of each word, in input order.

    Raise ValueError when an entry is not a string, is empty, repeats, or is a
    prefix of another entry.
    """
    result: List[str] = []
    for word, prefix in zip(words, shortest_unique_prefixes_or_none(words)):
        if prefix is None:
            raise ValueError(f"no prefix identifies {word!r}")
        result.append(prefix)
    return result


def shortest_unique_prefixes_or_none(words: Sequence[str]) -> List[Optional[str]]:
    """Return the shortest identifying prefix of each word, in input order.

    The result holds None where no non-empty prefix identifies the word. Raise
    ValueError when an entry is not a string.
    """
    _check_words(words)
    shared = _shared_lengths(words)
    return [word[:length + 1] or None for word, length in zip(words, shared)]


def shortest_unique_prefixes_or_word(words: Sequence[str]) -> List[str]:
    """Return the shortest identifying prefix of each word, in input order.

    The result holds the whole word where no non-empty prefix identifies it.
    Raise ValueError when an entry is not a string.
    """
    prefixes = shortest_unique_prefixes_or_none(words)
    return [word if prefix is None else prefix for word, prefix in zip(words, prefixes)]


class WordRegistry:
    """A changing collection of words that reports identifying prefixes."""

    def __init__(self) -> None:
        """Start with no registered words."""
        self._root = _Node()

    def add(self, word: str) -> None:
        """Register one copy of word. Raise ValueError when it is not a string."""
        _check_word(word)
        node = self._root
        for char in word + END:
            node = node.children.setdefault(char, _Node())
            node.count += 1

    def remove(self, word: str) -> None:
        """Remove one copy of word and free the trie branch that it no longer needs.

        Raise ValueError, and change nothing, when word is not registered.
        """
        _check_word(word)
        node = self._root
        for char in word + END:
            child = node.children.get(char)
            if child is None:
                raise ValueError(f"{word!r} is not registered")
            child.count -= 1
            if child.count == 0:
                del node.children[char]
                return
            node = child

    def shortest_unique_prefix(self, word: str) -> Optional[str]:
        """Return the shortest non-empty prefix that only this entry starts with.

        Return None when there is none. Raise ValueError when word is not
        registered.
        """
        self._require(word)
        node = self._root
        for length, char in enumerate(word, start=1):
            node = node.children[char]
            if node.count == 1:
                return word[:length]
        return None

    def _require(self, word: str) -> None:
        """Raise ValueError unless at least one copy of word is registered."""
        _check_word(word)
        node = self._root
        for char in word + END:
            child = node.children.get(char)
            if child is None:
                raise ValueError(f"{word!r} is not registered")
            node = child
