"""s010: highest occurrence count of a substring under length and character limits.

Every function slides a window of fixed length over the string. A map of character counts
gives the number of different characters in the window at each step.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterator


def _validate(min_length: int, max_length: int, unique_limit: int) -> None:
    if min_length < 1:
        raise ValueError("min_length must be at least 1")
    if max_length < min_length:
        raise ValueError("max_length must be at least min_length")
    if unique_limit < 0:
        raise ValueError("the limit on different characters must not be negative")


def _windows(s: str, length: int) -> Iterator[tuple[int, int]]:
    """Yield (start, number of different characters) for each window of this length."""
    if length > len(s):
        return
    inside = Counter(s[:length])
    yield 0, len(inside)
    for start in range(1, len(s) - length + 1):
        leaving, entering = s[start - 1], s[start + length - 1]
        inside[leaving] -= 1
        if inside[leaving] == 0:
            del inside[leaving]
        inside[entering] += 1
        yield start, len(inside)


def _count_pieces(s: str, length: int, max_unique: int) -> dict[str, int]:
    """Map each qualifying piece of this length to its count, in order of first occurrence."""
    counts: dict[str, int] = {}
    for start, unique in _windows(s, length):
        if unique <= max_unique:
            piece = s[start : start + length]
            counts[piece] = counts.get(piece, 0) + 1
    return counts


def max_occurrences(s: str, min_length: int, max_length: int, max_unique: int) -> int:
    """Return the highest number of occurrences of any qualifying substring of s.

    Any longer qualifying piece has a qualifying prefix of min_length characters that occurs
    at least as often, so only pieces of length min_length are counted.
    """
    _validate(min_length, max_length, max_unique)
    return max(_count_pieces(s, min_length, max_unique).values(), default=0)


def max_freq(s: str, max_letters: int, min_size: int, max_size: int) -> int:
    """Solve the same task with the public parameter names and order."""
    return max_occurrences(s, min_size, max_size, max_letters)


def most_frequent_substring(
    s: str, min_length: int, max_length: int, max_unique: int
) -> tuple[str, int]:
    """Return (piece, count) for the most frequent piece, or ("", 0) when none qualifies.

    Ties go to the shortest piece, and then to the leftmost first occurrence.
    """
    _validate(min_length, max_length, max_unique)
    counts = _count_pieces(s, min_length, max_unique)
    if not counts:
        return "", 0
    piece = max(counts, key=counts.__getitem__)
    return piece, counts[piece]


def longest_most_frequent_substring(
    s: str, min_length: int, max_length: int, max_unique: int
) -> str:
    """Return the longest piece that reaches the highest count, or "" when none qualifies.

    The best count never rises as the length grows, so binary search finds the last length
    that still reaches it. Ties go to the leftmost first occurrence.
    """
    best_piece, best_count = most_frequent_substring(s, min_length, max_length, max_unique)
    if best_count == 0:
        return ""
    low, high = min_length, min(max_length, len(s))
    while low < high:
        middle = (low + high + 1) // 2
        counts = _count_pieces(s, middle, max_unique)
        piece = max(counts, key=counts.__getitem__, default="")
        if counts.get(piece, 0) == best_count:
            best_piece = piece
            low = middle
        else:
            high = middle - 1
    return best_piece


def max_disjoint_occurrences(
    s: str, min_length: int, max_length: int, max_unique: int
) -> int:
    """Return the highest number of occurrences of one piece that share no index.

    For each piece, the scan greedily takes the earliest occurrence that does not overlap
    the last one it took.
    """
    _validate(min_length, max_length, max_unique)
    counts: dict[str, int] = {}
    last_end: dict[str, int] = {}
    for start, unique in _windows(s, min_length):
        if unique > max_unique:
            continue
        piece = s[start : start + min_length]
        if piece not in last_end or start > last_end[piece]:
            counts[piece] = counts.get(piece, 0) + 1
            last_end[piece] = start + min_length
    return max(counts.values(), default=0)


def max_occurrences_exact_unique(
    s: str, min_length: int, max_length: int, exact_unique: int
) -> int:
    """Return the highest count of a piece with exactly exact_unique different characters.

    A piece needs at least exact_unique characters, so the shortest useful length is the
    larger of min_length and exact_unique. Shorter pieces occur most often, so that length
    gives the answer.
    """
    _validate(min_length, max_length, exact_unique)
    length = max(min_length, exact_unique)
    if length > max_length:
        return 0
    counts: dict[str, int] = {}
    for start, unique in _windows(s, length):
        if unique == exact_unique:
            piece = s[start : start + length]
            counts[piece] = counts.get(piece, 0) + 1
    return max(counts.values(), default=0)


def max_occurrences_large_lengths(
    s: str, min_length: int, max_length: int, max_unique: int
) -> int:
    """Return the same value as max_occurrences when min_length may be close to len(s).

    One pass over the windows of length min_length is enough. The character counts are
    updated in place, and the best count is kept as the scan runs.
    """
    _validate(min_length, max_length, max_unique)
    counts: dict[str, int] = {}
    best = 0
    for start, unique in _windows(s, min_length):
        if unique > max_unique:
            continue
        window = s[start : start + min_length]
        counts[window] = counts.get(window, 0) + 1
        best = max(best, counts[window])
    return best
