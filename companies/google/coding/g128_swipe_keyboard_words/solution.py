"""g128: list the words that a swipe across a phone keyboard could spell."""

from bisect import bisect_left
from typing import Dict, Iterable, List, Optional


class _Node:
    """One prefix of the stored words."""

    __slots__ = ("children", "rank")

    def __init__(self) -> None:
        self.children: Dict[str, "_Node"] = {}
        # Place of the word in the list. It is set only where a word ends.
        self.rank: Optional[int] = None


class SwipeDictionary:
    """A fixed word list that answers many swipes, also from several threads."""

    def __init__(self, words: Iterable[str]) -> None:
        """Store the distinct words in the order of their first appearance.

        Raise ValueError when words is a single string, or when a word is not a
        nonempty string.
        """
        if isinstance(words, str):
            raise ValueError("words must be a collection of strings")
        # Nothing writes to these two fields after the constructor.
        self._words: List[str] = []
        self._root = _Node()
        for word in words:
            if not isinstance(word, str) or not word:
                raise ValueError("every word must be a nonempty string")
            node = self._root
            for letter in word:
                if letter not in node.children:
                    node.children[letter] = _Node()
                node = node.children[letter]
            if node.rank is None:
                node.rank = len(self._words)
                self._words.append(word)

    def find(self, swipe: str, reuse_doubles: bool = False) -> List[str]:
        """Return the stored words that the swipe can spell, in list order.

        With reuse_doubles, one swiped letter may serve for several equal
        letters that are next to each other in a word.
        """
        places: Dict[str, List[int]] = {}
        for index, letter in enumerate(swipe):
            places.setdefault(letter, []).append(index)

        # After a letter at index i, the next one must be at i + 1 or later.
        # With reuse it may be at i itself. Only an equal letter can be there.
        gap = 0 if reuse_doubles else 1

        # All state of a call is local, so two calls cannot disturb each other.
        ranks: List[int] = []
        stack = [(self._root, 0)]  # (prefix, first index that is still allowed)
        while stack:
            node, start = stack.pop()
            if node.rank is not None:
                ranks.append(node.rank)
            for letter, child in node.children.items():
                indexes = places.get(letter)
                if indexes is None:
                    continue
                k = bisect_left(indexes, start)
                if k < len(indexes):
                    # The earliest match leaves the most letters for the rest.
                    stack.append((child, indexes[k] + gap))
        return [self._words[rank] for rank in sorted(ranks)]


def find_swiped_words(swipe: str, words: Iterable[str]) -> List[str]:
    """Return the listed words that the swipe can spell, each word once.

    The letters of a word must appear in the swipe in the same order. The swipe
    may have other letters before, between and after them. Each letter of the
    word uses its own swiped letter. Raise ValueError for an invalid word list.
    """
    return SwipeDictionary(words).find(swipe)


def find_swiped_words_with_doubles(swipe: str, words: Iterable[str]) -> List[str]:
    """Return the same words as find_swiped_words, plus words with doubled letters.

    Equal letters that are next to each other in a word may share one swiped
    letter. Raise ValueError for an invalid word list.
    """
    return SwipeDictionary(words).find(swipe, reuse_doubles=True)
