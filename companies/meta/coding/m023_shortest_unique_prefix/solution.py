"""Reference solution for m023: shortest unique prefix for every word."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence


class _Node:
    """One trie node. It stands for the prefix spelled on the path from the root."""

    __slots__ = ("children", "passing", "ending")

    def __init__(self) -> None:
        self.children: Dict[str, _Node] = {}
        self.passing = 0  # entries that start with this prefix
        self.ending = 0  # entries that are exactly this prefix


def _check_word(word: str) -> None:
    if not isinstance(word, str):
        raise ValueError("every word must be a string")


def _check_words(words: Sequence[str]) -> None:
    # A bare string is a sequence of characters, so it would pass silently.
    if isinstance(words, str):
        raise ValueError("words must be a list of strings, not one string")
    for word in words:
        _check_word(word)


def _insert(root: _Node, word: str) -> None:
    """Add one entry and count it on every node of its path."""
    node = root
    for char in word:
        child = node.children.get(char)
        if child is None:
            child = node.children[char] = _Node()
        child.passing += 1
        node = child
    node.ending += 1


def _first_unique(root: _Node, word: str) -> Optional[str]:
    """Return the shortest prefix of an inserted word with count 1, or None."""
    node = root
    for length, char in enumerate(word, start=1):
        node = node.children[char]
        if node.passing == 1:
            return word[:length]
    return None


def shortest_unique_prefixes(words: Sequence[str]) -> List[str]:
    """Return, for each word in input order, its shortest identifying prefix.

    A prefix identifies a word when no other entry starts with it. It is
    never empty. words stays unchanged. Raise ValueError when an entry is not
    a string, is empty, repeats, or is a prefix of another entry.
    """
    result: List[str] = []
    for word, prefix in zip(words, shortest_unique_prefixes_or_none(words)):
        if prefix is None:
            raise ValueError(f"no prefix identifies {word!r}")
        result.append(prefix)
    return result


def shortest_unique_prefixes_or_none(words: Sequence[str]) -> List[Optional[str]]:
    """Return, for each word in input order, its shortest identifying prefix.

    Words may be empty, may repeat and may be prefixes of other words. The
    result holds None where no non-empty prefix identifies the word. words
    stays unchanged. Raise ValueError when an entry is not a string.
    """
    _check_words(words)
    root = _Node()
    # Finish all insertions first, because a later word can raise a count.
    for word in words:
        _insert(root, word)
    return [_first_unique(root, word) for word in words]


def shortest_unique_prefixes_or_word(words: Sequence[str]) -> List[str]:
    """Return, for each word in input order, its shortest identifying prefix.

    Words may be empty, may repeat and may be prefixes of other words. The
    result holds the whole word where no non-empty prefix identifies it.
    words stays unchanged. Raise ValueError when an entry is not a string.
    """
    found = shortest_unique_prefixes_or_none(words)
    return [word if prefix is None else prefix for word, prefix in zip(words, found)]


class WordRegistry:
    """A changing collection of words that reports identifying prefixes."""

    def __init__(self) -> None:
        """Start with no registered words."""
        self._root = _Node()

    def add(self, word: str) -> None:
        """Register one copy of word. Raise ValueError when it is not a string."""
        _check_word(word)
        _insert(self._root, word)

    def remove(self, word: str) -> None:
        """Remove one copy of word.

        Raise ValueError, and change nothing, when word is not registered.
        """
        self._require(word)  # check before the first count changes
        node = self._root
        for char in word:
            child = node.children[char]
            child.passing -= 1
            if child.passing == 0:
                # No entry uses this branch now, so drop all of it.
                del node.children[char]
                return
            node = child
        node.ending -= 1

    def shortest_unique_prefix(self, word: str) -> Optional[str]:
        """Return the shortest non-empty prefix that only this entry starts with.

        Return None when there is none, for example when two copies of word are
        registered. Raise ValueError when word is not registered.
        """
        self._require(word)
        return _first_unique(self._root, word)

    def _require(self, word: str) -> None:
        """Raise ValueError unless at least one copy of word is registered."""
        _check_word(word)
        node: Optional[_Node] = self._root
        for char in word:
            node = node.children.get(char)
            if node is None:
                break
        if node is None or node.ending == 0:
            raise ValueError(f"{word!r} is not registered")
