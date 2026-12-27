"""l009: Shortest word distance with repeated queries."""

from __future__ import annotations

from bisect import bisect_left
from typing import Iterable, Iterator, Optional


def _checked(words: Iterable[str]) -> Iterator[str]:
    """Yield each word after checking it, and reject an empty input."""
    if isinstance(words, (str, bytes)):
        raise ValueError("words must be a collection of words, not one string")
    empty = True
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        empty = False
        yield word
    if empty:
        raise ValueError("words must not be empty")


def _index_positions(words: Iterable[str]) -> dict[str, list[int]]:
    """Map each word to its positions. Each list is increasing by construction."""
    positions: dict[str, list[int]] = {}
    for index, word in enumerate(_checked(words)):
        positions.setdefault(word, []).append(index)
    return positions


def _lookup_pair(
    positions: dict[str, list[int]], word1: str, word2: str
) -> tuple[list[int], list[int]]:
    """Return both position lists, or raise ValueError for a bad query."""
    if word1 == word2:
        raise ValueError("the two words must be different")
    for word in (word1, word2):
        if word not in positions:
            raise ValueError(f"{word!r} is not in the list")
    return positions[word1], positions[word2]


def _merge_gap(a: list[int], b: list[int]) -> int:
    """Smallest gap between two sorted lists, in O(len(a) + len(b))."""
    i = j = 0
    best = abs(a[0] - b[0])
    while i < len(a) and j < len(b):
        best = min(best, abs(a[i] - b[j]))
        # The smaller position has already met its closest remaining partner.
        if a[i] < b[j]:
            i += 1
        else:
            j += 1
    return best


def _search_gap(rare: list[int], common: list[int]) -> int:
    """Smallest gap between two sorted lists, in O(len(rare) * log len(common))."""
    best = abs(rare[0] - common[0])
    for position in rare:
        right = bisect_left(common, position)
        if right < len(common):
            best = min(best, common[right] - position)
        if right > 0:  # without this check, common[-1] would be read by mistake
            best = min(best, position - common[right - 1])
    return best


class WordDistance:
    """Answers distance queries on one fixed list of words.

    Raise ValueError if words is empty, is a single string, or holds an entry
    that is not a string.
    """

    def __init__(self, words: Iterable[str]) -> None:
        self._positions = _index_positions(words)

    def shortest(self, word1: str, word2: str) -> int:
        """Return the smallest |i - j| with word1 at position i and word2 at j.

        Raise ValueError if the words are equal or if one is not in the list.
        """
        a, b = _lookup_pair(self._positions, word1, word2)
        return _merge_gap(a, b)


class SkewedWordDistance:
    """Same contract as WordDistance, for uneven word counts and repeated pairs.

    Raise ValueError if words is empty, is a single string, or holds an entry
    that is not a string.
    """

    def __init__(self, words: Iterable[str]) -> None:
        self._positions = _index_positions(words)
        self._answers: dict[tuple[str, str], int] = {}

    def shortest(self, word1: str, word2: str) -> int:
        """Return the smallest |i - j| with word1 at position i and word2 at j.

        Raise ValueError if the words are equal or if one is not in the list.
        """
        # Check the pair first, so a bad query never reaches the comparison below.
        rare, common = _lookup_pair(self._positions, word1, word2)
        # The distance is symmetric, so both argument orders share one key.
        key = (word1, word2) if word1 <= word2 else (word2, word1)
        if key in self._answers:
            return self._answers[key]
        if len(rare) > len(common):
            rare, common = common, rare
        # bit_length approximates the number of steps in one binary search.
        if len(rare) * len(common).bit_length() < len(rare) + len(common):
            answer = _search_gap(rare, common)
        else:
            answer = _merge_gap(rare, common)
        self._answers[key] = answer
        return answer


def shortest_distance_once(words: Iterable[str], word1: str, word2: str) -> int:
    """Return the smallest |i - j| with word1 at position i and word2 at j.

    words may be any iterable, including one that can be read only once.
    Raise ValueError if the words are equal, if one is not in the input, or if
    words is empty, is a single string, or holds an entry that is not a string.
    """
    if word1 == word2:
        raise ValueError("the two words must be different")
    return shortest_distance_allow_same(words, word1, word2)


def shortest_distance_allow_same(words: Iterable[str], word1: str, word2: str) -> int:
    """Return the smallest gap between a copy of word1 and a copy of word2.

    When the words are equal, the two copies must be at different positions.
    Raise ValueError if no such pair of positions exists, or if words is empty,
    is a single string, or holds an entry that is not a string.
    """
    last1: Optional[int] = None  # latest position of word1
    last2: Optional[int] = None  # latest position of word2
    best: Optional[int] = None
    for index, word in enumerate(_checked(words)):
        partner: Optional[int] = None
        # Read the partner before the update, so a copy never pairs with itself.
        if word == word1:
            partner = last2
            last1 = index
        if word == word2:
            if word1 != word2:
                partner = last1
            last2 = index
        if partner is not None and (best is None or index - partner < best):
            best = index - partner
    if best is None:
        raise ValueError("the list does not hold both copies that the query needs")
    return best
