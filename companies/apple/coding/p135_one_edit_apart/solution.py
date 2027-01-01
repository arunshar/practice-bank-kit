"""p135: decide whether two strings are exactly one edit apart, with variants."""

from __future__ import annotations

from typing import Iterable, Optional, Tuple

Edit = Tuple[str, int, str]


def _first_difference(s: str, t: str) -> int:
    """Return the first index where s and t differ, or the shorter length."""
    limit = min(len(s), len(t))
    i = 0
    while i < limit and s[i] == t[i]:
        i += 1
    return i


def _same_rest(s: str, i: int, t: str, j: int) -> bool:
    """Return True when s from index i on equals t from index j on."""
    if len(s) - i != len(t) - j:
        return False
    while i < len(s):
        if s[i] != t[j]:
            return False
        i += 1
        j += 1
    return True


def is_one_edit_apart(s: str, t: str) -> bool:
    """Return True when exactly one insert, delete or replace turns s into t."""
    if len(s) > len(t):
        s, t = t, s  # a delete in one direction is an insert in the other
    if len(t) - len(s) > 1:
        return False  # an early exit, because one edit changes the length by at most 1
    i = _first_difference(s, t)
    if len(s) == len(t):
        # i == len(s) means that the strings are equal, which is zero edits.
        return i < len(s) and _same_rest(s, i + 1, t, i + 1)
    return _same_rest(s, i, t, i + 1)


def at_most_one_edit(s: str, t: str) -> bool:
    """Return True when zero or one edits turn s into t."""
    return s == t or is_one_edit_apart(s, t)


def find_single_edit(s: str, t: str) -> Optional[Edit]:
    """Return (operation, index, character) for the edit that turns s into t.

    The index refers to s, and the largest valid index is returned. The
    character is "" for a delete. Return None unless the strings are exactly one
    edit apart.
    """
    i = _first_difference(s, t)
    if len(s) == len(t):
        if i < len(s) and _same_rest(s, i + 1, t, i + 1):
            return ("replace", i, t[i])
    elif len(s) + 1 == len(t):
        if _same_rest(s, i, t, i + 1):
            return ("insert", i, t[i])
    elif len(s) == len(t) + 1:
        if _same_rest(s, i + 1, t, i):
            return ("delete", i, "")
    return None


def within_k_edits(s: str, t: str, k: int) -> bool:
    """Return True when at most k edits turn s into t.

    Raise ValueError unless k is an int of at least 0.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be an int of at least 0")
    if len(s) > len(t):
        s, t = t, s
    m, n = len(s), len(t)
    if n - m > k:
        return False  # k edits change the length by at most k
    if k >= n:
        return True  # replace m characters and insert the other n - m
    # row[d] is the distance from s[:i] to t[:i + d - k], capped at k + 1.
    over = k + 1
    width = 2 * k + 1
    row = [d - k if d >= k else over for d in range(width)]
    for i in range(1, m + 1):
        current = [over] * width
        for d in range(width):
            j = i + d - k
            if j == 0:
                current[d] = i  # delete all i characters
            elif 0 < j <= n:
                best = row[d] + (s[i - 1] != t[j - 1])
                if d + 1 < width:
                    best = min(best, row[d + 1] + 1)  # delete s[i - 1]
                if d > 0:
                    best = min(best, current[d - 1] + 1)  # insert t[j - 1]
                current[d] = min(best, over)
        if min(current) == over:
            return False  # later rows cannot hold smaller values
        row = current
    return row[n - m + k] <= k


def one_edit_apart_streams(first: Iterable[str], second: Iterable[str]) -> bool:
    """Return True when the two streams are exactly one edit apart.

    Each stream gives one character at a time and is read only once.
    """
    end = object()  # marks a stream that has no more characters
    a, b = iter(first), iter(second)
    x, y = next(a, end), next(b, end)
    while x is not end and x == y:
        x, y = next(a, end), next(b, end)
    if x is end and y is end:
        return False  # the streams are equal

    # x and y are the first pair that differs. Three explanations are possible:
    # x was replaced by y, x is one extra character, or y is one extra character.
    replaced = deleted = inserted = True
    while True:
        old_x, old_y = x, y
        x, y = next(a, end), next(b, end)
        replaced = replaced and x == y
        deleted = deleted and x == old_y
        inserted = inserted and old_x == y
        if not (replaced or deleted or inserted):
            return False
        if x is end and y is end:
            return True
