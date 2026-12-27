"""Anagram check and imperfection scoring.

The module holds an exact anagram check, a distance with three score scales, an
evidence report, text cleaning for phrases, a score with configurable costs, and
a tracker that keeps the score current while characters come and go. All scores
are exact fractions, and all counting runs in linear time.
"""
from __future__ import annotations

import unicodedata
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

_SIDES = ("first", "second")
_TOP_POINTS = 10


def is_anagram(first: str, second: str) -> bool:
    """Return True when both strings use the same characters the same number of times."""
    return len(first) == len(second) and Counter(first) == Counter(second)


def _matched(first: str, second: str) -> int:
    """Return the number of characters that find a partner in the other string."""
    first_counts, second_counts = Counter(first), Counter(second)
    return sum(min(count, second_counts[char]) for char, count in first_counts.items())


def _ratio(matched: int, longer: int) -> Fraction:
    """Return matched / longer as an exact fraction, where two empty strings give 1."""
    if longer == 0:
        return Fraction(1)
    return Fraction(matched, longer)


def anagram_distance(first: str, second: str) -> int:
    """Return the fewest steps that turn second into an anagram of first.

    One step adds, removes or replaces one character. Moving a character is free.
    """
    return max(len(first), len(second)) - _matched(first, second)


def anagram_score(first: str, second: str) -> Fraction:
    """Return the score from 0 to 1, relative to the length of the longer string."""
    return _ratio(_matched(first, second), max(len(first), len(second)))


def ten_point_score(first: str, second: str) -> int:
    """Return 10 minus one point per step of distance, and never less than 0."""
    return max(0, _TOP_POINTS - anagram_distance(first, second))


def percent_score(first: str, second: str) -> int:
    """Return the score as a whole percent. Only a true anagram gives 100."""
    return int(anagram_score(first, second) * 100)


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
    missing = first_counts - second_counts
    extra = second_counts - first_counts
    return AnagramReport(
        distance=anagram_distance(first, second),
        score=anagram_score(first, second),
        missing=tuple(missing.items()),
        extra=tuple(extra.items()),
    )


def clean_text(text: str) -> str:
    """Return text without case differences, keeping only letters and digits.

    Marks such as accents and vowel signs stay when they follow a kept character.
    Both stored forms of an accented letter give the same result.
    """
    folded = unicodedata.normalize("NFD", text).casefold()
    kept: list[str] = []
    previous_kept = False
    for char in unicodedata.normalize("NFC", folded):
        if unicodedata.category(char).startswith("M"):
            keep = previous_kept
        else:
            keep = char.isalnum()
        if keep:
            kept.append(char)
        previous_kept = keep
    return "".join(kept)


def _require_cost(name: str, value: int) -> None:
    """Raise ValueError unless value is a positive integer."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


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
    _require_cost("missing_cost", missing_cost)
    _require_cost("extra_cost", extra_cost)
    _require_cost("replace_cost", replace_cost)

    def repair_cost(missing: int, extra: int) -> int:
        replaced = min(missing, extra)
        return (
            replaced * replace_cost
            + (missing - replaced) * missing_cost
            + (extra - replaced) * extra_cost
        )

    worst = repair_cost(len(first), len(second))
    if worst == 0:
        return Fraction(1)
    matched = _matched(first, second)
    actual = repair_cost(len(first) - matched, len(second) - matched)
    return 1 - Fraction(actual, worst)


class AnagramTracker:
    """Compare two strings whose characters arrive and leave one at a time.

    A side is the text "first" or "second". Every method that takes a side
    raises ValueError for any other value. Each call takes constant time.
    """

    def __init__(self) -> None:
        self._counts: dict[str, Counter[str]] = {side: Counter() for side in _SIDES}
        self._lengths: dict[str, int] = {side: 0 for side in _SIDES}
        self._matched = 0

    def _lookup(self, side: str, char: str) -> tuple[Counter[str], Counter[str]]:
        """Validate the arguments and return (this side's counts, the other side's)."""
        if side not in _SIDES:
            raise ValueError(f"side must be 'first' or 'second', got {side!r}")
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("char must be exactly one character")
        other = _SIDES[1 - _SIDES.index(side)]
        return self._counts[side], self._counts[other]

    def add(self, side: str, char: str) -> None:
        """Add one character to a side. Raise ValueError unless char is one character."""
        own, other = self._lookup(side, char)
        if own[char] < other[char]:
            self._matched += 1
        own[char] += 1
        self._lengths[side] += 1

    def remove(self, side: str, char: str) -> None:
        """Remove one character from a side. Raise ValueError if the side lacks it."""
        own, other = self._lookup(side, char)
        if own[char] == 0:
            raise ValueError(f"the {side} side does not hold {char!r}")
        if own[char] < other[char]:
            self._matched -= 1
        own[char] -= 1
        if own[char] == 0:
            del own[char]
        self._lengths[side] -= 1

    def distance(self) -> int:
        """Return the current distance, as anagram_distance defines it."""
        return max(self._lengths.values()) - self._matched

    def score(self) -> Fraction:
        """Return the current score, as anagram_score defines it."""
        return _ratio(self._matched, max(self._lengths.values()))
