"""a034: Morse code encoder and decoder, with and without gaps."""

from __future__ import annotations

import sys
from itertools import islice
from typing import Iterable, Iterator, Mapping, Optional

MORSE_CODE: dict[str, str] = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
}


# ---------------------------------------------------------------- validation


def _check_table(table: Mapping[str, str]) -> None:
    """Raise ValueError unless the table is usable in both directions."""
    if not table:
        raise ValueError("the code table is empty")
    for char, code in table.items():
        if len(char) != 1 or char.isspace():
            raise ValueError(f"bad character in the code table: {char!r}")
        if not code or set(code) - {".", "-"}:
            raise ValueError(f"bad code for {char!r}: {code!r}")
    if len(set(table.values())) != len(table):
        raise ValueError("two characters share one code")


def _check_collection(words: Iterable[str]) -> None:
    if isinstance(words, str):
        raise ValueError("pass a collection of words, not one string")


def _check_signal(signal: str) -> None:
    if set(signal) - {".", "-"}:
        raise ValueError("a signal without gaps may hold only '.' and '-'")


def _table_key(char: str, table: Mapping[str, str]) -> str:
    """Return the table's own spelling of char, or raise ValueError."""
    if char in table:
        return char
    # Only ASCII is folded. 'ı'.upper() is 'I' and 'ſ'.upper() is 'S', so a
    # plain upper() would silently accept letters that are not in the table.
    # swapcase() also covers a custom table that is written in lower case.
    if char.isascii() and char.swapcase() in table:
        return char.swapcase()
    raise ValueError(f"no Morse code for {char!r}")


def _encode_word(word: str, table: Mapping[str, str]) -> tuple[str, str]:
    """Return (word in table spelling, its code with no gaps)."""
    if not word:
        raise ValueError("a word must not be empty")
    keys = [_table_key(char, table) for char in word]
    return "".join(keys), "".join(table[key] for key in keys)


# -------------------------------------------------------- parts 1 and 2: gaps


def encode_text(text: str, table: Mapping[str, str] = MORSE_CODE) -> str:
    """Return the Morse code of text.

    One space separates letters and " / " separates words. Any run of
    whitespace in text is one word gap, and outer whitespace is ignored.
    ASCII letters match in either case. Return "" when text has no words.
    Raise ValueError for a character that the table does not hold.
    """
    _check_table(table)
    return " / ".join(
        " ".join(table[_table_key(char, table)] for char in word)
        for word in text.split()
    )


def decode_text(morse: str, table: Mapping[str, str] = MORSE_CODE) -> str:
    """Return the text of a Morse message in the format of encode_text.

    Letters come back as the table spells them, with one space between words.
    Extra whitespace is allowed. Return "" for a blank message. Raise
    ValueError for an unknown code or for a "/" without a word on each side.
    """
    _check_table(table)
    if not morse.strip():
        return ""
    char_of = {code: char for char, code in table.items()}
    words = []
    for chunk in morse.split("/"):
        codes = chunk.split()
        if not codes:
            raise ValueError("a word gap needs a word on each side")
        for code in codes:
            if code not in char_of:
                raise ValueError(f"unknown Morse code: {code!r}")
        words.append("".join(char_of[code] for code in codes))
    return " ".join(words)


# ----------------------------------------------- parts 3 and 4: no gaps left


class _Trie:
    """A binary trie of word codes. Node 0 is the root."""

    def __init__(self, dictionary: Iterable[str], table: Mapping[str, str]):
        _check_collection(dictionary)
        self.children: list[dict[str, int]] = [{}]
        self.words: list[list[str]] = [[]]  # the words that end at each node
        # The dict drops repeated words, including repeats in another case.
        for word, code in dict(_encode_word(w, table) for w in dictionary).items():
            node = 0
            for symbol in code:
                if symbol not in self.children[node]:
                    self.children[node][symbol] = len(self.children)
                    self.children.append({})
                    self.words.append([])
                node = self.children[node][symbol]
            self.words[node].append(word)

    def matches(self, signal: str, start: int) -> Iterator[tuple[int, list[str]]]:
        """Yield (end, words) for each end where signal[start:end] is a word."""
        node = 0
        for index in range(start, len(signal)):
            following = self.children[node].get(signal[index])
            if following is None:
                return
            node = following
            if self.words[node]:
                yield index + 1, self.words[node]


def _prepare(signal: str, dictionary: Iterable[str],
             table: Mapping[str, str]) -> _Trie:
    _check_table(table)
    _check_signal(signal)
    return _Trie(dictionary, table)


