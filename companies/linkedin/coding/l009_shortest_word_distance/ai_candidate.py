"""l009: Shortest word distance with repeated queries.

An index from each word to its sorted positions answers repeated queries, and
a single scan answers one-off queries on a stream.
"""

from __future__ import annotations

from bisect import bisect_left
from typing import Dict, Iterable, Iterator, List, Optional, Tuple


def _validated(words: Iterable[str]) -> Iterator[str]:
    """Yield the words one by one, raising ValueError for invalid input."""
    if isinstance(words, (str, bytes)):
        raise ValueError("words must be a collection of words, not a single string")
    count = 0
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        count += 1
        yield word
    if count == 0:
        raise ValueError("words must not be empty")


class _PositionIndex:
    """Maps each word to the increasing list of positions where it occurs."""

    def __init__(self, words: Iterable[str]) -> None:
        self._positions: Dict[str, List[int]] = {}
        for index, word in enumerate(_validated(words)):
            self._positions.setdefault(word, []).append(index)

    def pair(self, word1: str, word2: str) -> Tuple[List[int], List[int]]:
        """Return the position lists of two different words that are present."""
        if word1 == word2:
            raise ValueError("the two words must be different")
        for word in (word1, word2):
            if word not in self._positions:
                raise ValueError(f"{word!r} is not in the list")
        return self._positions[word1], self._positions[word2]


def _gap_by_merging(a: List[int], b: List[int]) -> int:
    """Smallest gap between two sorted lists in O(len(a) + len(b))."""
    i = j = 0
    best = abs(a[0] - b[0])
    while i < len(a) and j < len(b):
        best = min(best, abs(a[i] - b[j]))
        if a[i] < b[j]:
            i += 1
        else:
            j += 1
    return best


def _gap_by_searching(rare: List[int], common: List[int]) -> int:
    """Smallest gap between two sorted lists in O(len(rare) * log len(common))."""
    best = abs(rare[0] - common[0])
    for position in rare:
        split = bisect_left(common, position)
        # Only the neighbors on either side of the split can be closest.
        for neighbor in (split - 1, split):
            if 0 < neighbor < len(common):
                best = min(best, abs(common[neighbor] - position))
    return best


class WordDistance:
    """Answers shortest-distance queries on one fixed list of words."""

    def __init__(self, words: Iterable[str]) -> None:
        self._index = _PositionIndex(words)

    def shortest(self, word1: str, word2: str) -> int:
        """Return the smallest gap between a copy of word1 and a copy of word2.

        Raise ValueError if the words are equal or if one is not in the list.
        """
        a, b = self._index.pair(word1, word2)
        return _gap_by_merging(a, b)


class SkewedWordDistance:
    """WordDistance tuned for uneven word counts and repeated pairs.

    Binary search handles a rare word against a common one, and a cache
    handles pairs that are asked again in either order.
    """

    def __init__(self, words: Iterable[str]) -> None:
        self._index = _PositionIndex(words)
        self._cache: Dict[str, int] = {}

    def shortest(self, word1: str, word2: str) -> int:
        """Return the smallest gap between a copy of word1 and a copy of word2.

        Raise ValueError if the words are equal or if one is not in the list.
        """
        a, b = self._index.pair(word1, word2)
        # The distance is symmetric, so both argument orders share one entry.
        key = "|".join(sorted((word1, word2)))
        if key not in self._cache:
            rare, common = (a, b) if len(a) <= len(b) else (b, a)
            search_cost = len(rare) * len(common).bit_length()
            if search_cost < len(rare) + len(common):
                self._cache[key] = _gap_by_searching(rare, common)
            else:
                self._cache[key] = _gap_by_merging(rare, common)
        return self._cache[key]


def shortest_distance_once(words: Iterable[str], word1: str, word2: str) -> int:
    """Answer a single query in one pass and O(1) extra space.

    words may be any iterable, including one that can be read only once.
    Raise ValueError if the input is invalid or if a word is missing.
    """
    return shortest_distance_allow_same(words, word1, word2)


def shortest_distance_allow_same(words: Iterable[str], word1: str, word2: str) -> int:
    """Answer a single query in which the two words may be equal.

    Equal words need two copies at different positions. Raise ValueError if the
    input is invalid or if no valid pair of positions exists.
    """
    same = word1 == word2
    last_index: Optional[int] = None
    last_word: Optional[str] = None
    best: Optional[int] = None
    for index, word in enumerate(_validated(words)):
        if word != word1 and word != word2:
            continue
        if last_index is not None and (same or word != last_word):
            gap = index - last_index
            best = gap if best is None else min(best, gap)
        last_index, last_word = index, word
    if best is None:
        raise ValueError("the list does not hold the copies that the query needs")
    return best
