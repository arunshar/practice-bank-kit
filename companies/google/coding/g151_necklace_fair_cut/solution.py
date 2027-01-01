"""g151: split a circular string of D and R into two pieces with equal letter counts."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple


def _check_letters(s: str) -> None:
    if s.count("D") + s.count("R") != len(s):
        raise ValueError("the necklace may hold only the letters D and R")


def _as_cuts(start: int, half: int) -> List[int]:
    """Turn the piece s[start:start + half] into cut positions."""
    return [half] if start == 0 else [start, start + half]


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------


def find_cuts(s: str) -> Optional[List[int]]:
    """Return the cut positions of a fair split, or None when no split exists.

    Raise ValueError for other letters or for different totals of D and R.
    """
    _check_letters(s)
    if 2 * s.count("D") != len(s):
        raise ValueError("the necklace must hold as many D as R")
    return find_cuts_any_counts(s)


def pieces(s: str, cuts: Sequence[int]) -> Tuple[str, str]:
    """Return the two pieces that a list of zero, one or two cut positions makes."""
    if any(not 0 < p < len(s) for p in cuts):
        raise ValueError("a cut must lie inside the written string")
    if not cuts and not s:
        return "", ""
    if len(cuts) == 1:
        return s[:cuts[0]], s[cuts[0]:]
    if len(cuts) == 2 and cuts[0] < cuts[1]:
        i, j = cuts
        return s[i:j], s[j:] + s[:i]
    raise ValueError("expected one position, or two rising positions")


# ---------------------------------------------------------------------------
# Variant 1: the totals of D and R may differ
# ---------------------------------------------------------------------------


def find_cuts_any_counts(s: str) -> Optional[List[int]]:
    """Return the cut positions of a fair split, or None when no split exists.

    Raise ValueError for other letters.
    """
    _check_letters(s)
    total = s.count("D")
    if total % 2 or (len(s) - total) % 2:
        return None
    if not s:
        return []
    half, target = len(s) // 2, total // 2
    inside = s.count("D", 0, half)  # number of D in s[start:start + half]
    for start in range(half):
        if inside == target:
            return _as_cuts(start, half)
        inside += (s[start + half] == "D") - (s[start] == "D")
    raise AssertionError("unreachable: some start position must fit")


# ---------------------------------------------------------------------------
# Variant 2: as many D as R inside each piece
# ---------------------------------------------------------------------------


def find_balanced_cuts(s: str) -> Optional[List[int]]:
    """Return cuts for two non-empty pieces that each hold as many D as R, or None.

    Raise ValueError for other letters or for different totals of D and R.
    """
    _check_letters(s)
    if 2 * s.count("D") != len(s):
        raise ValueError("the necklace must hold as many D as R")
    first_seen: Dict[int, int] = {}  # D minus R before a position -> first position
    pair: Optional[List[int]] = None
    balance = 0
    for p, letter in enumerate(s):
        if p > 0 and balance == 0:
            return [p]
        if pair is None:
            if balance in first_seen:
                pair = [first_seen[balance], p]
            else:
                first_seen[balance] = p
        balance += 1 if letter == "D" else -1
    return pair


# ---------------------------------------------------------------------------
# Follow-up 2: the running count of D is already stored
# ---------------------------------------------------------------------------


def find_cuts_from_counts(d_before: Sequence[int]) -> Optional[List[int]]:
    """Return the cut positions of a fair split, or None when no split exists.

    d_before[i] is the number of D among the first i letters, so the list has one
    more entry than the necklace has letters. The entries are not checked one by one.
    """
    n = len(d_before) - 1
    if n < 0:
        raise ValueError("the list needs at least the entry for zero letters")
    total = d_before[n]
    if total % 2 or (n - total) % 2:
        return None
    if n == 0:
        return []
    half = n // 2

    def excess(start: int) -> int:
        return d_before[start + half] - d_before[start] - total // 2

    if excess(0) == 0:
        return [half]
    # excess(low) keeps the sign of excess(0), and excess(high) has the other sign.
    low, high = 0, half
    low_is_positive = excess(0) > 0
    while high - low > 1:
        middle = (low + high) // 2
        value = excess(middle)
        if value == 0:
            return [middle, middle + half]
        if (value > 0) == low_is_positive:
            low = middle
        else:
            high = middle
    raise ValueError("the list is not a running count of letters")
