"""Group strings that are anagrams of each other.

Every version builds a canonical key for each string and collects equal keys in
a dictionary. Dictionaries preserve insertion order, so groups are returned in
the order of their first member and strings keep their input order.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable

ALPHABET_SIZE = 26

LETTER_PRIMES = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41,
    43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101,
)


def _require_string(value: object) -> None:
    """Raise ValueError unless value is a string."""
    if not isinstance(value, str):
        raise ValueError(f"expected a string, got {value!r}")


def _require_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless value is an int (not a bool) of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an int of at least {minimum}")


def _validate(strings: Iterable[str]) -> list[str]:
    """Return the input as a list after checking every item."""
    if isinstance(strings, str):
        raise ValueError("expected a collection of strings, got a single string")
    items = list(strings)
    for item in items:
        _require_string(item)
    return items


def _group(items: list[str], key: Callable[[str], Hashable]) -> list[list[str]]:
    """Group items by key(item), in order of first appearance."""
    groups: defaultdict[Hashable, list[str]] = defaultdict(list)
    for item in items:
        groups[key(item)].append(item)
    return list(groups.values())


def _signature(text: str) -> frozenset[tuple[str, int]]:
    """Return the (character, count) pairs of text as a hashable key."""
    return frozenset((char, text.count(char)) for char in set(text))


def _letter_counts(word: str) -> tuple[int, ...]:
    """Return the 26 letter counts of a lowercase word."""
    counts = [0] * ALPHABET_SIZE
    for char in word:
        if not "a" <= char <= "z":
            raise ValueError(f"expected only the letters a to z, got {char!r}")
        counts[ord(char) - ord("a")] += 1
    return tuple(counts)


def group_anagrams(strings: Iterable[str]) -> list[list[str]]:
    """Group anagrams for strings of any characters, without sorting.

    Raise ValueError for a single string or for an item that is not a string.
    """
    return _group(_validate(strings), _signature)


def group_anagrams_baseline(strings: Iterable[str]) -> list[list[str]]:
    """Group anagrams by using the sorted characters of each string as its key."""
    return _group(_validate(strings), lambda text: "".join(sorted(text)))


def group_anagrams_lowercase(words: Iterable[str]) -> list[list[str]]:
    """Group anagrams for words over a to z by using 26 counts as the key.

    Raise ValueError if any word holds another character.
    """
    return _group(_validate(words), _letter_counts)


def integer_key(word: str, longest: int) -> int:
    """Pack the 26 letter counts of word into one integer.

    Each letter owns a bit field of equal width, with the letter a in the
    lowest field. Keys are comparable when they use the same longest. Raise
    ValueError for a bad longest, a word that is too long, or a character
    other than a to z.
    """
    _require_int("longest", longest, 0)
    _require_string(word)
    if len(word) > longest:
        raise ValueError(f"the word has more than {longest} letters")
    width = max(1, (longest - 1).bit_length())
    key = 0
    for position, count in enumerate(_letter_counts(word)):
        key += count << (position * width)
    return key


def group_anagrams_integer(words: Iterable[str]) -> list[list[str]]:
    """Group anagrams for words over a to z by using one integer as the key."""
    items = _validate(words)
    longest = max((len(word) for word in items), default=0)
    return _group(items, lambda word: integer_key(word, longest))


def prime_product(word: str, modulus: int) -> int:
    """Return the product of one prime per letter, reduced by modulus.

    The letters a to z stand for the primes 2 to 101. Raise ValueError for a
    modulus below 1 or a character other than a to z.
    """
    _require_int("modulus", modulus, 1)
    _require_string(word)
    product = 1 % modulus
    for prime, count in zip(LETTER_PRIMES, _letter_counts(word)):
        product = product * pow(prime, count, modulus) % modulus
    return product


class LiveAnagramGroups:
    """Anagram groups for strings that arrive one at a time."""

    def __init__(self) -> None:
        """Start with no strings."""
        self._groups: defaultdict[Hashable, list[str]] = defaultdict(list)

    def add(self, text: str) -> int:
        """Store text and return the new size of its group."""
        _require_string(text)
        group = self._groups[_signature(text)]
        group.append(text)
        return len(group)

    def group_of(self, text: str) -> list[str]:
        """Return the stored anagrams of text, oldest first."""
        _require_string(text)
        return list(self._groups[_signature(text)])

    def groups(self) -> list[list[str]]:
        """Return every group, in order of first appearance."""
        return [list(group) for group in self._groups.values()]
