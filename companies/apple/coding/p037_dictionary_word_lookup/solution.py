"""p037: store words, look up words and prefixes, and find words in a letter grid."""

from __future__ import annotations

from collections import Counter
from typing import Iterable, Iterator, Optional, Sequence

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


def _follow(root: _Node, text: str) -> Optional[_Node]:
    """Follow text from root. Return the last node, or None at a dead end."""
    node = root
    for character in text:
        child = node.children.get(character)
        if child is None:
            return None
        node = child
    return node


class PrefixTree:
    """A set of words with the interface that the source gives.

    Every method raises ValueError when it receives something that is not a string.
    """

    def __init__(self) -> None:
        """Start with no words."""
        self._root = _Node()

    def insert(self, word: str) -> None:
        """Store word. A second insert of the same word changes nothing.

        Raise ValueError for an empty word.
        """
        _check_word(word)
        node = self._root
        for character in word:
            if character not in node.children:
                node.children[character] = _Node()
            node = node.children[character]
        node.is_word = True

    def search(self, word: str) -> bool:
        """Return True if exactly this word was inserted. The empty string gives False."""
        _check_text(word, "word")
        node = _follow(self._root, word)
        return node is not None and node.is_word

    # The name comes from the source, so it does not follow Python style.
    def startsWith(self, prefix: str) -> bool:
        """Return True if at least one inserted word begins with prefix.

        A word begins with itself. The empty prefix gives True unless no word
        was inserted.
        """
        _check_text(prefix, "prefix")
        node = _follow(self._root, prefix)
        # Only the root can be a dead end, and only before the first insert.
        return node is not None and (node.is_word or bool(node.children))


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
            self.add(word)

    def __len__(self) -> int:
        """Return how many different words are stored."""
        return self._size

    def add(self, word: str) -> bool:
        """Store word. Return True if it is new and False if it was already stored.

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
        if node.is_word:
            return False
        node.is_word = True
        self._size += 1
        return True

    def contains(self, word: str) -> bool:
        """Return True if exactly this word is stored. The empty string gives False."""
        _check_text(word, "word")
        node = _follow(self._root, word)
        return node is not None and node.is_word

    def has_prefix(self, prefix: str) -> bool:
        """Return True if at least one stored word starts with prefix.

        A word starts with itself. The empty prefix gives True unless the
        dictionary is empty.
        """
        _check_text(prefix, "prefix")
        # remove() deletes unused nodes, so every node below the root leads to a word.
        return self._size > 0 and _follow(self._root, prefix) is not None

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
        start = _follow(self._root, prefix)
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


def _check_grid(grid: Sequence[Sequence[str]]) -> tuple[int, int]:
    """Check the shape and the cells, then return (rows, columns)."""
    if isinstance(grid, str):
        raise ValueError("grid must be a sequence of rows, not one string")
    rows = len(grid)
    columns = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != columns:
            raise ValueError("every row must have the same length")
        for cell in row:
            if not isinstance(cell, str) or len(cell) != 1:
                raise ValueError("every cell must hold exactly one character")
    return rows, columns


def find_words_in_grid(
    grid: Sequence[Sequence[str]], words: Iterable[str], diagonal: bool = False
) -> list[str]:
    """Return the words that can be traced through neighboring cells of the grid.

    A path moves up, down, left or right, and it uses each cell at most once.
    Diagonal moves are allowed too when diagonal is True. Each word appears once
    in the result, in the order of its first appearance in words. The inputs do
    not change. Raise ValueError for rows of different lengths, for a cell that
    is not one character, for an empty word, and for words given as one string.
    """
    rows, columns = _check_grid(grid)
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    ordered = list(words)
    for word in ordered:
        _check_word(word)
    ordered = list(dict.fromkeys(ordered))

    # A word that needs more copies of a letter than the grid holds cannot fit.
    available = Counter(cell for row in grid for cell in row)
    # Subtracting two counters would read every letter of the grid for each word.
    remaining = WordDictionary(
        word
        for word in ordered
        if all(count <= available[letter] for letter, count in Counter(word).items())
    )
    root = remaining._root

    steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diagonal:
        steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]

    def neighbors(row: int, column: int) -> Iterator[tuple[int, int]]:
        for row_step, column_step in steps:
            r, c = row + row_step, column + column_step
            # The lower bound matters: index -1 would read the last row or column.
            if 0 <= r < rows and 0 <= c < columns:
                yield r, c

    found: set[str] = set()
    used = [[False] * columns for _ in range(rows)]
    path: list[str] = []
    # Each entry is (row, column, node, iterator over the neighbors still to try).
    stack: list[tuple[int, int, _Node, Iterator[tuple[int, int]]]] = []

    def enter(row: int, column: int, node: _Node) -> None:
        used[row][column] = True
        path.append(grid[row][column])
        if node.is_word:
            found.add("".join(path))
            node.is_word = False  # report it once, and let the node be pruned
        stack.append((row, column, node, neighbors(row, column)))

    for start_row in range(rows):
        for start_column in range(columns):
            first = root.children.get(grid[start_row][start_column])
            if first is None:
                continue
            enter(start_row, start_column, first)
            while stack:
                row, column, node, options = stack[-1]
                for r, c in options:
                    if used[r][c]:
                        continue
                    child = node.children.get(grid[r][c])
                    if child is not None:
                        enter(r, c, child)
                        break
                else:
                    # Every neighbor was tried, so step back and free the cell.
                    stack.pop()
                    path.pop()
                    used[row][column] = False
                    if not node.children and not node.is_word:
                        parent = stack[-1][2] if stack else root
                        del parent.children[grid[row][column]]
            if not root.children:  # every word that could fit was found
                return [w for w in ordered if w in found]
    return [w for w in ordered if w in found]


def word_in_grid(grid: Sequence[Sequence[str]], word: str, diagonal: bool = False) -> bool:
    """Return True if this one word can be traced, by the rules of find_words_in_grid."""
    return bool(find_words_in_grid(grid, [word], diagonal))
