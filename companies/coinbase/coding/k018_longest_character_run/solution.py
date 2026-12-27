"""k018: Longest run of one character."""

from __future__ import annotations

from typing import Dict, Iterable, Tuple


def _check_text(value: object, what: str) -> None:
    """Reject anything that is not a string."""
    if not isinstance(value, str):
        raise ValueError(f"{what} must be a string, got {type(value).__name__}")


def longest_run_character(s: str) -> str:
    """Return the character that forms the longest run in s.

    When several runs share the greatest length, return the character of the
    rightmost one. Return "" for an empty string. Raise ValueError when s is
    not a string.
    """
    _check_text(s, "s")
    best_char = ""
    best = 0
    current = 0  # length of the run that ends at the current character
    previous = None  # equals no character, so the first one starts a run
    for char in s:
        current = current + 1 if char == previous else 1
        previous = char
        # ">=" lets a later run of equal length replace an earlier one.
        if current >= best:
            best, best_char = current, char
    return best_char


def longest_run_span(s: str) -> Tuple[int, int]:
    """Return (start, end) for the longest run s[start:end] in s.

    The end is not included. Among runs of the greatest length, return the one
    with the largest start. Return (0, 0) for an empty string. Raise
    ValueError when s is not a string.
    """
    _check_text(s, "s")
    best_start = best_end = 0
    start = 0  # start of the run that holds the current character
    for i, char in enumerate(s):
        if char != s[start]:
            start = i
        if i + 1 - start >= best_end - best_start:
            best_start, best_end = start, i + 1
    return best_start, best_end


def longest_run_per_character(s: str) -> Dict[str, int]:
    """Return a dictionary from each character in s to the length of the
    longest run of that character.

    Return an empty dictionary for an empty string. Raise ValueError when s is
    not a string.
    """
    _check_text(s, "s")
    best: Dict[str, int] = {}
    current = 0
    previous = None
    for char in s:
        current = current + 1 if char == previous else 1
        previous = char
        best[char] = max(best.get(char, 0), current)
    return best


def longest_circular_run(s: str) -> int:
    """Return the length of the longest run in s when the last character is
    also a neighbor of the first one.

    No position counts twice, so the result is at most len(s). Return 0 for an
    empty string. Raise ValueError when s is not a string.
    """
    start, end = longest_run_span(s)  # this call also checks the input
    best = end - start
    n = len(s)
    if best == n:
        return n  # the string is empty or holds one repeated character
    if s[0] != s[-1]:
        return best
    # At least two different characters exist, so both loops stop, and the
    # first run and the last run do not overlap.
    head = 1
    while s[head] == s[0]:
        head += 1
    tail = 1
    while s[n - 1 - tail] == s[-1]:
        tail += 1
    return max(best, head + tail)


def longest_run_in_pieces(pieces: Iterable[str]) -> Tuple[str, int]:
    """Return (character, length) for the longest run in the text formed by
    joining the pieces in order.

    When several runs share the greatest length, return the rightmost one. An
    empty piece adds nothing. Return ("", 0) when there is no text. Raise
    ValueError when pieces cannot be iterated or when a piece is not a string.
    """
    try:
        iterator = iter(pieces)
    except TypeError:
        raise ValueError("pieces must be an iterable of strings") from None
    best_char = ""
    best = 0
    current = 0
    previous = None
    # These variables live outside the loop over pieces, so a run continues
    # across a boundary.
    for piece in iterator:
        _check_text(piece, "every piece")
        for char in piece:
            current = current + 1 if char == previous else 1
            previous = char
            if current >= best:
                best, best_char = current, char
    return best_char, best
