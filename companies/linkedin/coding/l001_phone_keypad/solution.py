"""l001: Phone keypad, letter combinations and known-word match."""
from __future__ import annotations

import json
import threading
from collections.abc import Iterable, Mapping

KEYPAD: dict[int, str] = {
    2: "abc", 3: "def", 4: "ghi", 5: "jkl", 6: "mno", 7: "pqrs", 8: "tuv", 9: "wxyz",
}

_ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- validation

def _letters_by_digit(keypad: Mapping[int, str]) -> dict[str, str]:
    """Check a keypad and return it with one-character string keys."""
    result: dict[str, str] = {}
    owner: dict[str, int] = {}
    for key, letters in keypad.items():
        # bool is a subclass of int, so True would pass as the digit 1 without this test.
        if isinstance(key, bool) or not isinstance(key, int) or not 0 <= key <= 9:
            raise ValueError(f"a keypad key must be an integer from 0 to 9, got {key!r}")
        if not isinstance(letters, str):
            raise ValueError(f"the letters of key {key} must be a string")
        for letter in letters:
            if letter in owner:
                raise ValueError(f"the letter {letter!r} is on the keypad twice")
            owner[letter] = key
        result[str(key)] = letters
    return result


def _digit_by_letter(keypad: Mapping[int, str]) -> dict[str, str]:
    """Check a keypad and return the inverse map, from a letter to its digit."""
    return {letter: digit
            for digit, letters in _letters_by_digit(keypad).items()
            for letter in letters}


def _check_digits(digits: str) -> str:
    # str.isdigit also accepts characters such as a superscript two, so compare with a fixed set.
    if not isinstance(digits, str) or any(ch not in _ASCII_DIGITS for ch in digits):
        raise ValueError("a number must be a string of the digits 0 to 9")
    return digits


def _distinct_words(words: Iterable[str]) -> list[str]:
    """Check the words and drop repeats, keeping the first copy of each."""
    if isinstance(words, str):
        raise ValueError("expected a list of words, got one string")
    distinct = dict.fromkeys(_check_word(word) for word in words)
    return list(distinct)


def _check_word(word: str) -> str:
    if not isinstance(word, str) or not word:
        raise ValueError(f"a known word must be a non-empty string, got {word!r}")
    return word


def _encode(word: str, digit_of: Mapping[str, str]) -> str | None:
    """Return the digits that type the word, or None if some character has no key."""
    digits = []
    for letter in word:
        digit = digit_of.get(letter)
        if digit is None:
            return None
        digits.append(digit)
    return "".join(digits)


# ---------------------------------------------------------------- form A

def letter_combinations(digits: str, keypad: Mapping[int, str] = KEYPAD) -> list[str]:
    """Return every letter string that the digits can spell, with the last letter changing fastest."""
    letters_of = _letters_by_digit(keypad)
    groups = []
    for digit in _check_digits(digits):
        if not letters_of.get(digit):
            raise ValueError(f"the digit {digit} has no letters on this keypad")
        groups.append(letters_of[digit])
    if not groups:
        return []

    # This is backtracking with an explicit list of choices, so a long input cannot hit the
    # recursion limit. choice[i] is the index of the letter now used at position i.
    choice = [0] * len(groups)
    path = [group[0] for group in groups]
    result = []
    while True:
        result.append("".join(path))
        # Undo from the right: reset every position that has used its last letter.
        i = len(groups) - 1
        while i >= 0 and choice[i] == len(groups[i]) - 1:
            choice[i] = 0
            path[i] = groups[i][0]
            i -= 1
        if i < 0:
            return result
        # Move the first position that still has a letter left.
        choice[i] += 1
        path[i] = groups[i][choice[i]]


# ---------------------------------------------------------------- form B, one query

def words_for_number(phone_number: str, known_words: Iterable[str],
                     keypad: Mapping[int, str] = KEYPAD) -> list[str]:
    """Return the distinct known words that spell the whole number, first-seen first."""
    digit_of = _digit_by_letter(keypad)
    n = len(_check_digits(phone_number))
    matches: dict[str, None] = {}  # a dict keeps insertion order and drops repeats
    if isinstance(known_words, str):
        raise ValueError("expected a list of words, got one string")
    for word in known_words:
        # The length test is O(1), so a word of the wrong length costs nothing more.
        if len(_check_word(word)) == n and all(
                digit_of.get(letter) == digit for letter, digit in zip(word, phone_number)):
            matches[word] = None
    return list(matches)


