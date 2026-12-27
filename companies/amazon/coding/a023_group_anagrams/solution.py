"""a023: group strings that are anagrams of each other."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Iterable

LETTERS = "abcdefghijklmnopqrstuvwxyz"

# One prime per letter, used only to show why the prime key is a trap.
_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41,
           43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101)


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


def _group_by_key(strings: list[str], keys: Iterable[Hashable]) -> list[list[str]]:
    """Put strings with equal keys together, in order of first appearance."""
    groups: dict[Hashable, list[str]] = {}
    for text, key in zip(strings, keys):
        groups.setdefault(key, []).append(text)
    return list(groups.values())  # a dict keeps insertion order


def _letter_counts(word: str) -> list[int]:
    """Count the letters a to z of one word in one scan."""
    counts = [0] * len(LETTERS)
    for char in word:
        slot = ord(char) - ord("a")
        # Without this check a negative slot would index from the end.
        if not 0 <= slot < len(LETTERS):
            raise ValueError(f"not a lowercase English letter: {char!r}")
        counts[slot] += 1
    return counts


def _character_counts(text: str) -> frozenset[tuple[str, int]]:
    """Return the set of (character, count) pairs, for any characters."""
    return frozenset(Counter(text).items())


def group_anagrams(strings: Iterable[str]) -> list[list[str]]:
    """Return the groups of strings that are anagrams of each other.

    Any characters are allowed. Every input string appears once in the output
    for each time it appears in the input. Groups are ordered by their first
    member in the input, and strings inside a group keep their input order.
    Raise ValueError for a single string or for an item that is not a string.
    """
    items = _checked_list(strings)
    return _group_by_key(items, (_character_counts(text) for text in items))


def group_anagrams_baseline(strings: Iterable[str]) -> list[list[str]]:
    """Return the same result as group_anagrams, by the simplest good method."""
    items = _checked_list(strings)
    return _group_by_key(items, ("".join(sorted(text)) for text in items))


def group_anagrams_lowercase(words: Iterable[str]) -> list[list[str]]:
    """Return the same groups for words made only of the letters a to z.

    Raise ValueError if any word holds another character.
    """
    items = _checked_list(words)
    return _group_by_key(items, (tuple(_letter_counts(word)) for word in items))


def integer_key(word: str, longest: int) -> int:
    """Return a non-negative integer that identifies the anagram group.

    For one value of longest, two words of at most longest letters get equal
    integers exactly when they are anagrams. Raise ValueError if longest is
    not an int of at least 0, if the word is longer than longest, or if the
    word holds a character other than a to z.
    """
    if isinstance(longest, bool) or not isinstance(longest, int) or longest < 0:
        raise ValueError("longest must be an int of at least 0")
    if not isinstance(word, str):
        raise ValueError(f"not a string: {word!r}")
    if len(word) > longest:
        raise ValueError("the word is longer than longest")
    # A count can equal longest, so each field must be able to hold longest.
    width = longest.bit_length()
    key = 0
    for count in reversed(_letter_counts(word)):
        key = (key << width) | count  # the letter a ends in the lowest field
    return key


def group_anagrams_integer(words: Iterable[str]) -> list[list[str]]:
    """Return the same result as group_anagrams_lowercase, with integer keys.

    Raise ValueError if any word holds a character other than a to z.
    """
    items = _checked_list(words)
    # All keys must share one field width, so the longest word sets it.
    longest = max(map(len, items), default=0)
    return _group_by_key(items, (integer_key(word, longest) for word in items))


def prime_product(word: str, modulus: int) -> int:
    """Return the product of one prime per letter, reduced by modulus.

    The letters a to z stand for the first 26 primes, 2 to 101, in order. The
    empty word has product 1 before the reduction. A modulus of 2**64 models
    an unsigned 64-bit integer. Raise ValueError if modulus is not an int of
    at least 1 or if the word holds a character other than a to z.
    """
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 1:
        raise ValueError("modulus must be an int of at least 1")
    if not isinstance(word, str):
        raise ValueError(f"not a string: {word!r}")
    product = 1 % modulus
    for prime, count in zip(_PRIMES, _letter_counts(word)):
        product = product * pow(prime, count, modulus) % modulus
    return product


class LiveAnagramGroups:
    """Anagram groups for strings that arrive one at a time."""

    def __init__(self) -> None:
        """Start with no strings."""
        self._groups: dict[Hashable, list[str]] = {}

    def add(self, text: str) -> int:
        """Store one string and return the new size of its group.

        Raise ValueError if text is not a string.
        """
        if not isinstance(text, str):
            raise ValueError(f"not a string: {text!r}")
        group = self._groups.setdefault(_character_counts(text), [])
        group.append(text)
        return len(group)

    def group_of(self, text: str) -> list[str]:
        """Return a new list of the stored anagrams of text, oldest first.

        The list is empty when there are none. A query stores nothing. Raise
        ValueError if text is not a string.
        """
        if not isinstance(text, str):
            raise ValueError(f"not a string: {text!r}")
        return list(self._groups.get(_character_counts(text), ()))

    def groups(self) -> list[list[str]]:
        """Return new lists with every group, in the order of group_anagrams."""
        return [list(group) for group in self._groups.values()]
