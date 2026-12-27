"""Phone keypad: letter combinations, known-word matching, typeahead and a thread-safe directory."""
from __future__ import annotations

import itertools
import json
import threading
from collections import defaultdict
from collections.abc import Iterable, Mapping

KEYPAD: dict[int, str] = {
    2: "abc", 3: "def", 4: "ghi", 5: "jkl", 6: "mno", 7: "pqrs", 8: "tuv", 9: "wxyz",
}

_DIGITS = frozenset("0123456789")


def _validate_keypad(keypad: Mapping[int, str]) -> dict[str, str]:
    """Validate a keypad and return a map from each digit character to its letters."""
    letters_of: dict[str, str] = {}
    seen: set[str] = set()
    for key, letters in keypad.items():
        if isinstance(key, bool) or not isinstance(key, int) or not 0 <= key <= 9:
            raise ValueError(f"invalid keypad key: {key!r}")
        if not isinstance(letters, str):
            raise ValueError(f"letters for key {key} must be a string")
        for letter in letters:
            if letter in seen:
                raise ValueError(f"letter {letter!r} appears more than once on the keypad")
            seen.add(letter)
        letters_of[str(key)] = letters
    return letters_of


def _invert_keypad(keypad: Mapping[int, str]) -> dict[str, str]:
    """Return a map from each letter to the digit character that types it."""
    return {
        letter: digit
        for digit, letters in _validate_keypad(keypad).items()
        for letter in letters
    }


def _validate_number(digits: str) -> str:
    """Return the number unchanged if it is a string of ASCII digits."""
    if not isinstance(digits, str) or not _DIGITS.issuperset(digits):
        raise ValueError(f"expected a string of digits 0 to 9, got {type(digits).__name__}")
    return digits


def _validate_word(word: str) -> str:
    """Return the word unchanged if it is a non-empty string."""
    if not isinstance(word, str) or not word:
        raise ValueError(f"known words must be non-empty strings, got {word!r}")
    return word


def _unique_words(words: Iterable[str]) -> list[str]:
    """Validate the words and return them without duplicates, in first-seen order."""
    if isinstance(words, str):
        raise ValueError("known words must be a collection of strings, not a single string")
    for word in words:
        _validate_word(word)
    return list(dict.fromkeys(words))


def _signature(word: str, digit_of: Mapping[str, str]) -> str | None:
    """Return the digits that type the word, or None if a character is not on the keypad."""
    try:
        return "".join([digit_of[letter] for letter in word])
    except KeyError:
        return None


def letter_combinations(digits: str, keypad: Mapping[int, str] = KEYPAD) -> list[str]:
    """Return every letter string the digits can spell, with the last letter changing fastest."""
    letters_of = _validate_keypad(keypad)
    groups = []
    for digit in _validate_number(digits):
        letters = letters_of.get(digit)
        if not letters:
            raise ValueError(f"digit {digit} has no letters on this keypad")
        groups.append(letters)
    if not groups:
        return []
    return ["".join(combination) for combination in itertools.product(*groups)]


def words_for_number(phone_number: str, known_words: Iterable[str],
                     keypad: Mapping[int, str] = KEYPAD) -> list[str]:
    """Return the distinct known words that spell the whole number, in first-seen order."""
    digit_of = _invert_keypad(keypad)
    length = len(_validate_number(phone_number))
    if isinstance(known_words, str):
        raise ValueError("known words must be a collection of strings, not a single string")
    matches: dict[str, None] = {}
    for word in known_words:
        _validate_word(word)
        if len(word) == length and _signature(word, digit_of) == phone_number:
            matches[word] = None
    return list(matches)


