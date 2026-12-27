"""g115: Trie prefix search and autocomplete, with its variants."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Sequence
from heapq import nsmallest


def _check_word(word: str) -> None:
    """Raise ValueError when a dictionary word is empty."""
    if not word:
        raise ValueError("a word must not be empty")


def _check_limit(limit: int) -> None:
    """Raise ValueError when a result limit is below 1."""
    if limit < 1:
        raise ValueError("the limit must be at least 1")


class _Node:
    """One trie node. The path from the root spells its prefix."""

    __slots__ = ("children", "word")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        # The full word if one ends here, else None. This is the is_end flag,
        # and it also saves rebuilding the word from the path.
        self.word: str | None = None


class WordTrie:
    """A set of words that answers prefix queries in alphabetical order.

    Invariant: every node except the root has a stored word at or below it.
    """

    def __init__(self, words: Iterable[str] = ()) -> None:
        self._root = _Node()
        for word in words:
            self.insert(word)

    def insert(self, word: str) -> None:
        """Add a word. Adding it again changes nothing."""
        _check_word(word)
        node = self._root
        for char in word:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _Node()
            node = child
        node.word = word

    def _find(self, prefix: str) -> _Node | None:
        """Return the node for prefix, or None when no word starts with it."""
        node = self._root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return None
            node = child
        return node

    def contains(self, word: str) -> bool:
        """Return True when the exact word is stored."""
        node = self._find(word)
        return node is not None and node.word is not None

    @staticmethod
    def _collect(start: _Node, limit: int | None = None) -> list[str]:
        """Return the words at or below start in order, at most limit of them."""
        found: list[str] = []
        stack = [start]
        while stack:
            node = stack.pop()
            if node.word is not None:
                found.append(node.word)
                if len(found) == limit:
                    break
            # The smallest character is pushed last, so it is popped first.
            for char in sorted(node.children, reverse=True):
                stack.append(node.children[char])
        return found

    def search_prefix(self, prefix: str, limit: int | None = None) -> list[str]:
        """Return the words that start with prefix, in alphabetical order.

        With a limit, return only the first `limit` of them.
        """
        if limit is not None:
            _check_limit(limit)
        node = self._find(prefix)
        return [] if node is None else self._collect(node, limit)

    def suggest_each_prefix(self, typed: str, limit: int = 3) -> list[list[str]]:
        """Return the first `limit` words for each non-empty prefix of typed."""
        _check_limit(limit)
        answer: list[list[str]] = []
        node: _Node | None = self._root
        for char in typed:
            if node is not None:
                node = node.children.get(char)
            # After a miss, node stays None for every longer prefix.
            answer.append([] if node is None else self._collect(node, limit))
        return answer

    def delete(self, word: str) -> bool:
        """Remove a word and the nodes only it used. Return False if absent."""
        path = [self._root]
        for char in word:
            child = path[-1].children.get(char)
            if child is None:
                return False
            path.append(child)
        if path[-1].word is None:
            return False
        path[-1].word = None
        # Cut from the bottom, and stop at the first node still in use.
        for depth in range(len(word), 0, -1):
            if path[depth].children or path[depth].word is not None:
                break
            del path[depth - 1].children[word[depth - 1]]
        return True

    def node_count(self) -> int:
        """Return the number of nodes besides the root."""
        total = 0
        stack = [self._root]
        while stack:
            children = stack.pop().children
            total += len(children)
            stack.extend(children.values())
        return total

    def search_fuzzy(self, query: str, prefix: bool = False) -> list[str]:
        """Return the words within one edit of query, in alphabetical order.

        An edit inserts, removes or replaces one character. With prefix=True,
        a word matches when any of its prefixes is within one edit of query.
        """
        found: list[str] = []
        # row[j] is the edit distance from the node's path to query[:j].
        stack = [(self._root, list(range(len(query) + 1)))]
        while stack:
            node, row = stack.pop()
            if prefix and row[-1] <= 1:
                found.extend(self._collect(node))  # The whole subtree matches.
                continue
            if node.word is not None and row[-1] <= 1:
                found.append(node.word)
            for char in sorted(node.children, reverse=True):
                new = [row[0] + 1]
                for j, wanted in enumerate(query, start=1):
                    new.append(
                        min(row[j] + 1, new[j - 1] + 1, row[j - 1] + (char != wanted))
                    )
                # The row minimum never falls on the way down, so 2 is final.
                if min(new) <= 1:
                    stack.append((node.children[char], new))
        return found


class _RankedNode:
    """One node of RankedTrie, with its best words stored in rank order."""

    __slots__ = ("children", "word", "best")

    def __init__(self) -> None:
        self.children: dict[str, _RankedNode] = {}
        self.word: str | None = None
        self.best: list[str] = []


class RankedTrie:
    """Autocomplete that ranks by count, then alphabetically.

    Each node stores the best `limit` words at or below it.
    """

    def __init__(self, limit: int = 3) -> None:
        _check_limit(limit)
        self._limit = limit
        self._counts: dict[str, int] = {}
        self._root = _RankedNode()

    def _rank(self, word: str) -> tuple[int, str]:
        """Return the sort key of a word. A smaller key is a better word."""
        return (-self._counts[word], word)

    def add(self, word: str, count: int = 1) -> None:
        """Raise the count of a word by `count`, which must be at least 1."""
        _check_word(word)
        if count < 1:
            raise ValueError("count must be at least 1")
        self._counts[word] = self._counts.get(word, 0) + count
        node = self._root
        self._offer(node, word)
        for char in word:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _RankedNode()
            node = child
            self._offer(node, word)
        node.word = word

    def _offer(self, node: _RankedNode, word: str) -> None:
        """Update one stored list after the count of word went up."""
        if word not in node.best:
            node.best.append(word)
        node.best.sort(key=self._rank)
        del node.best[self._limit :]

    def remove(self, word: str) -> bool:
        """Remove a word with its whole count. Return False if it is absent."""
        if word not in self._counts:
            return False
        path = [self._root]
        for char in word:
            path.append(path[-1].children[char])
        path[-1].word = None
        del self._counts[word]
        # Children come first, so each list is rebuilt from correct lists.
        for depth in range(len(word), -1, -1):
            node = path[depth]
            if depth and not node.children and node.word is None:
                del path[depth - 1].children[word[depth - 1]]
                continue
            pool = [] if node.word is None else [node.word]
            for child in node.children.values():
                pool.extend(child.best)
            node.best = nsmallest(self._limit, pool, key=self._rank)
        return True

    def complete(self, prefix: str, k: int | None = None) -> list[str]:
        """Return the best k words that start with prefix, best first.

        k defaults to the stored limit and may not be larger than it.
        """
        if k is None:
            k = self._limit
        _check_limit(k)
        if k > self._limit:
            raise ValueError("k is larger than the number of stored words")
        node = self._root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return []
            node = child
        return node.best[:k]


def search_prefix_sorted(sorted_words: Sequence[str], prefix: str) -> list[str]:
    """Answer one prefix query on a sorted list, without a trie."""
    start = end = bisect_left(sorted_words, prefix)
    while end < len(sorted_words) and sorted_words[end].startswith(prefix):
        end += 1
    return list(sorted_words[start:end])


class SubstringIndex:
    """Find the words that contain a query anywhere, using sorted suffixes."""

    def __init__(self, words: Iterable[str]) -> None:
        distinct = set(words)
        for word in distinct:
            _check_word(word)
        self._words = sorted(distinct)
        # A word contains the query when one of its suffixes starts with it.
        self._suffixes = sorted(
            (word[i:], word) for word in distinct for i in range(len(word))
        )

    def search(self, query: str) -> list[str]:
        """Return the words that contain query, in alphabetical order."""
        if not query:
            return list(self._words)
        found: set[str] = set()
        # (query,) sorts before every pair whose suffix starts with query.
        index = bisect_left(self._suffixes, (query,))
        while index < len(self._suffixes):
            suffix, word = self._suffixes[index]
            if not suffix.startswith(query):
                break
            found.add(word)
            index += 1
        return sorted(found)
