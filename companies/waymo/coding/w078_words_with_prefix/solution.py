"""w078: return all words in a list that start with a prefix."""

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Iterable, Sequence
from heapq import nsmallest


def _check_word(word: str) -> None:
    """Raise ValueError unless word is a non-empty string."""
    if not isinstance(word, str) or not word:
        raise ValueError(f"a word must be a non-empty string, got {word!r}")


def _check_prefix(prefix: str) -> None:
    """Raise ValueError unless prefix is a string. It may be empty."""
    if not isinstance(prefix, str):
        raise ValueError(f"a prefix must be a string, got {prefix!r}")


class _Node:
    """One trie node. The path from the root to it spells a prefix."""

    __slots__ = ("children", "word")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        # The word that ends here, or None. It works as the end-of-word flag,
        # and the search does not need to rebuild the word from the path.
        self.word: str | None = None


class PrefixIndex:
    """A set of words that answers prefix questions in alphabetical order."""

    def __init__(self, words: Iterable[str] = ()) -> None:
        """Store the words. Raise ValueError for an empty word or a non-string."""
        self._root = _Node()
        for word in words:
            self.add(word)

    def add(self, word: str) -> None:
        """Store one word. Storing it again changes nothing."""
        _check_word(word)
        node = self._root
        for char in word:
            if char not in node.children:
                node.children[char] = _Node()
            node = node.children[char]
        node.word = word

    def find_all_by_prefix(self, prefix: str) -> list[str]:
        """Return every stored word that starts with prefix, in alphabetical order."""
        _check_prefix(prefix)
        node = self._root
        for char in prefix:
            if char not in node.children:
                return []
            node = node.children[char]

        found: list[str] = []
        stack = [node]  # an explicit stack, so a long word cannot overflow recursion
        while stack:
            node = stack.pop()
            if node.word is not None:
                found.append(node.word)
            # The smallest character goes on last, so it comes off first.
            for char in sorted(node.children, reverse=True):
                stack.append(node.children[char])
        return found

    def remove(self, word: str) -> bool:
        """Remove one word. Return False when it is not stored."""
        _check_word(word)
        path = [self._root]
        for char in word:
            if char not in path[-1].children:
                return False
            path.append(path[-1].children[char])
        if path[-1].word is None:
            return False
        path[-1].word = None
        # Drop the nodes that only this word used, from the last one upward.
        for depth in range(len(word), 0, -1):
            if path[depth].children or path[depth].word is not None:
                break
            del path[depth - 1].children[word[depth - 1]]
        return True

    def prefix_count(self) -> int:
        """Return the number of different non-empty prefixes of the stored words."""
        total = 0
        stack = [self._root]
        while stack:
            children = stack.pop().children
            total += len(children)
            stack.extend(children.values())
        return total


class _ScoredNode:
    """One trie node that also keeps the best words at or below it."""

    __slots__ = ("children", "word", "best")

    def __init__(self) -> None:
        self.children: dict[str, _ScoredNode] = {}
        self.word: str | None = None
        self.best: list[str] = []


class ScoredPrefixIndex:
    """Variant 1: words with scores. Return the best ones for a prefix."""

    def __init__(self, limit: int = 3) -> None:
        """Support top_k for every k up to limit. The limit must be at least 1."""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError(f"limit must be an integer of at least 1, got {limit!r}")
        self._limit = limit
        self._scores: dict[str, float] = {}
        self._root = _ScoredNode()

    def set_score(self, word: str, score: float) -> None:
        """Store a word with its score, or replace the score of a stored word."""
        _check_word(word)
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError(f"a score must be a number, got {score!r}")
        if isinstance(score, float) and not math.isfinite(score):
            raise ValueError("a score must be finite")
        self._scores[word] = score
        path = [self._root]
        for char in word:
            if char not in path[-1].children:
                path[-1].children[char] = _ScoredNode()
            path.append(path[-1].children[char])
        path[-1].word = word
        self._refresh(word, path)

    def remove(self, word: str) -> bool:
        """Remove one word. Return False when it is not stored."""
        _check_word(word)
        if word not in self._scores:
            return False
        del self._scores[word]
        path = [self._root]
        for char in word:
            path.append(path[-1].children[char])
        path[-1].word = None
        self._refresh(word, path)
        return True

    def _refresh(self, word: str, path: list[_ScoredNode]) -> None:
        """Rebuild the best lists on the path, from the last node to the root."""
        for depth in range(len(word), -1, -1):
            node = path[depth]
            pool = [] if node.word is None else [node.word]
            for child in node.children.values():
                pool.extend(child.best)
            if not pool and depth:
                del path[depth - 1].children[word[depth - 1]]  # nothing is below
            node.best = nsmallest(self._limit, pool, key=lambda w: (-self._scores[w], w))

    def top_k(self, prefix: str, k: int) -> list[str]:
        """Return the k words with the highest scores that start with prefix.

        The best word comes first, and equal scores are in alphabetical order.
        Return fewer words when fewer match. Raise ValueError unless k is an
        integer from 1 to the limit.
        """
        _check_prefix(prefix)
        if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= self._limit:
            raise ValueError(f"k must be an integer from 1 to {self._limit}, got {k!r}")
        node = self._root
        for char in prefix:
            if char not in node.children:
                return []
            node = node.children[char]
        return node.best[:k]


class LowercasePrefixIndex:
    """Variant 2: every word uses only the letters a to z."""

    # A node is a list of 27 slots: one child for each letter, then the word.
    _WORD = 26

    def __init__(self, words: Iterable[str] = ()) -> None:
        """Store the words. Raise ValueError for any other character."""
        self._root: list = [None] * 27
        for word in words:
            _check_word(word)
            if not all("a" <= char <= "z" for char in word):
                raise ValueError(f"expected only the letters a to z, got {word!r}")
            node = self._root
            for char in word:
                slot = ord(char) - ord("a")
                if node[slot] is None:
                    node[slot] = [None] * 27
                node = node[slot]
            node[self._WORD] = word

    def find_all_by_prefix(self, prefix: str) -> list[str]:
        """Return every stored word that starts with prefix, in alphabetical order."""
        _check_prefix(prefix)
        node = self._root
        for char in prefix:
            if not "a" <= char <= "z" or node[ord(char) - ord("a")] is None:
                return []
            node = node[ord(char) - ord("a")]
        found: list[str] = []
        stack = [node]
        while stack:
            node = stack.pop()
            if node[self._WORD] is not None:
                found.append(node[self._WORD])
            stack.extend(node[slot] for slot in range(25, -1, -1) if node[slot] is not None)
        return found


def find_in_sorted(sorted_words: Sequence[str], prefix: str) -> list[str]:
    """Variant 3: return the words that start with prefix from an ascending sequence.

    The order is trusted. A word that appears twice is returned twice.
    """
    _check_prefix(prefix)
    first = bisect_left(sorted_words, prefix)
    # From here on, all matches come before all other words.
    end = bisect_left(
        sorted_words, True, lo=first, key=lambda word: not word.startswith(prefix)
    )
    return list(sorted_words[first:end])
