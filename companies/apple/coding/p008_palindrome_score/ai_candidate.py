"""Palindrome check and a 0 to 100 palindrome closeness score.

The exact check uses two pointers. The scorer cleans the text, compares the
mirrored pairs, and runs a frontier search for the fewest repairing edits. The
two aspects are blended with exact fractions. Everything runs in time linear in
the text length, times the number of edits for the edit search.
"""

from __future__ import annotations

import sys
import unicodedata
from dataclasses import dataclass
from fractions import Fraction
from typing import Optional

DEFAULT_PAIR_WEIGHT = 70
DEFAULT_MAX_EDITS = 200
MAX_REPORTED_MISMATCHES = 20


@dataclass(frozen=True)
class PalindromeReport:
    """The score of one string and the facts that explain it."""

    score: int  # 0 to 100
    pair_score: float  # 0 to 100, from mirrored pairs only
    edit_score: float  # 0 to 100, from edits only
    cleaned: str  # the text that was scored
    removed_count: int  # characters dropped by the cleanup
    pair_count: int  # len(cleaned) // 2
    mismatch_count: int  # mirrored pairs whose two characters differ
    mismatch_positions: tuple[tuple[int, int], ...]  # first few, outermost first
    edit_count: Optional[int]  # None when it is above the edit budget


def is_palindrome(s: str) -> bool:
    """Return True if s reads the same in both directions, case included."""
    left, right = 0, len(s) - 1
    while left < right:
        if s[left] != s[right]:
            return False
        left += 1
        right -= 1
    return True


def answer_for_line(line: str) -> str:
    """Return "true" or "false" for one input line, without its line ending."""
    if line.endswith("\r\n"):
        line = line[:-2]
    elif line.endswith("\n"):
        line = line[:-1]
    return "true" if is_palindrome(line) else "false"


def clean_text(text: str) -> tuple[str, int]:
    """Return (cleaned text, number of removed characters).

    Case is folded, accents are composed, and only letters and digits stay.
    """
    folded = unicodedata.normalize("NFC", text.casefold())
    kept = "".join(filter(str.isalnum, folded))
    return kept, len(folded) - len(kept)


def min_edits_to_palindrome(
    t: str, max_edits: Optional[int] = None, allow_replace: bool = True
) -> Optional[int]:
    """Return the fewest single-character edits that make t a palindrome.

    An edit inserts or deletes one character, or replaces one character when
    allow_replace is True. Return None if more than max_edits are needed.
    Raise ValueError if max_edits is negative.
    """
    if max_edits is not None and max_edits < 0:
        raise ValueError("max_edits must not be negative")
    n = len(t)

    def advance(left: int, right: int) -> int:
        """Consume matching end pairs and return the new left count."""
        while left + right <= n - 2 and t[left] == t[n - 1 - right]:
            left += 1
            right += 1
        return left

    # Maps (left count - right count) to the furthest left count reached.
    frontier: dict[int, int] = {0: advance(0, 0)}
    edits = 0
    while max_edits is None or edits < max_edits:
        if any(n - (2 * left - diff) <= 1 for diff, left in frontier.items()):
            return edits
        following: dict[int, int] = {}
        for diff, left in frontier.items():
            steps = [(diff + 1, left + 1), (diff - 1, left)]
            if allow_replace:
                steps.append((diff, left + 1))
            for new_diff, new_left in steps:
                following[new_diff] = max(following.get(new_diff, 0), new_left)
        frontier = {diff: advance(left, left - diff) for diff, left in following.items()}
        edits += 1
    return None


def _to_whole_percent(value: Fraction) -> int:
    """Round an exact percentage to a whole number."""
    return round(value)