def answer_request(request: str) -> str:
    """Answer a JSON request with phoneNumber and knownWords, as a JSON array of matches."""
    try:
        payload = json.loads(request)
    except RecursionError as exc:
        raise ValueError("request is nested too deeply") from exc
    if not isinstance(payload, dict):
        raise ValueError("request must be a JSON object")
    if "phoneNumber" not in payload or "knownWords" not in payload:
        raise ValueError("request must contain phoneNumber and knownWords")
    if not isinstance(payload["knownWords"], list):
        raise ValueError("knownWords must be a JSON array")
    return json.dumps(words_for_number(payload["phoneNumber"], payload["knownWords"]))


class KeypadDirectory:
    """Index of known words by digit signature, for many lookups over a fixed word list."""

    def __init__(self, known_words: Iterable[str], keypad: Mapping[int, str] = KEYPAD) -> None:
        digit_of = _invert_keypad(keypad)
        index: defaultdict[str, list[str]] = defaultdict(list)
        for word in _unique_words(known_words):
            signature = _signature(word, digit_of)
            if signature is not None:
                index[signature].append(word)
        self._index: dict[str, list[str]] = dict(index)

    def lookup(self, phone_number: str) -> list[str]:
        """Return the distinct known words that spell the whole number, in first-seen order."""
        return self._index.get(_validate_number(phone_number), [])


class _TrieNode:
    """A trie node keyed by digit, holding every word that passes through it."""

    __slots__ = ("children", "words")

    def __init__(self) -> None:
        self.children: dict[str, _TrieNode] = {}
        self.words: list[str] = []


class TypeaheadDirectory:
    """Digit trie that suggests known words from the first digits typed."""

    def __init__(self, known_words: Iterable[str], keypad: Mapping[int, str] = KEYPAD) -> None:
        digit_of = _invert_keypad(keypad)
        self._root = _TrieNode()
        for word in _unique_words(known_words):
            signature = _signature(word, digit_of)
            if signature is None:
                continue
            node = self._root
            node.words.append(word)
            for digit in signature:
                if digit not in node.children:
                    node.children[digit] = _TrieNode()
                node = node.children[digit]
                node.words.append(word)

    def suggest(self, digits: str, limit: int | None = None) -> list[str]:
        """Return up to limit words whose first letters spell the digits, in first-seen order."""
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
                raise ValueError("limit must be None or a non-negative integer")
        node = self._root
        for digit in _validate_number(digits):
            if digit not in node.children:
                return []
            node = node.children[digit]
        return node.words[:limit] if limit else list(node.words)


class SharedKeypadDirectory:
    """Thread-safe directory that publishes an immutable snapshot on every update."""

    def __init__(self, known_words: Iterable[str] = (), keypad: Mapping[int, str] = KEYPAD) -> None:
        self._keypad = dict(keypad)
        self._lock = threading.Lock()
        words = tuple(_unique_words(known_words))
        self._state = (0, words, KeypadDirectory(words, self._keypad))

    @property
    def version(self) -> int:
        """Return the number of successful updates."""
        return self._state[0]

    def lookup(self, phone_number: str) -> list[str]:
        """Return the distinct known words that spell the whole number, in first-seen order."""
        return self._state[2].lookup(phone_number)

    def lookup_many(self, phone_numbers: Iterable[str]) -> tuple[int, list[list[str]]]:
        """Return a version and the matches for every number in that version."""
        version, _, directory = self._state
        return version, [directory.lookup(number) for number in phone_numbers]

    def add_words(self, words: Iterable[str]) -> int:
        """Append new words to the list and return the new version."""
        new_words = _unique_words(words)
        with self._lock:
            merged = dict.fromkeys(itertools.chain(self._state[1], new_words))
            return self._publish(tuple(merged))

    def replace_words(self, words: Iterable[str]) -> int:
        """Replace the whole list and return the new version."""
        new_words = tuple(_unique_words(words))
        with self._lock:
            return self._publish(new_words)

    def _publish(self, words: tuple[str, ...]) -> int:
        """Build and publish the next snapshot. The caller must hold the lock."""
        version = self._state[0] + 1
        self._state = (version, words, KeypadDirectory(words, self._keypad))
        return version
