"""Match dictionary words against a typed string whose letters may be repeated.

Two rules are supported. The base rule shrinks every run of equal neighboring
letters to one letter and looks for exact matches. The stretch rule lets a word
keep its own double letters, and each run of the typed string must be at least
as long as the matching run of the word.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from itertools import groupby

ASCII_DIGITS = frozenset("0123456789")


def collapse_runs(text: str) -> str:
    """Return text with every run of equal neighboring characters cut to one."""
    _require_string(text, "text")
    return "".join(char for char, _ in groupby(text))


def matching_words(text: str, dictionary: Iterable[str]) -> list[str]:
    """Return the dictionary words equal to the collapsed text, in dictionary order."""
    _require_string(text, "text")
    words = _load_words(dictionary)
    return [word for word in words if word == collapse_runs(text)]


def solve(data: str) -> str:
    """Parse the string, the count and the words, and return the printed output."""
    _require_string(data, "data")
    lines = [line.strip() for line in data.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if len(lines) < 2:
        raise ValueError("expected a string and a word count")

    text, raw_count, *words = lines
    if not text:
        raise ValueError("the typed string must not be empty")
    if not raw_count or not set(raw_count) <= ASCII_DIGITS:
        raise ValueError("the word count must be a whole number")
    count = int(raw_count)
    if count < 1:
        raise ValueError("the word count must be at least 1")
    if len(words) != count:
        raise ValueError(f"expected {count} words but found {len(words)}")
    if "" in words:
        raise ValueError("dictionary words must not be empty")

    return "\n".join(matching_words(text, words)) + "\n"


def is_stretched(text: str, word: str) -> bool:
    """Return True if writing each letter of word one or more times can give text."""
    _require_string(text, "text")
    _require_string(word, "word")
    i = j = 0
    while i < len(text) and j < len(word):
        if text[i] != word[j]:
            return False
        char = text[i]
        text_run = word_run = 0
        while i < len(text) and text[i] == char:
            i += 1
            text_run += 1
        while j < len(word) and word[j] == char:
            j += 1
            word_run += 1
        if text_run < word_run:
            return False
    return i == len(text)


def stretched_words(text: str, dictionary: Iterable[str]) -> list[str]:
    """Return the dictionary words that can be stretched into text, in dictionary order."""
    _require_string(text, "text")
    text_runs = _run_lengths(text)
    return [word for word in _load_words(dictionary) if _word_fits(text_runs, word)]


class StretchLookup:
    """Answer stretched_words queries for one fixed dictionary and many strings."""

    def __init__(self, dictionary: Iterable[str]) -> None:
        """Group the words by collapsed form and store their run lengths."""
        self._groups: dict[str, list[tuple[str, list[int]]]] = defaultdict(list)
        for word in _load_words(dictionary):
            lengths = [length for _, length in _run_lengths(word)]
            self._groups[collapse_runs(word)].append((word, lengths))
        for group in self._groups.values():
            group.sort(key=lambda entry: len(entry[0]))

    def matches(self, text: str) -> list[str]:
        """Return the same list as stretched_words(text, dictionary)."""
        _require_string(text, "text")
        available = [length for _, length in _run_lengths(text)]
        found: list[str] = []
        for word, needed in self._groups.get(collapse_runs(text), ()):
            if len(word) > len(text):
                break
            if all(have >= need for have, need in zip(available, needed)):
                found.append(word)
        return found


def _run_lengths(text: str) -> list[tuple[str, int]]:
    """Return (character, length) for every run of text, from left to right."""
    return [(char, sum(1 for _ in run)) for char, run in groupby(text)]


def _word_fits(text_runs: list[tuple[str, int]], word: str) -> bool:
    """Check a word against the runs of the text, stopping at the first conflict."""
    position = 0
    for char, available in text_runs:
        start = position
        while position < len(word) and word[position] == char:
            position += 1
        if not 1 <= position - start <= available:
            return False
    return position == len(word)


def _require_string(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")


def _load_words(dictionary: Iterable[str]) -> list[str]:
    """Copy the dictionary into a list and validate every entry."""
    if isinstance(dictionary, str):
        raise ValueError("dictionary must be a collection of words, not a single string")
    words = list(dictionary)
    for word in words:
        _require_string(word, "dictionary entry")
    return words


if __name__ == "__main__":
    import sys

    sys.stdout.write(solve(sys.stdin.read()))