def answer_request(request: str) -> str:
    """Return the JSON array of matches for a JSON object that holds phoneNumber and knownWords."""
    try:
        data = json.loads(request)  # json.JSONDecodeError is a ValueError
    except RecursionError as error:  # thousands of nested brackets
        raise ValueError("the request is nested too deeply") from error
    if not isinstance(data, dict) or "phoneNumber" not in data or "knownWords" not in data:
        raise ValueError("the request needs phoneNumber and knownWords")
    if not isinstance(data["knownWords"], list):
        raise ValueError("knownWords must be an array")
    return json.dumps(words_for_number(data["phoneNumber"], data["knownWords"]))


# ---------------------------------------------------------------- form B, many queries

class KeypadDirectory:
    """Answers many whole-number queries over one fixed word list."""

    # Each word is encoded once, and the words are grouped by their digit signature.
    # Nothing changes after __init__, so threads can share one object.

    def __init__(self, known_words: Iterable[str], keypad: Mapping[int, str] = KEYPAD) -> None:
        digit_of = _digit_by_letter(keypad)
        self._by_signature: dict[str, list[str]] = {}
        for word in _distinct_words(known_words):
            signature = _encode(word, digit_of)
            if signature is not None:
                self._by_signature.setdefault(signature, []).append(word)

    def lookup(self, phone_number: str) -> list[str]:
        """Return the distinct known words that spell the whole number, first-seen first."""
        # The copy stops a caller from changing the shared group.
        return list(self._by_signature.get(_check_digits(phone_number), ()))


# ---------------------------------------------------------------- typeahead

class _Node:
    __slots__ = ("children", "words")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.words: list[str] = []  # every word whose digits pass through this node


class TypeaheadDirectory:
    """Suggests words while the user is still typing digits."""

    # This is a trie over digits. Each node keeps its words in first-seen order, which costs
    # one reference per letter and lets a query stop after `limit` words.

    def __init__(self, known_words: Iterable[str], keypad: Mapping[int, str] = KEYPAD) -> None:
        digit_of = _digit_by_letter(keypad)
        self._root = _Node()
        for word in _distinct_words(known_words):
            signature = _encode(word, digit_of)
            if signature is None:
                continue
            node = self._root
            node.words.append(word)
            for digit in signature:
                node = node.children.setdefault(digit, _Node())
                node.words.append(word)

    def suggest(self, digits: str, limit: int | None = None) -> list[str]:
        """Return up to limit distinct words whose first letters spell the digits, first-seen first."""
        if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit < 0):
            raise ValueError("limit must be None or an integer that is at least 0")
        node = self._root
        for digit in _check_digits(digits):
            child = node.children.get(digit)
            if child is None:
                return []
            node = child
        return node.words[:limit]


# ---------------------------------------------------------------- shared by threads

class SharedKeypadDirectory:
    """A directory that threads can query while other threads change the words."""

    # One attribute refers to an immutable snapshot (version, words, directory). A reader reads
    # that attribute once and then works on its own snapshot. Writers take a lock for the
    # whole read, build and publish sequence, so no update is lost.

    def __init__(self, known_words: Iterable[str] = (), keypad: Mapping[int, str] = KEYPAD) -> None:
        self._keypad = dict(keypad)  # a private copy, so the caller cannot change it later
        self._write_lock = threading.Lock()
        words = tuple(_distinct_words(known_words))
        self._snapshot = (0, words, KeypadDirectory(words, self._keypad))

    @property
    def version(self) -> int:
        """Return the number of updates made so far."""
        return self._snapshot[0]

    def lookup(self, phone_number: str) -> list[str]:
        """Return the distinct known words that spell the whole number, first-seen first."""
        return self._snapshot[2].lookup(phone_number)

    def lookup_many(self, phone_numbers: Iterable[str]) -> tuple[int, list[list[str]]]:
        """Return one version number and the matches of every number in that same version."""
        version, _, directory = self._snapshot  # read once, so all answers agree
        return version, [directory.lookup(number) for number in phone_numbers]

    def add_words(self, words: Iterable[str]) -> int:
        """Return the new version after the words join the end of the list."""
        added = _distinct_words(words)  # check the input before taking the lock
        with self._write_lock:
            return self._publish(self._snapshot[1] + tuple(added))

    def replace_words(self, words: Iterable[str]) -> int:
        """Return the new version after the words replace the whole list."""
        fresh = tuple(_distinct_words(words))
        with self._write_lock:
            return self._publish(fresh)

    def _publish(self, words: tuple[str, ...]) -> int:
        """Build a full snapshot, then swap it in. The caller holds the write lock."""
        words = tuple(dict.fromkeys(words))
        version = self._snapshot[0] + 1
        self._snapshot = (version, words, KeypadDirectory(words, self._keypad))
        return version
