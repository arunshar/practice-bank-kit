"""u034: group strings that are anagrams of each other."""

from __future__ import annotations

import io
import json
import tempfile
import zlib
from collections import Counter
from collections.abc import Hashable, Iterable, Iterator
from pathlib import Path

LETTERS = "abcdefghijklmnopqrstuvwxyz"
_DIGITS = "0123456789"


def _check_text(text: object) -> None:
    """Raise ValueError unless text is a string."""
    if not isinstance(text, str):
        raise ValueError(f"not a string: {text!r}")


def _checked_list(strs: Iterable[str]) -> list[str]:
    """Copy the input to a list and reject anything that is not a string."""
    # A bare string is iterable, so it would silently split into characters.
    if isinstance(strs, str):
        raise ValueError("expected a collection of strings, not one string")
    items = list(strs)
    for item in items:
        _check_text(item)
    return items


def _letter_counts(word: str) -> tuple[int, ...]:
    """Count the letters a to z of one word in one scan."""
    counts = [0] * len(LETTERS)
    for char in word:
        slot = ord(char) - ord("a")
        # Without this check a negative slot would index from the end.
        if not 0 <= slot < len(LETTERS):
            raise ValueError(f"not a lowercase English letter: {char!r}")
        counts[slot] += 1
    return tuple(counts)  # a list cannot be a dict key


def _character_counts(text: str) -> frozenset[tuple[str, int]]:
    """Return the set of (character, count) pairs, for any characters."""
    return frozenset(Counter(text).items())


def _in_judged_order(groups: Iterable[list[str]]) -> list[list[str]]:
    """Return new lists, sorted inside each group and then by first string."""
    # Equal strings share a group, so no two groups have the same first string.
    return sorted((sorted(group) for group in groups), key=lambda group: group[0])


def _group_by_key(strs: Iterable[str], keys: Iterable[Hashable]) -> list[list[str]]:
    """Put strings with equal keys together, in the judged order."""
    groups: dict[Hashable, list[str]] = {}
    for text, key in zip(strs, keys):
        groups.setdefault(key, []).append(text)
    return _in_judged_order(groups.values())


def group_anagrams(strs: Iterable[str]) -> list[list[str]]:
    """Return the groups of strings that are anagrams of each other.

    Every string holds only the letters a to z and may be empty. Each input
    string appears in the output as often as in the input. Strings inside a
    group are sorted, and groups are sorted by their first string. An empty
    collection returns []. Raise ValueError for a single string, for an item
    that is not a string, or for any other character.
    """
    items = _checked_list(strs)
    return _group_by_key(items, map(_letter_counts, items))


def group_anagrams_baseline(strs: Iterable[str]) -> list[list[str]]:
    """Return the groups in the same order, by the simplest good method.

    Any characters are allowed. Raise ValueError for a single string or for an
    item that is not a string.
    """
    items = _checked_list(strs)
    return _group_by_key(items, ("".join(sorted(text)) for text in items))


def group_anagrams_any_text(strs: Iterable[str]) -> list[list[str]]:
    """Return the groups in the same order, for strings of any characters.

    Characters are compared exactly, and strings are sorted by code point.
    Raise ValueError for a single string or for an item that is not a string.
    """
    items = _checked_list(strs)
    return _group_by_key(items, map(_character_counts, items))


def _read_words(lines: Iterable[str]) -> Iterator[str]:
    """Yield the n words that follow a first line holding n.

    Each line keeps its newline character, as a text file yields it.
    """
    source = iter(lines)
    line = next(source, "")
    header = line.rstrip("\n")
    # str.isdigit would accept digits of other scripts.
    if not header or any(char not in _DIGITS for char in header):
        raise ValueError("the first line must be a whole number")
    for _ in range(int(header)):
        previous, line = line, next(source, "")
        # A file that ends right after a newline can still owe one empty word.
        if not line and not previous.endswith("\n"):
            raise ValueError("there are fewer strings than the first line states")
        yield line.rstrip("\n")
    if any(extra.rstrip("\n") for extra in source):
        raise ValueError("there are more strings than the first line states")


def solve_text(text: str) -> str:
    """Return the judged output for one whole input text.

    The first line of text is n, and the next n lines hold one string each.
    The result is the value of group_anagrams as JSON on one line, without a
    final newline. Raise ValueError if text is not a string, if the first line
    is not a whole number in ASCII digits, if the number of strings is wrong,
    or if a string is invalid.
    """
    _check_text(text)
    # newline=None reads Windows line ends as plain newlines.
    return json.dumps(group_anagrams(_read_words(io.StringIO(text, newline=None))))


def group_large_file(input_path: str | Path, output_path: str | Path,
                     work_folder: str | Path, parts: int) -> int:
    """Group the strings of a file that may not fit in memory.

    The input file has the format of solve_text. The output file gets one JSON
    list per line, and each line is one complete group with its strings
    sorted. The lines may come in any order. A larger value of parts may lower
    the memory use. Temporary files go inside work_folder and are removed.
    Return the number of groups. Raise ValueError if parts is not an int of at
    least 1 or if the input is invalid. Invalid input leaves output_path alone.
    """
    if isinstance(parts, bool) or not isinstance(parts, int) or parts < 1:
        raise ValueError("parts must be an int of at least 1")
    total = 0
    with tempfile.TemporaryDirectory(dir=work_folder) as folder:
        paths = [Path(folder) / f"part{index}" for index in range(parts)]
        files = []
        try:
            for path in paths:
                files.append(open(path, "w", encoding="ascii"))
            with open(input_path, encoding="utf-8") as source:
                for word in _read_words(source):
                    # crc32 gives the same value in every process. The built-in
                    # hash of a string does not. Anagrams have equal counts, so
                    # they always reach the same file.
                    key = repr(_letter_counts(word)).encode("ascii")
                    files[zlib.crc32(key) % parts].write(word + "\n")
        finally:
            for file in files:
                file.close()
        with open(output_path, "w", encoding="ascii") as output:
            for path in paths:
                # The groups get no name, so each part is freed before the next.
                with open(path, encoding="ascii") as part:
                    for group in group_anagrams(line.rstrip("\n") for line in part):
                        output.write(json.dumps(group) + "\n")
                        total += 1
    return total


class LiveAnagramGroups:
    """Anagram groups for strings that arrive one at a time."""

    def __init__(self) -> None:
        """Start with no strings."""
        self._groups: dict[Hashable, list[str]] = {}

    def add(self, text: str) -> int:
        """Store one string of any characters and return its group's new size.

        Raise ValueError if text is not a string.
        """
        _check_text(text)
        group = self._groups.setdefault(_character_counts(text), [])
        group.append(text)
        return len(group)

    def group_of(self, text: str) -> list[str]:
        """Return a new list of the stored anagrams of text, oldest first.

        The list is empty when there are none. A query stores nothing. Raise
        ValueError if text is not a string.
        """
        _check_text(text)
        return list(self._groups.get(_character_counts(text), ()))

    def groups(self) -> list[list[str]]:
        """Return new lists with every group, in the order of group_anagrams."""
        return _in_judged_order(self._groups.values())


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))
