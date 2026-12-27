"""q015: group words that use the same letters."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Iterable

_ALPHABET_SIZE = 26
_ASCII_DIGITS = "0123456789"


def _checked_list(strings: Iterable[str]) -> list[str]:
    """Copy the input to a list and reject anything that is not a string."""
    # A bare string is iterable, so it would silently split into characters.
    if isinstance(strings, str):
        raise ValueError("expected a collection of strings, not one string")
    items = list(strings)
    for item in items:
        if not isinstance(item, str):
            raise ValueError(f"not a string: {item!r}")
    return items


def _group_by_key(members: list[str], keys: Iterable[Hashable]) -> list[list[str]]:
    """Put members with equal keys together, in order of first appearance."""
    groups: dict[Hashable, list[str]] = {}
    for member, key in zip(members, keys):
        groups.setdefault(key, []).append(member)
    return list(groups.values())  # a dict keeps insertion order


def _letter_counts(word: str) -> tuple[int, ...]:
    """Count the letters a to z of one word in one scan."""
    counts = [0] * _ALPHABET_SIZE
    for char in word:
        slot = ord(char) - ord("a")
        # Without this check a negative slot would index from the end.
        if not 0 <= slot < _ALPHABET_SIZE:
            raise ValueError(f"not a lowercase English letter: {char!r}")
        counts[slot] += 1
    return tuple(counts)  # a dict key must be hashable, and a list is not


def _multiset_key(parts: Iterable[str]) -> frozenset[tuple[str, int]]:
    """Return the set of (part, count) pairs, for characters or whole items."""
    return frozenset(Counter(parts).items())


def group_anagrams(words: Iterable[str]) -> list[list[str]]:
    """Return the groups of words that are anagrams of each other.

    Words hold only the letters a to z and may be empty. Every input word
    appears in the output as often as in the input. Groups are ordered by
    their first member in the input, and words inside a group keep their input
    order. Raise ValueError for a single string, for an item that is not a
    string, or for a word with any other character.
    """
    items = _checked_list(words)
    return _group_by_key(items, map(_letter_counts, items))


def group_anagrams_baseline(strings: Iterable[str]) -> list[list[str]]:
    """Return the groups in the same order, for strings of any characters.

    This is the simplest version that is still practical. Raise ValueError for
    a single string or for an item that is not a string.
    """
    items = _checked_list(strings)
    return _group_by_key(items, ("".join(sorted(text)) for text in items))


def group_anagrams_any_text(strings: Iterable[str]) -> list[list[str]]:
    """Return the groups in the same order, for strings of any characters.

    Characters are compared exactly, so case and spaces count. Raise
    ValueError for a single string or for an item that is not a string.
    """
    items = _checked_list(strings)
    return _group_by_key(items, map(_multiset_key, items))


def solve_text(text: str) -> str:
    """Return the printed answer for one whole input text.

    The first line of text is n, and the next n lines hold one word each. An
    empty line among them is an empty word. The result has one line per group
    of group_anagrams, with single spaces between the words, and it has no
    final newline. Raise ValueError if text is not a string, if n is not
    written in ASCII digits or is below 1, if the number of words is not n, or
    if a word is invalid.
    """
    if not isinstance(text, str):
        raise ValueError("the input must be a string")
    # split() without an argument would drop the empty words, and
    # splitlines() would also break at characters other than a newline.
    header, *body = text.replace("\r\n", "\n").split("\n")
    # str.isdigit would accept digits of other scripts.
    if not header or any(char not in _ASCII_DIGITS for char in header):
        raise ValueError("the first line must be a whole number")
    n = int(header)
    if n < 1:
        raise ValueError("n must be at least 1")
    if len(body) < n:
        raise ValueError("there are fewer words than the first line states")
    # Blank lines at the end of the file are not extra words.
    if any(body[n:]):
        raise ValueError("there are more words than the first line states")
    return "\n".join(" ".join(group) for group in group_anagrams(body[:n]))


def group_by_contents(records: Iterable[tuple[str, Iterable[str]]]) -> list[list[str]]:
    """Return groups of record names whose records hold the same items.

    Each record is a (name, items) pair. Two records match when every item
    occurs the same number of times in both, in any order. Groups are ordered
    by their first record, and names inside a group keep the record order.
    Raise ValueError if a name is not a string or repeats, or if items is a
    single string or holds something that is not a string.
    """
    names: list[str] = []
    keys: list[Hashable] = []
    seen: set[str] = set()
    for name, items in records:
        if not isinstance(name, str) or name in seen:
            raise ValueError(f"the name is not a string or repeats: {name!r}")
        seen.add(name)
        names.append(name)
        keys.append(_multiset_key(_checked_list(items)))
    return _group_by_key(names, keys)


class LiveAnagramGroups:
    """Anagram groups for strings of any characters that arrive one at a time."""

    def __init__(self) -> None:
        """Start with no strings."""
        self._groups: dict[Hashable, list[str]] = {}

    def add(self, text: str) -> int:
        """Store one string and return the new size of its group.

        Raise ValueError if text is not a string.
        """
        if not isinstance(text, str):
            raise ValueError(f"not a string: {text!r}")
        group = self._groups.setdefault(_multiset_key(text), [])
        group.append(text)
        return len(group)

    def group_of(self, text: str) -> list[str]:
        """Return a new list of the stored anagrams of text, oldest first.

        The list is empty when there are none. A query stores nothing. Raise
        ValueError if text is not a string.
        """
        if not isinstance(text, str):
            raise ValueError(f"not a string: {text!r}")
        return list(self._groups.get(_multiset_key(text), ()))

    def groups(self) -> list[list[str]]:
        """Return new lists with every group, ordered by first stored member."""
        return [list(group) for group in self._groups.values()]
