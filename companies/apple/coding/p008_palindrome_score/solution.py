"""p008: exact palindrome check and a 0 to 100 palindrome closeness score."""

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
    """Return True if s reads the same in both directions.

    Case matters and every character counts. The empty string gives True.
    """
    left, right = 0, len(s) - 1
    while left < right:
        if s[left] != s[right]:
            return False
        left += 1
        right -= 1
    return True


def _is_ascii_alnum(ch: str) -> bool:
    """str.isalnum alone also accepts letters and digits of other scripts."""
    return ch.isascii() and ch.isalnum()


def is_clean_palindrome(s: str) -> bool:
    """Return True if the letters and digits of s read the same in both directions.

    Only A-Z, a-z and 0-9 count, and every other character is skipped. Upper
    and lower case are equal. Return True if nothing is left to compare.
    """
    left, right = 0, len(s) - 1
    while left < right:
        if not _is_ascii_alnum(s[left]):
            left += 1
        elif not _is_ascii_alnum(s[right]):
            right -= 1
        elif s[left].lower() != s[right].lower():
            return False
        else:
            left += 1
            right -= 1
    return True


def answer_for_line(line: str) -> str:
    """Return "true" or "false" for one input line.

    One trailing line ending is not part of the string. Spaces are.
    """
    if line.endswith("\n"):
        line = line[:-1]
        if line.endswith("\r"):
            line = line[:-1]
    return "true" if is_palindrome(line) else "false"


def clean_text(text: str) -> tuple[str, int]:
    """Return (cleaned text, number of removed characters).

    Cleaning ignores case and keeps only letters and digits of any script. The
    test is str.isalnum, which also accepts number signs such as one half.
    A letter written as a base plus an accent counts as one letter when
    Unicode has a single character for it. Removed characters are counted
    after case folding and this composition.
    """
    # Compose after folding, because folding can split a letter from its accent.
    folded = unicodedata.normalize("NFC", text.casefold())
    kept = "".join(ch for ch in folded if ch.isalnum())
    return kept, len(folded) - len(kept)


def min_edits_to_palindrome(
    t: str, max_edits: Optional[int] = None, allow_replace: bool = True
) -> Optional[int]:
    """Return the fewest single-character edits that make t a palindrome.

    An edit inserts or deletes one character, or replaces one character when
    allow_replace is True. Characters are compared exactly.
    Return None if max_edits is given and more than max_edits are needed.
    Raise ValueError if max_edits is negative.
    """
    if max_edits is not None and max_edits < 0:
        raise ValueError("max_edits must not be negative")
    n = len(t)

    def slide(a: int, b: int) -> int:
        """Skip free matching pairs, with a used on the left and b on the right."""
        while n - a - b >= 2 and t[a] == t[n - 1 - b]:
            a += 1
            b += 1
        return a

    # frontier[delta] is the largest left count a that the current number of
    # edits can reach, where delta = a - b and b is the right count.
    frontier = {0: slide(0, 0)}
    edits = 0
    while True:
        if any(n - a - (a - delta) <= 1 for delta, a in frontier.items()):
            return edits
        if edits == max_edits:
            return None
        edits += 1
        reached: dict[int, int] = {}
        for delta, a in frontier.items():
            moves = [(delta + 1, a + 1), (delta - 1, a)]  # drop left, drop right
            if allow_replace:
                moves.append((delta, a + 1))  # make the two ends equal
            for new_delta, new_a in moves:
                if new_a > reached.get(new_delta, -1):
                    reached[new_delta] = new_a
        frontier = {d: slide(a, a - d) for d, a in reached.items()}


def _round_half_up(value: Fraction) -> int:
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


