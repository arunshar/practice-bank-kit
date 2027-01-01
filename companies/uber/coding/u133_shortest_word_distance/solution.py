"""u133: the smallest distance between two words in a list."""

from typing import Sequence


def _check_different(word1: str, word2: str) -> None:
    if word1 == word2:
        raise ValueError("the two words must be different")


def shortest_distance(words: Sequence[str], word1: str, word2: str) -> int:
    """Return the smallest index distance between word1 and word2.

    Raise ValueError when the words are equal or when one of them is missing.
    """
    _check_different(word1, word2)
    last1 = last2 = -1  # the latest position of each word, or -1
    best = len(words)  # larger than any real distance
    for i, word in enumerate(words):
        if word == word1:
            last1 = i
        elif word == word2:
            last2 = i
        else:
            continue
        if last1 >= 0 and last2 >= 0:
            best = min(best, abs(last1 - last2))
    if last1 < 0 or last2 < 0:
        raise ValueError("both words must appear in the list")
    return best


class WordDistance:
    """Variant 1: answer many distance queries about one list of words."""

    def __init__(self, words: Sequence[str]) -> None:
        self._size = 0
        self._positions: dict[str, list[int]] = {}
        for word in words:
            self.add(word)

    def add(self, word: str) -> None:
        """Follow-up 1: put one more word at the end of the list."""
        # New positions are the largest so far, so each list stays sorted.
        self._positions.setdefault(word, []).append(self._size)
        self._size += 1

    def shortest(self, word1: str, word2: str) -> int:
        """Return the smallest index distance between word1 and word2.

        Raise ValueError when the words are equal or when one is missing.
        """
        _check_different(word1, word2)
        # Plain lookups, so a query for an unknown word stores nothing.
        if word1 not in self._positions or word2 not in self._positions:
            raise ValueError("both words must appear in the list")
        first, second = self._positions[word1], self._positions[word2]
        best = self._size
        i = j = 0
        while i < len(first) and j < len(second):
            best = min(best, abs(first[i] - second[j]))
            # The smaller position is done. Later positions of the other word
            # are only farther away from it.
            if first[i] < second[j]:
                i += 1
            else:
                j += 1
        return best


def shortest_distance_any(words: Sequence[str], word1: str, word2: str) -> int:
    """Variant 2: Return the smallest gap between two valid positions, or -1.

    The words may be equal, and then the two positions must differ.
    """
    best = -1
    previous = -1  # the latest position that holds either word
    for i, word in enumerate(words):
        if word != word1 and word != word2:
            continue
        if previous >= 0 and (word1 == word2 or words[previous] != word):
            gap = i - previous
            if best < 0 or gap < best:
                best = gap
        previous = i
    return best