def _finishable(signal: str, trie: _Trie) -> list[bool]:
    """can_finish[i] tells whether signal[i:] splits into whole words."""
    n = len(signal)
    can_finish = [False] * n + [True]
    for start in range(n - 1, -1, -1):
        can_finish[start] = any(can_finish[end] for end, _ in
                                trie.matches(signal, start))
    return can_finish


def can_decode(signal: str, dictionary: Iterable[str],
               table: Mapping[str, str] = MORSE_CODE) -> bool:
    """Return True when signal is a run of dictionary words sent with no gaps.

    A word may be used many times. The empty signal gives True. Raise
    ValueError for a symbol other than "." and "-", for an empty word, or for
    a word that the table cannot encode.
    """
    return _finishable(signal, _prepare(signal, dictionary, table))[0]


def all_decodings(signal: str, dictionary: Iterable[str],
                  limit: Optional[int] = None,
                  table: Mapping[str, str] = MORSE_CODE) -> list[list[str]]:
    """Return every list of dictionary words whose joined code is signal.

    Words are spelled as the table spells them, and repeated dictionary words
    count once. The lists are in alphabetical (list comparison) order. The
    empty signal gives [[]]. With a limit, return only the first limit lists.
    Raise ValueError for a negative limit and for the inputs that can_decode
    rejects.
    """
    if limit is not None and limit < 0:
        raise ValueError("limit must not be negative")
    trie = _prepare(signal, dictionary, table)
    if limit is not None:
        limit = min(limit, sys.maxsize)  # islice rejects anything larger
    return list(islice(_walk(signal, trie), limit))


def _walk(signal: str, trie: _Trie) -> Iterator[list[str]]:
    """Backtrack over the choices that can still reach the end."""
    can_finish = _finishable(signal, trie)
    if not can_finish[0]:
        return
    n = len(signal)
    if n == 0:
        yield []
        return
    choices: dict[int, list[tuple[str, int]]] = {}

    def choices_at(start: int) -> list[tuple[str, int]]:
        if start not in choices:
            choices[start] = sorted(
                (word, end)
                for end, words in trie.matches(signal, start) if can_finish[end]
                for word in words)
        return choices[start]

    # An explicit stack replaces recursion, because a sentence can hold n words.
    sentence: list[str] = []
    stack = [iter(choices_at(0))]
    while stack:
        step = next(stack[-1], None)
        if step is None:
            stack.pop()
            if sentence:
                sentence.pop()
            continue
        word, end = step
        if end == n:
            yield sentence + [word]
        else:
            sentence.append(word)
            stack.append(iter(choices_at(end)))


# ------------------------------------------------------------------- variants


def count_distinct_encodings(words: Iterable[str],
                             table: Mapping[str, str] = MORSE_CODE) -> int:
    """Return how many different codes the words have when sent with no gaps.

    Raise ValueError for an empty word, for a character outside the table, or
    for one bare string in place of a collection.
    """
    _check_table(table)
    _check_collection(words)
    return len({_encode_word(word, table)[1] for word in words})


def count_decodings(signal: str, dictionary: Iterable[str],
                    table: Mapping[str, str] = MORSE_CODE) -> int:
    """Return the length of all_decodings(signal, dictionary)."""
    trie = _prepare(signal, dictionary, table)
    n = len(signal)
    ways = [0] * n + [1]
    for start in range(n - 1, -1, -1):
        ways[start] = sum(len(words) * ways[end]
                          for end, words in trie.matches(signal, start))
    return ways[0]


def count_letter_readings(signal: str,
                          table: Mapping[str, str] = MORSE_CODE) -> int:
    """Return how many character strings have signal as their code, no gaps."""
    return count_decodings(signal, table.keys(), table)


def fewest_words_decoding(signal: str, dictionary: Iterable[str],
                          table: Mapping[str, str] = MORSE_CODE
                          ) -> Optional[list[str]]:
    """Return the decoding with the fewest words, or None when there is none.

    Among equally short decodings, return the alphabetically first list. The
    empty signal gives [].
    """
    trie = _prepare(signal, dictionary, table)
    n = len(signal)
    unreachable = n + 1  # a real sentence has at most n words
    fewest = [unreachable] * n + [0]
    for start in range(n - 1, -1, -1):
        best = min((fewest[end] for end, _ in trie.matches(signal, start)),
                   default=unreachable)
        fewest[start] = min(unreachable, best + 1)
    if fewest[0] == unreachable:
        return None
    sentence: list[str] = []
    start = 0
    while start < n:
        word, start = min(
            (min(words), end) for end, words in trie.matches(signal, start)
            if fewest[end] == fewest[start] - 1)
        sentence.append(word)
    return sentence
