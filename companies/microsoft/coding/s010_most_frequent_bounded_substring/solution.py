"""s010: highest occurrence count of a substring under length and character limits.

All functions are iterative, so the input length is not bounded by the recursion limit.
"""
from __future__ import annotations

from collections.abc import Iterator


def _check_limits(min_length: int, max_length: int, unique_limit: int) -> None:
    if min_length < 1:
        raise ValueError("min_length must be at least 1")
    if max_length < min_length:
        raise ValueError("max_length must be at least min_length")
    if unique_limit < 0:
        raise ValueError("the limit on different characters must not be negative")


def _window_unique_counts(s: str, length: int) -> Iterator[tuple[int, int]]:
    """Yield (start, number of different characters) for every window of this length."""
    counts: dict[str, int] = {}
    for end, ch in enumerate(s):
        counts[ch] = counts.get(ch, 0) + 1
        start = end - length + 1
        if start < 0:
            continue  # the first window is not complete yet
        yield start, len(counts)
        # Remove the leftmost character. Deleting zero entries keeps len(counts) exact.
        leaving = s[start]
        counts[leaving] -= 1
        if counts[leaving] == 0:
            del counts[leaving]


def _count_windows(s: str, length: int, max_unique: int) -> dict[str, int]:
    """Map each qualifying window of one fixed length to its number of occurrences.

    The keys are in the order of their first occurrence, because dicts keep that order.
    """
    seen: dict[str, int] = {}
    for start, unique in _window_unique_counts(s, length):
        if unique <= max_unique:
            piece = s[start : start + length]
            seen[piece] = seen.get(piece, 0) + 1
    return seen


def max_occurrences(s: str, min_length: int, max_length: int, max_unique: int) -> int:
    """Return the highest number of occurrences of any qualifying substring of s.

    A substring qualifies when its length is in [min_length, max_length] and it has at
    most max_unique different characters. Occurrences may overlap. Return 0 when nothing
    qualifies. Raise ValueError unless 1 <= min_length <= max_length and max_unique >= 0.
    """
    _check_limits(min_length, max_length, max_unique)
    # A longer qualifying piece has a qualifying prefix of min_length characters that
    # occurs at least as often. The shortest length is therefore enough.
    return max(_count_windows(s, min_length, max_unique).values(), default=0)


def max_freq(s: str, max_letters: int, min_size: int, max_size: int) -> int:
    """Return the same value as max_occurrences, with the public names and order."""
    return max_occurrences(s, min_size, max_size, max_letters)


def most_frequent_substring(
    s: str, min_length: int, max_length: int, max_unique: int
) -> tuple[str, int]:
    """Return (piece, count) for a qualifying substring with the highest count.

    The shortest piece wins a tie, and then the one whose first occurrence is leftmost.
    Return ("", 0) when nothing qualifies. Raise ValueError as max_occurrences does.
    """
    _check_limits(min_length, max_length, max_unique)
    seen = _count_windows(s, min_length, max_unique)
    if not seen:
        return "", 0
    piece = max(seen, key=seen.__getitem__)  # max keeps the first of equal entries
    return piece, seen[piece]


def longest_most_frequent_substring(
    s: str, min_length: int, max_length: int, max_unique: int
) -> str:
    """Return the longest qualifying substring among those with the highest count.

    If a tie remains, the piece whose first occurrence is leftmost wins. Return "" when
    nothing qualifies. Raise ValueError as max_occurrences does.
    """
    best_piece, best_count = most_frequent_substring(s, min_length, max_length, max_unique)
    if best_count == 0:
        return ""
    # The best count per length never rises as the length grows, so the lengths that
    # still reach best_count form a prefix of the range. Binary search finds its end.
    low, high = min_length, min(max_length, len(s))
    while low < high:
        middle = (low + high + 1) // 2
        seen = _count_windows(s, middle, max_unique)
        if max(seen.values(), default=0) == best_count:
            best_piece = max(seen, key=seen.__getitem__)
            low = middle
        else:
            high = middle - 1
    return best_piece


def max_disjoint_occurrences(
    s: str, min_length: int, max_length: int, max_unique: int
) -> int:
    """Return the highest number of pairwise disjoint occurrences of a qualifying substring.

    Two occurrences are disjoint when they share no index, so they may touch. Return 0
    when nothing qualifies. Raise ValueError as max_occurrences does.
    """
    _check_limits(min_length, max_length, max_unique)
    counts: dict[str, int] = {}
    free_from: dict[str, int] = {}  # piece -> first index after its last counted copy
    for start, unique in _window_unique_counts(s, min_length):
        if unique > max_unique:
            continue
        piece = s[start : start + min_length]
        if start >= free_from.get(piece, 0):
            counts[piece] = counts.get(piece, 0) + 1
            free_from[piece] = start + min_length
    return max(counts.values(), default=0)


def max_occurrences_exact_unique(
    s: str, min_length: int, max_length: int, exact_unique: int
) -> int:
    """Return the highest count of a substring with exactly exact_unique different characters.

    The length must be in [min_length, max_length]. Occurrences may overlap. Return 0 when
    nothing qualifies. Raise ValueError unless 1 <= min_length <= max_length and
    exact_unique >= 0.
    """
    _check_limits(min_length, max_length, exact_unique)
    best = 0
    # A prefix can have fewer different characters, so every length must be checked.
    # A piece shorter than exact_unique can never qualify.
    for length in range(max(min_length, exact_unique), min(max_length, len(s)) + 1):
        seen: dict[str, int] = {}  # a new map for each length
        for start, unique in _window_unique_counts(s, length):
            if unique == exact_unique:
                piece = s[start : start + length]
                seen[piece] = seen.get(piece, 0) + 1
        best = max(best, max(seen.values(), default=0))
    return best


def max_occurrences_large_lengths(
    s: str, min_length: int, max_length: int, max_unique: int
) -> int:
    """Return the same value as max_occurrences when min_length may be close to len(s).

    Raise ValueError as max_occurrences does.
    """
    _check_limits(min_length, max_length, max_unique)
    n = len(s)
    if min_length > n:
        return 0
    # names[i] is an integer label of s[i : i + size]. Equal labels mean equal pieces.
    # A piece of the next size is a pair of labels, and the map compares pairs exactly.
    labels: dict[object, int] = {}
    names = [labels.setdefault(ch, len(labels)) for ch in s]
    size = 1
    while size < min_length:
        # Two blocks of `size` cover the next block. They overlap in the last round.
        next_size = min(2 * size, min_length)
        shift = next_size - size
        pairs: dict[tuple[int, int], int] = {}
        names = [
            pairs.setdefault((names[i], names[i + shift]), len(pairs))
            for i in range(n - next_size + 1)
        ]
        size = next_size
    counts: dict[int, int] = {}
    for start, unique in _window_unique_counts(s, min_length):
        if unique <= max_unique:
            counts[names[start]] = counts.get(names[start], 0) + 1
    return max(counts.values(), default=0)
