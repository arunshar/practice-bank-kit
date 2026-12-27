"""q022: a word dictionary with insert, search and prefix search."""

from __future__ import annotations

from typing import Iterable, Optional

ANY_CHARACTER = "."


class _Node:
    """One node of the trie. The path from the root to it spells a prefix."""

    __slots__ = ("children", "is_word")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.is_word = False


def _check_text(text: str, name: str) -> None:
    if not isinstance(text, str):
        raise ValueError(f"{name} must be a string")


def _check_word(word: str) -> None:
    _check_text(word, "word")
    if not word:
        raise ValueError("a dictionary word must not be empty")


class WordDictionary:
    """A set of words that answers questions about whole words and prefixes.

    Case matters, and a word may hold any characters. Every method raises
    ValueError when it receives something that is not a string where it needs one.
    """

    def __init__(self, words: Iterable[str] = ()) -> None:
        """Start with the given words. Raise ValueError for a single string or an empty word."""
        if isinstance(words, str):
            raise ValueError("words must be a collection of strings, not one string")
        self._root = _Node()
        self._size = 0
        for word in words:
            self.insert(word)

    def __len__(self) -> int:
        """Return how many different words are stored."""
        return self._size

    def _walk(self, text: str) -> Optional[_Node]:
        """Follow text from the root. Return the last node, or None at a dead end."""
        node = self._root
        for character in text:
            child = node.children.get(character)
            if child is None:
                return None
            node = child
        return node

    def insert(self, word: str) -> None:
        """Store word. A word that is already stored changes nothing.

        Raise ValueError for an empty word.
        """
        _check_word(word)
        node = self._root
        for character in word:
            child = node.children.get(character)
            if child is None:
                child = _Node()
                node.children[character] = child
            node = child
        if not node.is_word:
            node.is_word = True
            self._size += 1

    def search(self, word: str) -> bool:
        """Return True if exactly this word is stored. The empty string gives False."""
        _check_text(word, "word")
        node = self._walk(word)
        return node is not None and node.is_word

    def starts_with(self, prefix: str) -> bool:
        """Return True if at least one stored word starts with prefix.

        A word starts with itself. The empty prefix gives True unless the
        dictionary is empty.
        """
        _check_text(prefix, "prefix")
        # remove() deletes unused nodes, so every node below the root leads to a word.
        return self._size > 0 and self._walk(prefix) is not None

    def remove(self, word: str) -> bool:
        """Delete word. Return True if it was stored and False if it was not."""
        _check_text(word, "word")
        path = [self._root]
        for character in word:
            child = path[-1].children.get(character)
            if child is None:
                return False
            path.append(child)
        if not path[-1].is_word:
            return False
        path[-1].is_word = False
        self._size -= 1
        # Climb back up and delete nodes that no longer lead to any word.
        for depth in range(len(word), 0, -1):
            node = path[depth]
            if node.is_word or node.children:
                break
            del path[depth - 1].children[word[depth - 1]]
        return True

    def words_with_prefix(self, prefix: str, limit: Optional[int] = None) -> list[str]:
        """Return the stored words that start with prefix, in Python string order.

        Return only the first limit words when limit is given. Raise ValueError
        when limit is not None and not a whole number of at least 0.
        """
        _check_text(prefix, "prefix")
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ValueError("limit must be None or a whole number of at least 0")
        start = self._walk(prefix)
        found: list[str] = []
        if start is None or limit == 0:
            return found
        path: list[str] = []  # the characters after the prefix
        stack: list[tuple[_Node, int, str]] = [(start, 0, "")]
        while stack:
            node, depth, character = stack.pop()
            if depth:
                del path[depth - 1:]
                path.append(character)
            if node.is_word:
                found.append(prefix + "".join(path))
                if len(found) == limit:
                    break
            # The largest character goes in first, so the smallest comes out first.
            for next_character in sorted(node.children, reverse=True):
                stack.append((node.children[next_character], depth + 1, next_character))
        return found

    def matches(self, pattern: str) -> bool:
        """Return True if a stored word fits the whole pattern.

        ANY_CHARACTER in the pattern stands for exactly one character of any
        kind. Every other character stands for itself.
        """
        _check_text(pattern, "pattern")
        stack = [(self._root, 0)]
        while stack:
            node, index = stack.pop()
            if index == len(pattern):
                if node.is_word:
                    return True
                continue
            if pattern[index] == ANY_CHARACTER:
                stack.extend((child, index + 1) for child in node.children.values())
            else:
                child = node.children.get(pattern[index])
                if child is not None:
                    stack.append((child, index + 1))
        return False

    def longest_word_starting(self, text: str) -> Optional[str]:
        """Return the longest stored word that text starts with, or None if there is none."""
        _check_text(text, "text")
        node = self._root
        best = 0
        for length, character in enumerate(text, start=1):
            child = node.children.get(character)
            if child is None:
                break
            node = child
            if node.is_word:
                best = length
        return text[:best] if best else None


class _CountNode:
    """A trie node that counts the stored copies that end at it and that pass through it."""

    __slots__ = ("children", "ending", "passing")

    def __init__(self) -> None:
        self.children: dict[str, _CountNode] = {}
        self.ending = 0
        self.passing = 0


class CountedWords:
    """A collection of words that keeps repeated copies and answers how-many questions.

    Case matters, and a word may hold any characters. Every method raises
    ValueError when it receives something that is not a string.
    """

    def __init__(self) -> None:
        """Start with no words."""
        self._root = _CountNode()

    def _walk(self, text: str) -> Optional[_CountNode]:
        node = self._root
        for character in text:
            child = node.children.get(character)
            if child is None:
                return None
            node = child
        return node

    def insert(self, word: str) -> None:
        """Store one more copy of word. Raise ValueError for an empty word."""
        _check_word(word)
        node = self._root
        node.passing += 1
        for character in word:
            node = node.children.setdefault(character, _CountNode())
            node.passing += 1
        node.ending += 1

    def count_word(self, word: str) -> int:
        """Return how many copies of exactly this word are stored."""
        _check_text(word, "word")
        node = self._walk(word)
        return node.ending if node else 0

    def count_prefix(self, prefix: str) -> int:
        """Return how many stored copies start with prefix. The empty prefix counts them all."""
        _check_text(prefix, "prefix")
        node = self._walk(prefix)
        return node.passing if node else 0

    def erase(self, word: str) -> bool:
        """Delete one copy of word. Return True if there was one and False if not."""
        # Check first, so that a failed call changes no counter.
        if self.count_word(word) == 0:
            return False
        node = self._root
        node.passing -= 1
        for character in word:
            child = node.children[character]
            child.passing -= 1
            if child.passing == 0:
                del node.children[character]  # no stored copy uses this branch now
                return True
            node = child
        node.ending -= 1
        return True
