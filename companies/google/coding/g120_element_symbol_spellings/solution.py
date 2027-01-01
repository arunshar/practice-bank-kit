"""g120: Count the ways to spell a word with chemical element symbols."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable


def _check(symbols: Iterable[str], word: str) -> set[str]:
    """Return the distinct symbols as given, or raise ValueError."""
    if isinstance(symbols, str):
        raise ValueError("symbols must be a collection of strings, not one string")
    known: set[str] = set()
    for text in symbols:
        if not (isinstance(text, str) and text.isascii() and text.isalpha()):
            raise ValueError(f"not a symbol of ASCII letters: {text!r}")
        known.add(text)
    # lower() maps a few other characters to ASCII letters, so reject them here.
    if not isinstance(word, str) or (word and not (word.isascii() and word.isalpha())):
        raise ValueError(f"not a word of ASCII letters: {word!r}")
    return known


def _count(known: set[str], word: str) -> int:
    lengths = sorted({len(symbol) for symbol in known})
    n = len(word)
    # ways[i] is the number of spellings of word[i:].
    ways = [0] * n + [1]
    for start in range(n - 1, -1, -1):
        for length in lengths:
            end = start + length
            if end <= n and word[start:end] in known:
                ways[start] += ways[end]
    return ways[0]


def count_symbol_spellings(symbols: Iterable[str], word: str) -> int:
    """Return the number of ways to write word as symbols, ignoring case."""
    known = _check(symbols, word)
    return _count({symbol.lower() for symbol in known}, word.lower())


def count_exact_case_spellings(symbols: Iterable[str], word: str) -> int:
    """Return the number of ways when upper and lower case must match."""
    return _count(_check(symbols, word), word)


def list_symbol_spellings(symbols: Iterable[str], word: str) -> list[list[str]]:
    """Return every spelling as a list of symbols, ignoring case.

    Each symbol is written with one capital letter first. Spellings with a
    shorter first symbol come first, then a shorter second symbol, and so on.
    """
    known = {symbol.lower() for symbol in _check(symbols, word)}
    lengths = sorted({len(symbol) for symbol in known})
    text, n = word.lower(), len(word)
    if n == 0:
        return [[]]
    # ends[i] holds each end of a symbol at i after which the rest can be spelled.
    ends: list[list[int]] = [[] for _ in range(n)]
    for start in range(n - 1, -1, -1):
        for length in lengths:
            end = start + length
            if end <= n and text[start:end] in known and (end == n or ends[end]):
                ends[start].append(end)
    found: list[list[str]] = []
    pieces: list[str] = []
    # An explicit stack keeps long words away from the recursion limit.
    stack = [(0, iter(ends[0]))]
    while stack:
        start, choices = stack[-1]
        end = next(choices, None)
        if end is None:
            stack.pop()
            if pieces:
                pieces.pop()
            continue
        symbol = text[start:end].capitalize()
        if end == n:
            found.append([*pieces, symbol])
        else:
            pieces.append(symbol)
            stack.append((end, iter(ends[end])))
    return found


class SpellingCounter:
    """Keep the base answer while the letters of a word arrive one by one."""

    def __init__(self, symbols: Iterable[str]) -> None:
        self._known = {symbol.lower() for symbol in _check(symbols, "")}
        self._lengths = sorted({len(symbol) for symbol in self._known})
        self._longest = max(self._lengths, default=1)
        self._tail = ""  # The last letters, at most as many as the longest symbol.
        # The counts for the last prefixes. The empty prefix has one spelling.
        self._ways = deque([1], maxlen=self._longest)

    def add(self, letter: str) -> int:
        """Return the number of spellings of all letters so far, with this one."""
        _check((), letter)
        if len(letter) != 1:
            raise ValueError("add exactly one letter at a time")
        self._tail = (self._tail + letter.lower())[-self._longest :]
        total = sum(
            self._ways[-length]
            for length in self._lengths
            if length <= len(self._tail) and self._tail[-length:] in self._known
        )
        self._ways.append(total)
        return total
