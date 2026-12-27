"""Reference solution for m076: top N frequent words in a file."""

from __future__ import annotations

import heapq
import re
import tempfile
import zlib
from collections import Counter
from collections.abc import Collection, Iterable, Iterator
from contextlib import contextmanager
from itertools import chain
from pathlib import Path
from typing import TextIO

WordCount = tuple[str, int]

# [^\W_] is one letter or digit. An apostrophe joins only between two of them.
_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)*")
# A character that can never be part of a word, so it is a safe place to cut.
_SEPARATOR = re.compile(r"[^\w']|_")
_READ_SIZE = 1 << 16


def top_words_in_file(path: str | Path, n: int) -> list[WordCount]:
    """Return the n most frequent words of a UTF-8 file as (word, count).

    The largest count comes first, and equal counts go in alphabetical order.
    Raise ValueError when n is not an int of zero or more.
    """
    _check_int("n", n, 0)
    return _select(_count_file(path).items(), n)


def top_words_except(
    path: str | Path, n: int, ignored: Collection[str]
) -> list[WordCount]:
    """Return the n most frequent words of a file that are not in ignored.

    Case does not matter in ignored. Raise ValueError when n is invalid, when
    ignored is a bare string, or when an entry is not exactly one word.
    """
    _check_int("n", n, 0)
    if isinstance(ignored, (str, bytes)):
        raise ValueError("ignored must be a collection of words")
    banned = set()
    for entry in ignored:
        if not isinstance(entry, str) or not _WORD.fullmatch(entry):
            raise ValueError(f"not a single word: {entry!r}")
        banned.add(entry.lower())
    counts = _count_file(path)
    # Remove the words before the selection, or they would use up places.
    return _select(
        ((word, count) for word, count in counts.items() if word not in banned), n
    )


def top_words_in_chunks(chunks: Iterable[str], n: int) -> list[WordCount]:
    """Return the n most frequent words of the text that the chunks form.

    A word may continue from one chunk into the next. Raise ValueError when n
    is invalid or when a chunk is not a string.
    """
    _check_int("n", n, 0)
    return _select(Counter(_words_in_chunks(chunks)).items(), n)


def top_words_in_large_file(path: str | Path, n: int, parts: int) -> list[WordCount]:
    """Return the same result as top_words_in_file.

    The different words need not fit in memory together. The function may use
    up to parts temporary files, and it removes them before it returns. Raise
    ValueError when n is invalid or when parts is not an int of at least 1.
    """
    _check_int("n", n, 0)
    _check_int("parts", parts, 1)
    with tempfile.TemporaryDirectory() as folder:
        names = [Path(folder) / f"part{i}" for i in range(parts)]
        with _open_all(names) as files:
            for word in _words_in_chunks(_read_chunks(path)):
                # Every copy of a word goes to the same part.
                files[zlib.crc32(word.encode("utf-8")) % parts].write(word + "\n")
        best: list[WordCount] = []
        for name in names:
            with open(name, encoding="utf-8", newline="\n") as file:
                counts = Counter(line.rstrip("\n") for line in file)
            # The counts are complete, so only the best n words can still matter.
            best = _select(chain(best, counts.items()), n)
        return best


def _select(items: Iterable[WordCount], n: int) -> list[WordCount]:
    """Pick the n best pairs with a heap that never holds more than n of them."""
    return heapq.nsmallest(n, items, key=lambda item: (-item[1], item[0]))


def _count_file(path: str | Path) -> Counter[str]:
    """Count the words line by line, so only one line is in memory at a time."""
    counts: Counter[str] = Counter()
    with open(path, encoding="utf-8") as file:
        for line in file:
            counts.update(word.lower() for word in _WORD.findall(line))
    return counts


def _words_in_chunks(chunks: Iterable[str]) -> Iterator[str]:
    """Yield lowercase words, and hold back the unfinished end of each chunk."""
    held: list[str] = []  # Pieces with no separator in them.
    for chunk in chunks:
        if not isinstance(chunk, str):
            raise ValueError("every chunk must be a string")
        cut = _last_separator(chunk)
        if cut < 0:
            held.append(chunk)
            continue
        held.append(chunk[:cut])
        yield from (word.lower() for word in _WORD.findall("".join(held)))
        held = [chunk[cut + 1 :]]
    yield from (word.lower() for word in _WORD.findall("".join(held)))


def _last_separator(text: str) -> int:
    """Return the index of the last separator in text, or -1."""
    for index in range(len(text) - 1, -1, -1):
        if _SEPARATOR.match(text, index):
            return index
    return -1


def _read_chunks(path: str | Path) -> Iterator[str]:
    with open(path, encoding="utf-8") as file:
        while chunk := file.read(_READ_SIZE):
            yield chunk


@contextmanager
def _open_all(names: list[Path]) -> Iterator[list[TextIO]]:
    """Open every file for writing, and close all of them on any exit."""
    files: list[TextIO] = []
    try:
        for name in names:
            files.append(open(name, "w", encoding="utf-8", newline="\n"))
        yield files
    finally:
        for file in files:
            file.close()


def _check_int(name: str, value: int, smallest: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an int of at least {smallest}")
