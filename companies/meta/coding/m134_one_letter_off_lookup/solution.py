"""m134: fuzzy word lookup with exactly one wrong character."""

from __future__ import annotations

from typing import Iterable, Iterator, Sequence


def _check_word(word: object) -> str:
    if not isinstance(word, str) or not word:
        raise ValueError("a dictionary word must be a non-empty string")
    return word


def _check_query(query: object) -> str:
    if not isinstance(query, str):
        raise ValueError("a query must be a string")
    return query


def _check_words(words: Iterable[str]) -> list[str]:
    if isinstance(words, str):
        raise ValueError("pass a list of words, not one string")
    return [_check_word(word) for word in words]


def one_off_simple(words: Sequence[str], query: str) -> bool:
    """Return True if a word of the query's length differs at exactly one position."""
    _check_query(query)
    for word in _check_words(words):
        if len(word) != len(query):
            continue
        wrong = 0
        for a, b in zip(word, query):
            if a != b:
                wrong += 1
                if wrong > 1:
                    break
        if wrong == 1:
            return True
    return False


def _gaps(word: str) -> Iterator[tuple[str, str]]:
    """Yield (text before i, text after i) for every position i of the word."""
    for i in range(len(word)):
        yield word[:i], word[i + 1:]


class FuzzyDictionary:
    """A set of words that answers near-miss questions about a query."""

    def __init__(self, words: Iterable[str] = ()) -> None:
        self._words: set[str] = set()
        # Maps a word with one position cut out to the characters seen there.
        self._gaps: dict[tuple[str, str], set[str]] = {}
        for word in _check_words(words):
            self.add(word)

    def add(self, word: str) -> bool:
        """Add a word. Return True if it was not there before."""
        _check_word(word)
        if word in self._words:
            return False
        self._words.add(word)
        for i, key in enumerate(_gaps(word)):
            self._gaps.setdefault(key, set()).add(word[i])
        return True

    def remove(self, word: str) -> bool:
        """Remove a word. Return True if it was there."""
        _check_word(word)
        if word not in self._words:
            return False
        self._words.remove(word)
        for i, key in enumerate(_gaps(word)):
            chars = self._gaps[key]
            chars.discard(word[i])
            if not chars:
                del self._gaps[key]
        return True

    def has_one_off(self, query: str) -> bool:
        """Return True if a word of the query's length differs at exactly one position."""
        _check_query(query)
        for i, key in enumerate(_gaps(query)):
            chars = self._gaps.get(key)
            # Some stored character at this position must differ from the query's.
            if chars and (len(chars) > 1 or query[i] not in chars):
                return True
        return False

    def matches(self, query: str) -> list[str]:
        """Return, in sorted order, every word that differs at exactly one position."""
        _check_query(query)
        found: list[str] = []
        for i, (head, tail) in enumerate(_gaps(query)):
            for char in self._gaps.get((head, tail), ()):
                if char != query[i]:
                    found.append(head + char + tail)
        return sorted(found)

    def has_one_edit(self, query: str) -> bool:
        """Return True if one change, insertion or deletion turns the query into a word."""
        if self.has_one_off(query):
            return True
        # A shorter word: drop one character of the query.
        if any(head + tail in self._words for head, tail in _gaps(query)):
            return True
        # A longer word: the whole query surrounds one extra character.
        return any((query[:i], query[i:]) in self._gaps
                   for i in range(len(query) + 1))


def answer_queries(words: Sequence[str], queries: Sequence[str]) -> list[bool]:
    """Return one answer per query, in order, for the exactly-one-position rule."""
    dictionary = FuzzyDictionary(words)
    return [dictionary.has_one_off(query) for query in queries]


def _count(line: str) -> int:
    text = line.strip()
    if not text or any(c not in "0123456789" for c in text):
        raise ValueError(f"not a count: {line!r}")
    return int(text)


def run_lookup(text: str) -> str:
    """Read the text input and return one "true" or "false" line per query."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()  # the final newline ends a line and does not add an empty query
    if len(lines) < 3:
        raise ValueError("the input needs at least three lines")
    n = _count(lines[0])
    words = lines[1].split()
    if len(words) != n:
        raise ValueError("the word count does not match line 1")
    q = _count(lines[2])
    queries = [line.strip() for line in lines[3:3 + q]]
    if len(queries) != q or any(line.strip() for line in lines[3 + q:]):
        raise ValueError("the query count does not match line 3")
    return "\n".join("true" if hit else "false"
                     for hit in answer_queries(words, queries))


class CompactFuzzyDictionary:
    """A fixed set of words for the exactly-one-position question on long words."""

    def __init__(self, words: Iterable[str]) -> None:
        # Two prefix trees: one reads words forward and one reads them backward.
        # A node is an integer, the root is 0, and edges map (node, char) to node.
        self._front: dict[tuple[int, str], int] = {}
        self._back: dict[tuple[int, str], int] = {}
        # (node before position i, node after position i) -> characters at i.
        self._gaps: dict[tuple[int, int], set[str]] = {}
        for word in set(_check_words(words)):
            heads = self._grow(self._front, word)
            tails = self._grow(self._back, word[::-1])
            size = len(word)
            for i, char in enumerate(word):
                key = (heads[i], tails[size - 1 - i])
                self._gaps.setdefault(key, set()).add(char)

    @staticmethod
    def _grow(edges: dict[tuple[int, str], int], word: str) -> list[int]:
        nodes = [0]
        for char in word:
            nodes.append(edges.setdefault((nodes[-1], char), len(edges) + 1))
        return nodes

    @staticmethod
    def _walk(edges: dict[tuple[int, str], int], word: str) -> list[int | None]:
        nodes: list[int | None] = [0]
        for char in word:
            last = nodes[-1]
            nodes.append(None if last is None else edges.get((last, char)))
        return nodes

    def has_one_off(self, query: str) -> bool:
        """Return True if a word of the query's length differs at exactly one position."""
        _check_query(query)
        heads = self._walk(self._front, query)
        tails = self._walk(self._back, query[::-1])
        size = len(query)
        for i, char in enumerate(query):
            head, tail = heads[i], tails[size - 1 - i]
            if head is None or tail is None:
                continue
            chars = self._gaps.get((head, tail))
            if chars and (len(chars) > 1 or char not in chars):
                return True
        return False


class ExactDistanceDictionary:
    """A fixed set of words that can be asked about any number of wrong positions."""

    def __init__(self, words: Iterable[str]) -> None:
        # One prefix tree per word length, so a leaf is always a whole word.
        self._roots: dict[int, dict] = {}
        for word in _check_words(words):
            node = self._roots.setdefault(len(word), {})
            for char in word:
                node = node.setdefault(char, {})

    def has_exactly(self, query: str, k: int) -> bool:
        """Return True if a word of the query's length differs at exactly k positions."""
        _check_query(query)
        if type(k) is not int or k < 0:
            raise ValueError("k must be a whole number of at least 0")
        root = self._roots.get(len(query))
        if root is None:
            return False
        stack = [(root, 0, 0)]  # (node, depth, wrong positions so far)
        while stack:
            node, depth, wrong = stack.pop()
            if depth == len(query):
                if wrong == k:
                    return True
                continue
            if k - wrong > len(query) - depth:
                continue  # too few positions remain to reach k
            for char, child in node.items():
                total = wrong + (char != query[depth])
                if total <= k:
                    stack.append((child, depth + 1, total))
        return False
