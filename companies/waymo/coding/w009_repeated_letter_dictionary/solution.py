"""w009: find the dictionary words behind a string with repeated letters.

The base rule ignores every repeated neighboring letter of the string. The second
rule lets a word keep its own double letters.
"""
from __future__ import annotations

# In the comments below, a run is a maximal block of equal neighboring characters.

from collections.abc import Iterable, Iterator


def collapse_runs(text: str) -> str:
    """Return text with each block of equal neighboring characters cut to one."""
    _check_string(text, "text")
    kept: list[str] = []
    for char in text:
        if not kept or kept[-1] != char:
            kept.append(char)
    return "".join(kept)


def matching_words(text: str, dictionary: Iterable[str]) -> list[str]:
    """Return the words equal to the shrunken text, in dictionary order.

    Repeated dictionary entries are all returned. Raise ValueError for bad arguments.
    """
    target = collapse_runs(text)
    return [word for word in _checked_words(dictionary) if word == target]


def solve(data: str) -> str:
    """Return the full output for an input of s, then n, then n words, one per line.

    Each match is one line, and every line ends with a newline. The output is one
    empty line when nothing matches. Raise ValueError when the input is malformed.
    """
    _check_string(data, "data")
    lines = [line.strip() for line in data.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if len(lines) < 2:
        raise ValueError("the input needs a string and a count")

    text, count_text, words = lines[0], lines[1], lines[2:]
    if not text:
        raise ValueError("the string is empty")
    # str.isdigit accepts digits outside ASCII, so compare with the ten digits.
    if not count_text or any(char not in "0123456789" for char in count_text):
        raise ValueError("the count is not a whole number")
    count = int(count_text)
    if count < 1:
        raise ValueError("the count must be at least 1")
    if len(words) != count:
        raise ValueError(f"expected {count} words, found {len(words)}")
    if not all(words):
        raise ValueError("a dictionary word is empty")
    return "\n".join(matching_words(text, words)) + "\n"


def is_stretched(text: str, word: str) -> bool:
    """Return True when writing each letter of word one or more times can give text.

    Raise ValueError when an argument is not a string.
    """
    _check_string(text, "text")
    _check_string(word, "word")
    i = j = 0
    while i < len(text) and j < len(word):
        char = text[i]
        if word[j] != char:
            return False
        run_start, word_start = i, j
        while i < len(text) and text[i] == char:
            i += 1
        while j < len(word) and word[j] == char:
            j += 1
        if i - run_start < j - word_start:
            return False  # The text has too few copies of this letter.
    return i == len(text) and j == len(word)


def stretched_words(text: str, dictionary: Iterable[str]) -> list[str]:
    """Return the words for which is_stretched(text, word) holds, in dictionary order.

    Repeated dictionary entries are all returned. Raise ValueError for bad arguments.
    """
    _check_string(text, "text")
    # The runs are computed once, so a long run in text is not scanned per word.
    runs = list(_runs(text))
    return [word for word in _checked_words(dictionary) if _fits(runs, word)]


class StretchLookup:
    """Answers stretched_words for one fixed dictionary and many strings."""

    def __init__(self, dictionary: Iterable[str]) -> None:
        """Prepare the dictionary. Raise ValueError for bad arguments."""
        # collapsed form -> [(word, run lengths)], in dictionary order
        self._groups: dict[str, list[tuple[str, list[int]]]] = {}
        for word in _checked_words(dictionary):
            key, lengths = _signature(word)
            self._groups.setdefault(key, []).append((word, lengths))

    def matches(self, text: str) -> list[str]:
        """Return the same list as stretched_words(text, dictionary)."""
        _check_string(text, "text")
        key, available = _signature(text)
        return [
            word
            for word, needed in self._groups.get(key, [])
            if all(have >= need for have, need in zip(available, needed))
        ]


def _runs(text: str) -> Iterator[tuple[str, int]]:
    """Yield (character, length) for each run, from left to right."""
    start = 0
    for end in range(1, len(text) + 1):
        if end == len(text) or text[end] != text[start]:
            yield text[start], end - start
            start = end


def _fits(runs: list[tuple[str, int]], word: str) -> bool:
    """Compare a word with the runs of the text, and stop at the first conflict."""
    position = 0
    for char, available in runs:
        start = position
        while position < len(word) and word[position] == char:
            position += 1
        if not 1 <= position - start <= available:
            return False
    return position == len(word)


def _signature(text: str) -> tuple[str, list[int]]:
    """Split text into its collapsed form and the list of its run lengths."""
    runs = list(_runs(text))
    return "".join(char for char, _ in runs), [length for _, length in runs]


def _check_string(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")


def _checked_words(dictionary: Iterable[str]) -> list[str]:
    """Copy the dictionary into a list and reject entries that are not strings."""
    if isinstance(dictionary, str):
        raise ValueError("the dictionary must be a collection of words, not one string")
    words = list(dictionary)
    for word in words:
        _check_string(word, "each dictionary entry")
    return words


if __name__ == "__main__":
    import sys

    sys.stdout.write(solve(sys.stdin.read()))