def score_palindrome(
    text: str,
    *,
    clean: bool = True,
    pair_weight: int = DEFAULT_PAIR_WEIGHT,
    max_edits: int = DEFAULT_MAX_EDITS,
) -> PalindromeReport:
    """Return the closeness report for text.

    With P mirrored pairs, M differing pairs and E repairing edits, the pair
    score is 100 * (1 - M / P) and the edit score is 100 * (1 - E / P). The
    score is their weighted mean as a whole number. M replaces E when E is above
    max_edits. Only a palindrome scores 100, and only an exact zero scores 0.
    Raise ValueError if pair_weight is not a whole number from 0 to 100 or if
    max_edits is negative.
    """
    if type(pair_weight) is not int or not 0 <= pair_weight <= 100:
        raise ValueError("pair_weight must be a whole number from 0 to 100")
    if max_edits < 0:
        raise ValueError("max_edits must not be negative")

    cleaned, removed = clean_text(text) if clean else (text, 0)
    n = len(cleaned)
    pairs = n // 2
    mismatches = 0
    positions: list[tuple[int, int]] = []
    for i in range(pairs):
        j = n - 1 - i
        if cleaned[i] != cleaned[j]:
            mismatches += 1
            if len(positions) < MAX_REPORTED_MISMATCHES:
                positions.append((i, j))

    edits = min_edits_to_palindrome(cleaned, max_edits)
    if pairs == 0:
        pair_exact = edit_exact = Fraction(100)
    else:
        edits_used = mismatches if edits is None else edits
        pair_exact = Fraction(100 * (pairs - mismatches), pairs)
        edit_exact = Fraction(100 * (pairs - edits_used), pairs)

    exact = (pair_weight * pair_exact + (100 - pair_weight) * edit_exact) / 100
    score = _to_whole_percent(exact)
    if mismatches:
        score = min(score, 99)
    if exact > 0:
        score = max(score, 1)

    return PalindromeReport(
        score=score,
        pair_score=float(pair_exact),
        edit_score=float(edit_exact),
        cleaned=cleaned,
        removed_count=removed,
        pair_count=pairs,
        mismatch_count=mismatches,
        mismatch_positions=tuple(positions),
        edit_count=edits,
    )


def length_normalized_blend(text: str, allow_replace: bool = True) -> int:
    """Return 70 percent pair score plus 30 percent of 100 * (1 - edits / n).

    A cleaned text with fewer than two characters gives 100.
    """
    cleaned, _ = clean_text(text)
    n = len(cleaned)
    if n < 2:
        return 100
    pairs = n // 2
    matched = sum(cleaned[i] == cleaned[n - 1 - i] for i in range(pairs))
    edits = min_edits_to_palindrome(cleaned, allow_replace=allow_replace)
    assert edits is not None
    return _to_whole_percent(Fraction(70 * matched, pairs) + Fraction(30 * (n - edits), n))


def longest_palindromic_block(t: str) -> tuple[int, int]:
    """Return (start, length) of the longest contiguous palindrome in t.

    The leftmost block wins a tie. The empty string gives (0, 0).
    """
    n = len(t)
    best_start = best_length = 0
    # Even centers sit on a character and odd centers sit between two.
    for center in range(2 * n - 1):
        left = center // 2
        right = left + center % 2
        while left >= 0 and right < n and t[left] == t[right]:
            left -= 1
            right += 1
        length = right - left - 1
        if length > best_length:
            best_start, best_length = left + 1, length
    return best_start, best_length


def palindromic_content_percent(text: str) -> int:
    """Return the share of the cleaned text inside its longest palindromic block.

    Only a full palindrome gives 100. An empty cleaned text gives 100.
    """
    cleaned, _ = clean_text(text)
    if not cleaned:
        return 100
    _, length = longest_palindromic_block(cleaned)
    if length == len(cleaned):
        return 100
    return min(99, _to_whole_percent(Fraction(100 * length, len(cleaned))))


def is_clean_palindrome(s: str) -> bool:
    """Return True if the letters and digits of s read the same in both directions.

    Only A-Z, a-z and 0-9 count, and every other character is skipped. Upper
    and lower case are equal. Return True if nothing is left to compare.
    """
    kept = [ch.lower() for ch in s if ch.isascii() and ch.isalnum()]
    return kept == kept[::-1]


if __name__ == "__main__":
    print(answer_for_line(sys.stdin.readline()))