def score_palindrome(
    text: str,
    *,
    clean: bool = True,
    pair_weight: int = DEFAULT_PAIR_WEIGHT,
    max_edits: int = DEFAULT_MAX_EDITS,
) -> PalindromeReport:
    """Return the closeness report for text.

    Let P be the number of mirrored pairs of the cleaned text, M the number of
    pairs that differ, and E the fewest inserts, deletes or replacements that
    give a palindrome. Then:
      pair_score = 100 * (1 - M / P)
      edit_score = 100 * (1 - E / P)
      score = the weighted mean, with pair_weight percent on pair_score and
              the rest on edit_score, rounded half up to a whole number.
    Rounding never gives 100 when M > 0, and never gives 0 when the exact
    value is above 0. All three scores are 100 when P is 0.
    If E is above max_edits, edit_count is None and M is used in place of E.
    With clean=False the text is scored as it is and removed_count is 0.
    mismatch_positions holds the first MAX_REPORTED_MISMATCHES differing pairs
    as (left index, right index) in the cleaned text, outermost first.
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
        if cleaned[i] != cleaned[n - 1 - i]:
            mismatches += 1
            if len(positions) < MAX_REPORTED_MISMATCHES:
                positions.append((i, n - 1 - i))

    edits = min_edits_to_palindrome(cleaned, max_edits)
    edits_used = mismatches if edits is None else edits

    if pairs == 0:
        pair_exact = edit_exact = Fraction(100)
    else:
        pair_exact = 100 - Fraction(100 * mismatches, pairs)
        edit_exact = 100 - Fraction(100 * edits_used, pairs)
    exact = (pair_weight * pair_exact + (100 - pair_weight) * edit_exact) / 100
    score = _round_half_up(exact)
    if mismatches > 0:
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
    """Return the alternative blend that divides edits by the text length.

    On the cleaned text of length n, return
    0.70 * pair_score + 0.30 * 100 * (1 - edits / n), rounded half up.
    Return 100 when the cleaned text has fewer than two characters.
    allow_replace has the same meaning as in min_edits_to_palindrome.
    """
    cleaned, _ = clean_text(text)
    n = len(cleaned)
    if n < 2:
        return 100
    pairs = n // 2
    matched = sum(cleaned[i] == cleaned[n - 1 - i] for i in range(pairs))
    edits = min_edits_to_palindrome(cleaned, allow_replace=allow_replace)
    assert edits is not None  # no budget was given
    return _round_half_up(Fraction(70 * matched, pairs) + Fraction(30 * (n - edits), n))


def longest_palindromic_block(t: str) -> tuple[int, int]:
    """Return (start, length) of the longest contiguous palindrome in t.

    Characters are compared exactly. The leftmost block wins a tie.
    The empty string gives (0, 0).
    """
    # Manacher's algorithm on "|a|b|c|", so odd and even blocks look alike.
    padded = ["|"]
    for ch in t:
        padded += [ch, "|"]
    size = len(padded)
    radius = [0] * size
    center = right = 0
    best_start = best_length = 0
    for i in range(size):
        r = min(right - i, radius[2 * center - i]) if i < right else 0
        # Even positions hold separators and odd ones hold characters. Both
        # sides share a parity, so a separator never meets a character.
        while i - r - 1 >= 0 and i + r + 1 < size and padded[i - r - 1] == padded[i + r + 1]:
            r += 1
        radius[i] = r
        if i + r > right:
            center, right = i, i + r
        if r > best_length:  # strict, so the leftmost block stays
            best_start, best_length = (i - r) // 2, r
    return best_start, best_length


def palindromic_content_percent(text: str) -> int:
    """Return the share of the cleaned text inside its longest palindromic block.

    The share is a whole percent, rounded half up. It is 100 only when the
    whole cleaned text is a palindrome, so any other text gives at most 99.
    An empty cleaned text gives 100.
    """
    cleaned, _ = clean_text(text)
    if not cleaned:
        return 100
    _, length = longest_palindromic_block(cleaned)
    if length == len(cleaned):
        return 100
    return min(99, _round_half_up(Fraction(100 * length, len(cleaned))))


if __name__ == "__main__":
    print(answer_for_line(sys.stdin.readline()))
