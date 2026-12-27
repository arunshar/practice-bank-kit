"""s145: translate a sentence one word at a time.

Words are separated by the space character only. Matching is exact and
case-sensitive. A translated word is never translated again.
"""

from __future__ import annotations

import threading
from typing import Iterable

_ASCII_DIGITS = frozenset("0123456789")


def _build_table(mappings: Iterable[tuple[str, str]]) -> dict[str, str]:
    """Validate the pairs and index them by source word. The last pair wins."""
    table: dict[str, str] = {}
    for source, target in mappings:
        for word in (source, target):
            if not word or " " in word:
                raise ValueError(f"invalid mapping word: {word!r}")
        table[source] = target
    return table


def _apply(table: dict[str, str], sentence: str) -> str:
    # split(" ") keeps an empty string for every extra space, and an empty
    # string is never a key, so joining restores the original spacing.
    # Each original word is looked up once, so results are never chained.
    return " ".join([table.get(word, word) for word in sentence.split(" ")])


def translate(mappings: Iterable[tuple[str, str]], sentence: str) -> str:
    """Return the sentence with each mapped word replaced by its target.

    Unmapped words and all spaces are returned unchanged. When a source word
    appears in several pairs, the last pair applies. Raises ValueError for a
    source or target that is empty or contains a space.
    """
    return _apply(_build_table(mappings), sentence)


def translate_input(text: str) -> str:
    """Return the translation for the text form of the problem.

    The text is a count m, then m lines "source target", then one sentence
    line. Raises ValueError when the text does not have that shape.
    """
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    header = lines[0].strip(" ")
    if not header or not set(header) <= _ASCII_DIGITS:
        raise ValueError(f"the first line must be a count, got {lines[0]!r}")
    count = int(header)
    if len(lines) < count + 2:
        raise ValueError("the text ends before the sentence line")
    if any(lines[count + 2 :]):
        raise ValueError("there is text after the sentence line")

    pairs: list[tuple[str, str]] = []
    for line in lines[1 : count + 1]:
        words = [word for word in line.split(" ") if word]
        if len(words) != 2:
            raise ValueError(f"a mapping line needs two words, got {line!r}")
        pairs.append((words[0], words[1]))
    return translate(pairs, lines[count + 1])


class Translator:
    """Translate many sentences with one replaceable set of mappings."""

    def __init__(
        self, mappings: Iterable[tuple[str, str]], version: int = 1
    ) -> None:
        """Hold the given mappings under the given version number."""
        # The version and its table live in one tuple. A reader takes the
        # tuple once, so it can never pair a new number with an old table.
        self._current: tuple[int, dict[str, str]] = (
            version,
            _build_table(mappings),
        )
        self._writer_lock = threading.Lock()

    @property
    def version(self) -> int:
        """The version number of the mappings in use."""
        return self._current[0]

    def translate(self, sentence: str) -> str:
        """Return the translation of one sentence."""
        return _apply(self._current[1], sentence)

    def translate_batch(self, sentences: Iterable[str]) -> tuple[int, list[str]]:
        """Return (version, translations), all made with that one version."""
        version, table = self._current
        return version, [_apply(table, sentence) for sentence in sentences]

    def replace_mappings(
        self, mappings: Iterable[tuple[str, str]], version: int
    ) -> None:
        """Replace all mappings with a new set.

        Raises ValueError, and keeps the old set, when a pair is invalid or
        the version is not larger than the current one.
        """
        table = _build_table(mappings)  # Readers keep using the old table.
        with self._writer_lock:
            if version <= self._current[0]:
                raise ValueError("the version must be larger than the current one")
            self._current = (version, table)
