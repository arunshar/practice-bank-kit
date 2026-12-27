"""s098: longest word that a word list lets you build one character at a time."""

from collections import defaultdict
from typing import DefaultDict, Iterable, List, Set


def _check_word(word: object) -> None:
    """Raise ValueError unless word is a string."""
    if not isinstance(word, str):
        raise ValueError("every word must be a string")


def _distinct_words(words: Iterable[str]) -> Set[str]:
    """Return the distinct non-empty words after checking the input."""
    if isinstance(words, str):  # a bare string would be read as letters
        raise ValueError("words must be a list of strings, not one string")
    distinct: Set[str] = set()
    for word in words:
        _check_word(word)
        if word:
            distinct.add(word)
    return distinct


def _is_better(candidate: str, best: str) -> bool:
    """Tell whether candidate beats best: longer first, then smaller."""
    if len(candidate) != len(best):
        return len(candidate) > len(best)
    return candidate < best


# ---------------------------------------------------------------- base


def longest_buildable_word(words: Iterable[str]) -> str:
    """Return the longest word whose non-empty prefixes are all in words.

    Equal lengths go to the smallest word in string order.
    Return "" when no word qualifies. words is not changed.
    Raise ValueError when words is one string or holds a non-string.
    """
    by_length: DefaultDict[int, List[str]] = defaultdict(list)
    for word in _distinct_words(words):
        by_length[len(word)].append(word)

    # level holds every buildable word of the current length.
    level: Set[str] = {""}
    length = 0
    while True:
        length += 1
        # .get does not add an empty bucket to the defaultdict.
        candidates = by_length.get(length, [])
        longer = {word for word in candidates if word[:-1] in level}
        if not longer:
            # Nothing longer can be built, because it would need this level.
            return min(level)
        level = longer


# ---------------------------------------------------------------- variant 1


def _is_subsequence(word: str, source: str) -> bool:
    """Tell whether word appears in source in order, with gaps allowed."""
    matched = 0
    for char in source:
        if matched == len(word):
            break
        if char == word[matched]:
            matched += 1
    return matched == len(word)


def longest_word_by_deleting(source: str, words: Iterable[str]) -> str:
    """Return the longest word left after deleting characters from source.

    Deleting zero characters is allowed, and the order never changes.
    Equal lengths go to the smallest word in string order.
    Return "" when no word fits. Raise ValueError on input that is not text.
    """
    if not isinstance(source, str):
        raise ValueError("source must be a string")
    best = ""
    for word in _distinct_words(words):
        # The cheap comparison runs first, so many scans never start.
        if len(word) <= len(source) and _is_better(word, best):
            if _is_subsequence(word, source):
                best = word
    return best


# ---------------------------------------------------------------- variant 2


class BuildableWordTracker:
    """Keep the longest buildable word while words arrive in any order."""

    def __init__(self) -> None:
        self._seen: Set[str] = set()
        self._buildable: Set[str] = {""}
        # Missing prefix -> words that become buildable once it is buildable.
        self._waiting: DefaultDict[str, List[str]] = defaultdict(list)
        self._best = ""

    def add(self, word: str) -> None:
        """Add one word. A repeated or empty word changes nothing.

        Raise ValueError when word is not a string.
        """
        _check_word(word)
        if not word or word in self._seen:
            return
        self._seen.add(word)
        parent = word[:-1]
        if parent not in self._buildable:
            self._waiting[parent].append(word)
            return
        # An explicit stack handles long chains without recursion.
        ready = [word]
        while ready:
            current = ready.pop()
            self._buildable.add(current)
            if _is_better(current, self._best):
                self._best = current
            ready.extend(self._waiting.pop(current, []))

    def best(self) -> str:
        """Return the longest buildable word so far, or "" when none exists.

        Equal lengths go to the smallest word in string order.
        """
        return self._best
