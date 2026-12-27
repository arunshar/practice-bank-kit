"""p024: anagram check and a score for how far a pair is from an anagram."""

from __future__ import annotations

import unicodedata
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction


def is_anagram(first: str, second: str) -> bool:
    """Return True when both strings use the same characters the same number of times."""
    if len(first) != len(second):
        return False
    remaining: dict[str, int] = {}
    for char in first:
        remaining[char] = remaining.get(char, 0) + 1
    for char in second:
        left = remaining.get(char, 0)
        if left == 0:
            return False
        remaining[char] = left - 1
    # The lengths are equal and every character found a partner, so nothing is left over.
    return True


def _shared_count(first: str, second: str) -> int:
    """Return how many characters pair up between the two strings."""
    # Counter intersection keeps the smaller count of each character.
    return sum((Counter(first) & Counter(second)).values())


def anagram_distance(first: str, second: str) -> int:
    """Return the fewest steps that turn second into an anagram of first.

    One step adds, removes or replaces one character. Moving a character is free.
    """
    return max(len(first), len(second)) - _shared_count(first, second)


def anagram_score(first: str, second: str) -> Fraction:
    """Return the score from 0 to 1, relative to the length of the longer string.

    Two empty strings give 1.
    """
    longer = max(len(first), len(second))
    return Fraction(_shared_count(first, second), longer) if longer else Fraction(1)


def ten_point_score(first: str, second: str) -> int:
    """Return 10 minus one point per step of distance, and never less than 0."""
    return max(0, 10 - anagram_distance(first, second))


def percent_score(first: str, second: str) -> int:
    """Return the score as a whole percent, rounded down.

    The result is 100 only for a true anagram.
    """
    score = anagram_score(first, second)
    return score.numerator * 100 // score.denominator


@dataclass(frozen=True)
class AnagramReport:
    """The comparison of two strings, with the evidence behind the score.

    distance: the result of anagram_distance for the pair.
    score: the result of anagram_score for the pair.
    missing: characters that the first string has and the second lacks. Each is
        a (character, how many) pair, and the pairs are in character order.
    extra: characters that the second string has and the first lacks, in the
        same form.
    """

    distance: int
    score: Fraction
    missing: tuple[tuple[str, int], ...]
    extra: tuple[tuple[str, int], ...]


def compare(first: str, second: str) -> AnagramReport:
    """Return the full report for the pair (first, second)."""
    first_counts, second_counts = Counter(first), Counter(second)
    # Counter subtraction keeps only the positive differences.
    return AnagramReport(
        distance=anagram_distance(first, second),
        score=anagram_score(first, second),
        missing=tuple(sorted((first_counts - second_counts).items())),
        extra=tuple(sorted((second_counts - first_counts).items())),
    )


def clean_text(text: str) -> str:
    """Return text without case differences, keeping only letters and digits.

    A mark that follows a kept character, such as an accent or a vowel sign,
    stays too. An accented letter gives the same result in its one-character
    form and its letter-plus-accent form. Number signs such as a raised 2 count
    as digits.
    """
    folded = unicodedata.normalize("NFD", text).casefold()
    composed = unicodedata.normalize("NFC", folded)
    kept: list[str] = []
    after_kept = False
    for char in composed:
        # Marks are not alphanumeric, but many scripts need them to tell words apart.
        is_mark = unicodedata.category(char).startswith("M")
        after_kept = char.isalnum() or (is_mark and after_kept)
        if after_kept:
            kept.append(char)
    return "".join(kept)


def _check_weight(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def weighted_score(
    first: str,
    second: str,
    missing_cost: int = 1,
    extra_cost: int = 1,
    replace_cost: int = 1,
) -> Fraction:
    """Return a score from 0 to 1 when the three kinds of step have their own costs.

    missing_cost is the price of adding one character to second, extra_cost of
    removing one from it, and replace_cost of replacing one in it. The score is
    1 minus the cheapest repair cost, divided by the cheapest repair cost of two
    strings with the same lengths and nothing in common. Two empty strings give 1.
    Raise ValueError for a cost that is not a positive integer.
    """
    _check_weight("missing_cost", missing_cost)
    _check_weight("extra_cost", extra_cost)
    _check_weight("replace_cost", replace_cost)

    # Replacing a character can also be done as one removal and one addition.
    swap_cost = min(replace_cost, missing_cost + extra_cost)

    def repair_cost(missing: int, extra: int) -> int:
        swaps = min(missing, extra)
        return (
            swaps * swap_cost
            + (missing - swaps) * missing_cost
            + (extra - swaps) * extra_cost
        )

    worst = repair_cost(len(first), len(second))
    if worst == 0:
        return Fraction(1)
    shared = _shared_count(first, second)
    actual = repair_cost(len(first) - shared, len(second) - shared)
    return 1 - Fraction(actual, worst)


class AnagramTracker:
    """Compare two strings whose characters arrive and leave one at a time.

    A side is the text "first" or "second". Every method that takes a side
    raises ValueError for any other value.
    """

    def __init__(self) -> None:
        self._counts: dict[str, dict[str, int]] = {"first": {}, "second": {}}
        self._sizes = {"first": 0, "second": 0}
        self._shared = 0

    def _sides(self, side: str, char: str) -> tuple[dict[str, int], dict[str, int]]:
        if side not in ("first", "second"):
            raise ValueError("side must be 'first' or 'second'")
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("char must be exactly one character")
        other = "second" if side == "first" else "first"
        return self._counts[side], self._counts[other]

    def add(self, side: str, char: str) -> None:
        """Add one character to a side. Raise ValueError unless char is one character."""
        mine, theirs = self._sides(side, char)
        count = mine.get(char, 0)
        if count < theirs.get(char, 0):  # The other side has a spare one to pair with.
            self._shared += 1
        mine[char] = count + 1
        self._sizes[side] += 1

    def remove(self, side: str, char: str) -> None:
        """Remove one character from a side. Raise ValueError if the side lacks it."""
        mine, theirs = self._sides(side, char)
        count = mine.get(char, 0)
        if count == 0:
            raise ValueError("the side does not hold this character")
        if count <= theirs.get(char, 0):  # This copy was paired, so a pair breaks.
            self._shared -= 1
        if count == 1:
            del mine[char]
        else:
            mine[char] = count - 1
        self._sizes[side] -= 1

    def distance(self) -> int:
        """Return the current distance, as anagram_distance defines it."""
        return max(self._sizes.values()) - self._shared

    def score(self) -> Fraction:
        """Return the current score, as anagram_score defines it."""
        longer = max(self._sizes.values())
        return Fraction(self._shared, longer) if longer else Fraction(1)
