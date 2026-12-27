"""c027: Product suggestions for each typed prefix."""
from __future__ import annotations

import json
import sys
from bisect import bisect_left, insort
from typing import Iterable, Mapping, Optional, Sequence

DEFAULT_LIMIT = 3


def _check_names(names: Iterable[str]) -> None:
    """Raise ValueError when any product name is empty."""
    if any(not name for name in names):
        raise ValueError("a product name must not be empty")


def _check_word(search_word: str) -> None:
    """Raise ValueError when the search word is empty."""
    if not search_word:
        raise ValueError("search_word must not be empty")


def _check_limit(limit: int) -> None:
    """Raise ValueError when the limit is below 1."""
    if limit < 1:
        raise ValueError("limit must be at least 1")


class _Node:
    """One trie node. It stands for the prefix spelled by the path from the root."""

    __slots__ = ("children", "best")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.best: list[str] = []  # The first `limit` names that passed through.


def _build_trie(ranked: Iterable[str], limit: int, max_depth: Optional[int] = None) -> _Node:
    """Build a trie from names that arrive best first.

    Because better names arrive earlier, the first `limit` names through a node are
    the answer for its prefix. max_depth skips characters that no query can reach.
    """
    root = _Node()
    for name in ranked:
        node = root
        for char in name[:max_depth]:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _Node()
            node = child
            if len(node.best) < limit:
                node.best.append(name)
    return root


def _walk(root: _Node, search_word: str) -> list[list[str]]:
    """Read the stored answer for every prefix of the search word."""
    answer: list[list[str]] = []
    node: Optional[_Node] = root
    for char in search_word:
        if node is not None:
            node = node.children.get(char)
        # A missing child stays None, so all longer prefixes get empty lists too.
        answer.append(list(node.best) if node is not None else [])
    return answer


def suggested_products(
    products: Sequence[str], search_word: str, limit: int = DEFAULT_LIMIT
) -> list[list[str]]:
    """Return one list of names for each non-empty prefix of search_word.

    List i holds the alphabetically first `limit` names that start with the first
    i + 1 characters, in alphabetical order. It is empty when no name matches.
    A repeated name counts once for each time it appears in products.
    Raise ValueError for an empty name, an empty search_word, or a limit below 1.
    """
    _check_names(products)
    _check_word(search_word)
    _check_limit(limit)
    return _walk(_build_trie(sorted(products), limit, len(search_word)), search_word)


def solve(text: str) -> str:
    """Read n, then n names, then the search word, and return the printed answer.

    The answer is one JSON-style line that holds a list of names for each prefix.
    Raise ValueError when n is not a positive number written in ASCII digits, or when
    the number of fields does not agree with n.
    """
    fields = text.split()
    # str.isdigit accepts other scripts, so compare with the ten ASCII digits.
    if not fields or not set(fields[0]) <= set("0123456789"):
        raise ValueError("the first field must be the number of products")
    count = int(fields[0])
    if count < 1:
        raise ValueError("there must be at least one product")
    if len(fields) != count + 2:
        raise ValueError("expected n product names and then one search word")
    return json.dumps(suggested_products(fields[1:-1], fields[-1]), ensure_ascii=False)


class SuggestionIndex:
    """Answer many search words over one fixed product list.

    Raise ValueError for an empty product name or a limit below 1.
    """

    def __init__(self, products: Sequence[str], limit: int = DEFAULT_LIMIT) -> None:
        _check_names(products)
        _check_limit(limit)
        self._root = _build_trie(sorted(products), limit)

    def suggest(self, search_word: str) -> list[list[str]]:
        """Return the same answer as suggested_products for this search word.

        Raise ValueError when search_word is empty.
        """
        _check_word(search_word)
        return _walk(self._root, search_word)


def _shared_length(first: str, second: str) -> int:
    """Return how many leading characters the two strings share."""
    shared = 0
    for a, b in zip(first, second):
        if a != b:
            break
        shared += 1
    return shared


def suggested_products_low_memory(
    products: Sequence[str], search_word: str, limit: int = DEFAULT_LIMIT
) -> list[list[str]]:
    """Return the same answer as suggested_products, with little extra memory.

    The extra memory must grow only with len(products) + len(search_word) * limit.
    Raise ValueError for an empty name, an empty search_word, or a limit below 1.
    """
    _check_names(products)
    _check_word(search_word)
    _check_limit(limit)

    # A name that shares d characters with the word matches prefixes 1..d exactly.
    names_by_shared: dict[int, list[str]] = {}
    for name in products:
        shared = _shared_length(name, search_word)
        if shared:
            names_by_shared.setdefault(shared, []).append(name)

    # Go from the full word to its first character. Names only join, never leave.
    answer: list[list[str]] = [[] for _ in search_word]
    best: list[str] = []
    for length in range(len(search_word), 0, -1):
        for name in names_by_shared.get(length, ()):
            insort(best, name)
            if len(best) > limit:
                best.pop()  # Drop the alphabetically last name.
        answer[length - 1] = list(best)
    return answer


def suggested_by_popularity(
    scores: Mapping[str, int], search_word: str, limit: int = DEFAULT_LIMIT
) -> list[list[str]]:
    """Return one list of names for each non-empty prefix of search_word.

    scores maps each product name to its score. List i holds up to `limit` names that
    start with the first i + 1 characters. A higher score comes first, and names with
    equal scores are in alphabetical order.
    Raise ValueError for an empty name, an empty search_word, or a limit below 1.
    """
    _check_names(scores)
    _check_word(search_word)
    _check_limit(limit)
    ranked = sorted(scores, key=lambda name: (-scores[name], name))
    return _walk(_build_trie(ranked, limit, len(search_word)), search_word)


class LiveCatalog:
    """Answer search words over a product list that changes.

    Raise ValueError for an empty product name or a limit below 1.
    """

    def __init__(self, products: Iterable[str] = (), limit: int = DEFAULT_LIMIT) -> None:
        self._names = sorted(products)
        _check_names(self._names)
        _check_limit(limit)
        self._limit = limit

    def add(self, name: str) -> None:
        """Add one copy of the name. Raise ValueError when the name is empty."""
        _check_names([name])
        insort(self._names, name)

    def remove(self, name: str) -> None:
        """Remove one copy of the name. Raise KeyError when no copy is present."""
        index = bisect_left(self._names, name)
        if index == len(self._names) or self._names[index] != name:
            raise KeyError(name)
        del self._names[index]

    def suggest(self, search_word: str) -> list[list[str]]:
        """Return the same answer as suggested_products over the current names.

        Raise ValueError when search_word is empty.
        """
        _check_word(search_word)
        answer: list[list[str]] = []
        start = 0
        for length in range(1, len(search_word) + 1):
            prefix = search_word[:length]
            # Names with this prefix sit side by side, from the first name >= prefix.
            # A longer prefix is a larger string, so the start never moves left.
            start = bisect_left(self._names, prefix, start)
            matches: list[str] = []
            for name in self._names[start:start + self._limit]:
                if not name.startswith(prefix):
                    break
                matches.append(name)
            if not matches:
                # No longer prefix can match either.
                answer.extend([] for _ in range(length, len(search_word) + 1))
                break
            answer.append(matches)
        return answer


if __name__ == "__main__":
    print(solve(sys.stdin.read()))
