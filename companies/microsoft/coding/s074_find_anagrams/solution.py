"""s074: find the words of a list that are anagrams of a target."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Iterable

ALPHABET_SIZE = 26

# One prime per letter, used only to show why the prime key is a trap.
_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41,
           43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101)


# --------------------------------------------------------------------------
# Input checks and the shared letter count
# --------------------------------------------------------------------------
def _check_string(value: object) -> None:
    if not isinstance(value, str):
        raise ValueError(f"not a string: {value!r}")


def _checked_list(words: Iterable[str]) -> list[str]:
    """Copy the input to a list and reject anything that is not a string."""
    # A bare string is iterable, so it would silently split into characters.
    if isinstance(words, str):
        raise ValueError("expected a collection of words, not one string")
    items = list(words)
    for item in items:
        _check_string(item)
    return items


def _letter_counts(word: str) -> list[int]:
    """Count the letters a to z of one word in one scan."""
    _check_string(word)
    counts = [0] * ALPHABET_SIZE
    for char in word:
        slot = ord(char) - ord("a")
        # Without this check a negative slot would index from the end.
        if not 0 <= slot < ALPHABET_SIZE:
            raise ValueError(f"not a lowercase English letter: {char!r}")
        counts[slot] += 1
    return counts


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------
def anagram_key(word: str) -> Hashable:
    """Return a hashable value that identifies the anagram group of word.

    Two words get equal values exactly when they are anagrams. Raise
    ValueError if word is not a string or holds a character other than a to z.
    """
    return tuple(_letter_counts(word))  # a list is not hashable, a tuple is


def find_anagrams(words: Iterable[str], target: str) -> list[str]:
    """Return every word that is an anagram of target, in input order.

    Repeated words are all kept, and a word equal to target matches. Raise
    ValueError for a single string in place of words, for an item or target
    that is not a string, or for a character other than a to z.
    """
    items = _checked_list(words)
    target_key = anagram_key(target)
    return [word for word in items if anagram_key(word) == target_key]


def solve_text(data: str) -> str:
    """Return the text to print for the text form of the problem.

    data holds n, then n words on n lines, then the target. The result holds
    one matching word per line with no line feed at the end, so it is the
    empty string when nothing matches. Raise ValueError for malformed input.
    """
    _check_string(data)
    lines = [line.removesuffix("\r") for line in data.split("\n")]
    if data.endswith("\n"):
        lines.pop()  # the piece after the last line feed is not a line
    # str.isdigit accepts digits of other scripts, so compare to ASCII ones.
    if not lines or not lines[0] or any(c not in "0123456789" for c in lines[0]):
        raise ValueError("the first line must be a whole number")
    n = int(lines[0])
    if n < 1:
        raise ValueError("n must be at least 1")
    if len(lines) < n + 2:
        raise ValueError("expected n words and a target after the first line")
    if any(lines[n + 2:]):
        raise ValueError("unexpected text after the target")
    return "\n".join(find_anagrams(lines[1:n + 1], lines[n + 1]))


# --------------------------------------------------------------------------
# Variant 1: matches inside one long text
# --------------------------------------------------------------------------
def find_anagram_starts(text: str, target: str) -> list[int]:
    """Return the start of every contiguous piece of text that is an anagram.

    Indices are zero-based and increasing, and pieces may overlap. Any
    characters are allowed. Raise ValueError if an argument is not a string or
    if target is empty.
    """
    _check_string(text)
    _check_string(target)
    if not target:
        raise ValueError("target must not be empty")
    size = len(target)
    # need[c] = copies of c in the target minus copies of c in the window.
    need = Counter(target)
    unbalanced = len(need)  # target characters whose need is not zero
    starts = []
    for end, char in enumerate(text):
        if char in need:
            need[char] -= 1
            if need[char] == 0:
                unbalanced -= 1
            elif need[char] == -1:  # it was zero before this step
                unbalanced += 1
        if end >= size:
            old = text[end - size]  # this character leaves the window
            if old in need:
                need[old] += 1
                if need[old] == 0:
                    unbalanced -= 1
                elif need[old] == 1:
                    unbalanced += 1
        # Zero needs add up to size characters, so the window is full here.
        if unbalanced == 0:
            starts.append(end - size + 1)
    return starts


# --------------------------------------------------------------------------
# Variant 2: any characters
# --------------------------------------------------------------------------
def find_anagrams_any(words: Iterable[str], target: str) -> list[str]:
    """Return the same result as find_anagrams, for words with any characters.

    Characters are compared as code points. Raise ValueError for a single
    string in place of words or for an item or target that is not a string.
    """
    items = _checked_list(words)
    _check_string(target)
    target_counts = Counter(target)
    return [word for word in items
            if len(word) == len(target) and Counter(word) == target_counts]


# --------------------------------------------------------------------------
# Variant 3: many targets against one list
# --------------------------------------------------------------------------
class AnagramIndex:
    """Answers find_anagrams for one fixed word list and many targets."""

    def __init__(self, words: Iterable[str]) -> None:
        """Store a copy of words. Raise ValueError as find_anagrams does."""
        self._groups: dict[Hashable, list[str]] = {}
        for word in _checked_list(words):
            self._groups.setdefault(anagram_key(word), []).append(word)

    def find(self, target: str) -> list[str]:
        """Return a new list with the same result as find_anagrams.

        Raise ValueError if target is not a string or holds a character other
        than a to z.
        """
        # get() does not create an entry for an unknown target.
        return list(self._groups.get(anagram_key(target), ()))


# --------------------------------------------------------------------------
# Follow-up 2: one integer as the key
# --------------------------------------------------------------------------
def integer_key(word: str, longest: int) -> int:
    """Return a non-negative integer that identifies the anagram group.

    For one value of longest, two words of at most longest letters get equal
    integers exactly when they are anagrams. Raise ValueError if longest is
    not an int of at least 0, if the word is longer than longest, or if the
    word is not a string of the letters a to z.
    """
    if isinstance(longest, bool) or not isinstance(longest, int) or longest < 0:
        raise ValueError("longest must be an int of at least 0")
    counts = _letter_counts(word)
    if len(word) > longest:
        raise ValueError("the word is longer than longest")
    # A count can equal longest, so each field must be able to hold longest.
    width = longest.bit_length()
    key = 0
    for count in reversed(counts):
        key = (key << width) | count  # the letter a ends in the lowest field
    return key


def prime_product(word: str, modulus: int) -> int:
    """Return the product of one prime per letter, reduced by modulus.

    The letters a to z stand for the first 26 primes, 2 to 101, in order. The
    empty word has product 1 before the reduction. A modulus of 2**64 models
    an unsigned 64-bit integer. Raise ValueError if modulus is not an int of
    at least 1 or if the word is not a string of the letters a to z.
    """
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 1:
        raise ValueError("modulus must be an int of at least 1")
    product = 1 % modulus
    for prime, count in zip(_PRIMES, _letter_counts(word)):
        product = product * pow(prime, count, modulus) % modulus
    return product
