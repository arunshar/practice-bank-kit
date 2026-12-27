"""b008: shortest window of S that covers every character of T, counting repeats.

A span is a pair (start, end) with BOTH ends inclusive.
Characters are compared by exact code point, so 'A' and 'a' are different.
An empty T has no span to report, and the text functions return "" for it.
"""
from __future__ import annotations

from collections import Counter
from typing import Mapping, Optional

Span = tuple[int, int]

ASCII_SIZE = 128


# ---------------------------------------------------------------- base problem


def min_window_span(s: str, t: str) -> Optional[Span]:
    """Return the leftmost shortest covering span, or None when there is none."""
    if not t:
        return None

    need = Counter(t)
    have: dict[str, int] = dict.fromkeys(need, 0)
    unmet = len(need)  # distinct characters whose need is not met yet
    best: Optional[Span] = None
    left = 0

    for right, char in enumerate(s):
        if char in need:
            have[char] += 1
            # Equality, not >=, so an extra copy does not count twice.
            if have[char] == need[char]:
                unmet -= 1

        while unmet == 0:
            # Record first, because the removal below can break the window.
            # Strict < keeps the leftmost span on a tie.
            if best is None or right - left < best[1] - best[0]:
                best = (left, right)
            gone = s[left]
            if gone in need:
                if have[gone] == need[gone]:
                    unmet += 1
                have[gone] -= 1
            left += 1

    return best


def min_window(s: str, t: str) -> str:
    """Return the leftmost shortest covering text, or "" when there is none."""
    span = min_window_span(s, t)
    return "" if span is None else s[span[0] : span[1] + 1]


# ---------------------------------------------------------- all tied windows


def _all_shortest_spans(s: str, need: Mapping[str, int]) -> list[Span]:
    """Return every shortest span that meets `need`, ordered by start.

    Every value in `need` must be at least 1. An empty `need` gives [].
    """
    if not need:
        return []

    have: dict[str, int] = dict.fromkeys(need, 0)
    unmet = len(need)
    best_length = len(s) + 1  # longer than any real window
    spans: list[Span] = []
    left = 0

    for right, char in enumerate(s):
        if char in need:
            have[char] += 1
            if have[char] == need[char]:
                unmet -= 1

        while unmet == 0:
            length = right - left + 1
            if length < best_length:
                best_length = length
                spans = [(left, right)]  # the older, longer spans are dropped
            elif length == best_length:
                spans.append((left, right))
            gone = s[left]
            if gone in need:
                if have[gone] == need[gone]:
                    unmet += 1
                have[gone] -= 1
            left += 1

    return spans


def all_min_windows(s: str, t: str) -> list[Span]:
    """Return every covering span that ties for the shortest length.

    Equal text at two positions gives two spans. The list is ordered by start.
    """
    return _all_shortest_spans(s, Counter(t))


# ------------------------------------------------------------ the k variants


def _check_k(k: int) -> None:
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")


def min_windows_each_k(s: str, t: str, k: int) -> list[Span]:
    """Return all shortest spans with at least k copies of each DISTINCT char of T.

    Here k replaces the counts of T, so T = "aab" and T = "ab" mean the same.
    """
    _check_k(k)
    return _all_shortest_spans(s, dict.fromkeys(t, k))


def min_windows_scaled_k(s: str, t: str, k: int) -> list[Span]:
    """Return all shortest spans that cover k full copies of T.

    Here k multiplies the counts of T, so T = "aab" with k = 2 needs aaaabb.
    """
    _check_k(k)
    return _all_shortest_spans(s, {c: n * k for c, n in Counter(t).items()})


# ----------------------------------------------- strict constant-time lookups


def _ascii_codes(text: str, name: str) -> list[int]:
    codes = [ord(char) for char in text]
    for position, code in enumerate(codes):
        if code >= ASCII_SIZE:
            raise ValueError(f"{name}[{position}] is not an ASCII character")
    return codes


def min_window_ascii(s: str, t: str) -> str:
    """Return the min_window answer for ASCII input without any hash table.

    Raise ValueError when S or T holds a character outside ASCII.
    """
    s_codes = _ascii_codes(s, "s")
    t_codes = _ascii_codes(t, "t")
    if not t_codes:
        return ""

    # balance[c] = copies still needed. A negative value counts spare copies.
    balance = [0] * ASCII_SIZE
    for code in t_codes:
        balance[code] += 1

    missing = len(t_codes)  # single copies still missing, repeats included
    best_start, best_length = 0, len(s_codes) + 1
    left = 0

    for right, code in enumerate(s_codes):
        if balance[code] > 0:  # this copy was really needed
            missing -= 1
        balance[code] -= 1

        while missing == 0:
            if right - left + 1 < best_length:
                best_start, best_length = left, right - left + 1
            gone = s_codes[left]
            balance[gone] += 1
            if balance[gone] > 0:  # a needed copy has left the window
                missing += 1
            left += 1

    if best_length > len(s_codes):
        return ""
    return s[best_start : best_start + best_length]
