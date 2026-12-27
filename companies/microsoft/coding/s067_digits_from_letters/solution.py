"""s067: rebuild sorted digits from the letters of number words."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from math import lcm
from typing import Mapping, Optional

# (word, digit, marker letter). When the rows are handled in this order, the
# marker occurs once in its word and in no word of a later row.
_PEEL_ORDER = (
    ("zero", 0, "z"),
    ("two", 2, "w"),
    ("four", 4, "u"),
    ("six", 6, "x"),
    ("eight", 8, "g"),
    ("three", 3, "h"),  # eight is gone
    ("five", 5, "f"),   # four is gone
    ("seven", 7, "s"),  # six is gone
    ("one", 1, "o"),    # zero, two and four are gone
    ("nine", 9, "i"),   # five, six and eight are gone
)


def digits_from_letters(s: str) -> str:
    """Return the digits whose English words use exactly the letters of s.

    The digits are in ascending order, with repeats kept. Raise ValueError
    when s cannot be built from the words zero to nine.
    """
    remaining = Counter(s)
    copies = [0] * 10
    for word, digit, marker in _PEEL_ORDER:
        count = remaining[marker]
        if count < 0:
            # An earlier word used more of this letter than s holds.
            raise ValueError("letters do not form number words")
        copies[digit] = count
        for letter in word:
            remaining[letter] -= count
    if any(remaining.values()):
        raise ValueError("letters do not form number words")
    return "".join(str(digit) * copies[digit] for digit in range(10))


def _check_words(words: Mapping[str, int]) -> list[tuple[int, str]]:
    """Validate a vocabulary and return (digit, word) pairs sorted by digit."""
    if not 1 <= len(words) <= 10:
        raise ValueError("a vocabulary needs 1 to 10 words")
    pairs = []
    for word, digit in words.items():
        if not isinstance(word, str) or not word:
            raise ValueError("each word must be a non-empty string")
        if type(digit) is not int or not 0 <= digit <= 9:
            raise ValueError("each digit must be an integer from 0 to 9")
        pairs.append((digit, word))
    if len({digit for digit, _ in pairs}) != len(pairs):
        raise ValueError("two words share a digit")
    return sorted(pairs)


def _row_reduce(rows: list[list[int]], columns: int) -> tuple[list[list[Fraction]], list[int]]:
    """Fully reduce the first `columns` columns with exact fractions.

    Returns the rows and the pivot columns. Pivot i sits in row i.
    """
    matrix = [[Fraction(value) for value in row] for row in rows]
    pivots: list[int] = []
    for column in range(columns):
        top = len(pivots)
        source = next((r for r in range(top, len(matrix)) if matrix[r][column]), None)
        if source is None:
            continue
        matrix[top], matrix[source] = matrix[source], matrix[top]
        scale = matrix[top][column]
        matrix[top] = [value / scale for value in matrix[top]]
        for r in range(len(matrix)):
            factor = matrix[r][column]
            if r != top and factor:
                matrix[r] = [a - factor * b for a, b in zip(matrix[r], matrix[top])]
        pivots.append(column)
    return matrix, pivots


def find_conflict(words: Mapping[str, int]) -> Optional[tuple[str, str]]:
    """Return two different digit strings whose words have the same letters.

    Each string is sorted by digit, and the smaller string comes first.
    Return None when no such pair exists. Raise ValueError for a bad
    vocabulary.
    """
    pairs = _check_words(words)
    counts = [Counter(word) for _, word in pairs]
    alphabet = sorted(set().union(*counts))
    rows = [[c[letter] for c in counts] for letter in alphabet]
    matrix, pivots = _row_reduce(rows, len(pairs))
    free = next((c for c in range(len(pairs)) if c not in pivots), None)
    if free is None:
        return None
    # Set the free word to 1 and the other free words to 0. The result is a
    # signed mix of words that uses zero letters in total.
    mix = [Fraction(0)] * len(pairs)
    mix[free] = Fraction(1)
    for r, column in enumerate(pivots):
        mix[column] = -matrix[r][free]
    scale = lcm(*(value.denominator for value in mix))
    whole = [int(value * scale) for value in mix]
    plus = "".join(str(d) * max(n, 0) for (d, _), n in zip(pairs, whole))
    minus = "".join(str(d) * max(-n, 0) for (d, _), n in zip(pairs, whole))
    return (min(plus, minus), max(plus, minus))


def decode_with_words(letters: str, words: Mapping[str, int]) -> str:
    """Return the digits whose words use exactly the given letters.

    The digits are in ascending order, with repeats kept. Raise ValueError
    for a bad vocabulary, for a vocabulary in which two different digit
    strings can have the same letters, and for letters that do not fit.
    """
    conflict = find_conflict(words)
    if conflict is not None:
        raise ValueError(f"ambiguous vocabulary: {conflict[0]} and {conflict[1]}")
    pairs = _check_words(words)
    counts = [Counter(word) for _, word in pairs]
    alphabet = sorted(set().union(*counts))
    have = Counter(letters)
    known = set(alphabet)
    if any(letter not in known for letter in have):
        raise ValueError("a letter occurs in no word")
    # One equation per letter: the uses over all words equal the supply.
    rows = [[c[letter] for c in counts] + [have[letter]] for letter in alphabet]
    matrix, pivots = _row_reduce(rows, len(pairs))
    if any(row[-1] for row in matrix[len(pivots):]):
        raise ValueError("letters do not form the given words")
    copies = [matrix[r][-1] for r in range(len(pairs))]
    if any(n < 0 or n.denominator != 1 for n in copies):
        raise ValueError("letters do not form the given words")
    return "".join(str(d) * int(n) for (d, _), n in zip(pairs, copies))


def all_decodings(letters: str, words: Mapping[str, int]) -> list[str]:
    """Return every sorted digit string whose words use exactly the letters.

    The strings are in dictionary order. The list is empty when nothing
    fits. Raise ValueError for a bad vocabulary. Meant for short inputs.
    """
    pairs = _check_words(words)
    needs = [Counter(word) for _, word in pairs]
    remaining = Counter(letters)
    found: list[str] = []

    def visit(index: int, prefix: str) -> None:  # depth is at most 10 words
        if index == len(pairs):
            if not any(remaining.values()):
                found.append(prefix)
            return
        need = needs[index]
        most = min(remaining[letter] // n for letter, n in need.items())
        for count in range(most + 1):
            for letter, n in need.items():
                remaining[letter] -= n * count
            visit(index + 1, prefix + str(pairs[index][0]) * count)
            for letter, n in need.items():
                remaining[letter] += n * count

    visit(0, "")
    return sorted(found)
