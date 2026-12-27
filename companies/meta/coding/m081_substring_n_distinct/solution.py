"""Reference solution for m081: longest substring with exactly n distinct characters."""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, Iterable, Iterator, List, Optional, Tuple


def _check_n(n: int) -> None:
    """Raise ValueError unless n is a plain int that is zero or more."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError("n must be an integer")
    if n < 0:
        raise ValueError("n must be zero or more")


def _check_text(text: str) -> None:
    """Raise ValueError unless text is a string."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")


def _widest_windows(text: str, n: int) -> Iterator[Tuple[int, int, int]]:
    """Yield (left, end, distinct) for each end from 1 to len(text).

    text[left:end] is the longest substring that stops at end and has at most
    n distinct characters. It is empty when n is 0.
    """
    counts: Dict[str, int] = {}
    left = 0
    for right, char in enumerate(text):
        counts[char] = counts.get(char, 0) + 1
        while len(counts) > n:
            dropped = text[left]
            counts[dropped] -= 1
            # Remove zero counts, so len(counts) is the number of distinct characters.
            if counts[dropped] == 0:
                del counts[dropped]
            left += 1
        yield left, right + 1, len(counts)


def longest_substring_exactly(text: str, n: int) -> Optional[str]:
    """Return the longest substring of text with exactly n distinct characters.

    Return the one that starts first on a tie, and None when there is none.
    For n = 0 return the empty string.
    Raise ValueError when text is not a string or n is not an integer >= 0.
    """
    _check_text(text)
    _check_n(n)
    if n == 0:
        return ""
    best: Optional[Tuple[int, int]] = None
    for left, end, distinct in _widest_windows(text, n):
        if distinct != n:
            continue
        # The strict comparison keeps the earliest substring on a tie.
        if best is None or end - left > best[1] - best[0]:
            best = (left, end)
    return None if best is None else text[best[0]:best[1]]


def longest_substring_at_most(text: str, n: int) -> str:
    """Return the longest substring of text with n or fewer distinct characters.

    Return the one that starts first on a tie. The result may be empty.
    Raise ValueError when text is not a string or n is not an integer >= 0.
    """
    _check_text(text)
    _check_n(n)
    best_left, best_end = 0, 0
    for left, end, _ in _widest_windows(text, n):
        if end - left > best_end - best_left:
            best_left, best_end = left, end
    return text[best_left:best_end]


def all_longest_starts(text: str, n: int) -> List[int]:
    """Return the start index of every longest substring with exactly n distinct characters.

    The indices are in increasing order. Return an empty list when there is none.
    For n = 0 return every position from 0 to len(text).
    Raise ValueError when text is not a string or n is not an integer >= 0.
    """
    _check_text(text)
    _check_n(n)
    if n == 0:
        return list(range(len(text) + 1))
    best_length = 0
    starts: List[int] = []
    for left, end, distinct in _widest_windows(text, n):
        if distinct != n:
            continue
        length = end - left
        if length > best_length:
            best_length = length
            starts = [left]
        elif length == best_length:
            starts.append(left)
    return starts


def count_substrings_exactly(text: str, n: int) -> int:
    """Return how many non-empty substrings of text have exactly n distinct characters.

    Substrings at different positions count separately. For n = 0 return 0.
    Raise ValueError when text is not a string or n is not an integer >= 0.
    """
    _check_text(text)
    _check_n(n)
    if n == 0:
        return 0

    def count_at_most(limit: int) -> int:
        # Every start from left to end - 1 gives a valid substring that stops at end.
        return sum(end - left for left, end, _ in _widest_windows(text, limit))

    return count_at_most(n) - count_at_most(n - 1)


def longest_length_from_stream(chars: Iterable[str], n: int) -> Optional[int]:
    """Return the length of the longest substring with exactly n distinct characters.

    chars yields the text one character at a time and is read only once.
    Return None when there is no such substring. For n = 0 return 0.
    Raise ValueError when n is not an integer >= 0, or when an item is not a
    string of length 1.
    """
    _check_n(n)
    # last_seen maps each character in the window to its latest position.
    # The least recently seen character is first.
    last_seen: "OrderedDict[str, int]" = OrderedDict()
    left = 0
    best: Optional[int] = 0 if n == 0 else None
    for position, char in enumerate(chars):
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("each stream item must be one character")
        last_seen[char] = position
        last_seen.move_to_end(char)
        if len(last_seen) > n:
            # Dropping this character costs the fewest positions.
            _, dropped_position = last_seen.popitem(last=False)
            left = dropped_position + 1
        if len(last_seen) == n:
            length = position - left + 1
            if best is None or length > best:
                best = length
    return best
