"""Regular expression matching with dot and star, plus three practice variants.

All four functions accept empty strings and long inputs.
"""
from __future__ import annotations

# Approach: fill a table over (characters of text used, elements of pattern used).
# The three table functions keep only two rows. No function recurses.


def is_full_match(text: str, pattern: str) -> bool:
    """Return True when the pattern describes the whole text, where "." and "*" are special.

    Raises ValueError when a "*" has no element directly before it.
    """
    elements = _parse(pattern, "*")

    # row[j] is True when the first j elements can produce the characters read so far.
    # The first row is for the empty text, so only starred elements can be skipped.
    row = [True]
    for _, mark in elements:
        row.append(row[-1] and mark == "*")

    for char in text:
        # No text that has at least one character comes from zero elements.
        new_row = [False]
        for j, (symbol, mark) in enumerate(elements, start=1):
            fits = symbol == "." or symbol == char
            if mark == "*":
                # Use zero copies of the element, or let one more copy take this character.
                new_row.append(new_row[j - 1] or (fits and row[j]))
            else:
                new_row.append(fits and row[j - 1])
        row = new_row
    return row[-1]


def is_full_match_extended(text: str, pattern: str) -> bool:
    """Variant 1: Return True when the pattern describes the whole text, where "+" and "?" are special too.

    Raises ValueError when "*", "+" or "?" has no element directly before it.
    """
    elements = _parse(pattern, "*+?")
    row = _first_row(elements)
    for char in text:
        row = _next_row(row, elements, char, may_start_here=False)
    return row[-1]


def contains_match(text: str, pattern: str) -> bool:
    """Variant 2: Return True when the pattern describes at least one contiguous piece of the text.

    The empty piece counts. The special characters are "." and "*", as in the base problem.
    Raises ValueError when a "*" has no element directly before it.
    """
    elements = _parse(pattern, "*")
    row = _first_row(elements)
    if row[-1]:
        return True  # The pattern accepts the empty piece, which every text contains.
    for char in text:
        # A piece may start at any position, so zero elements used is a valid state in every row.
        row = _next_row(row, elements, char, may_start_here=True)
        if row[-1]:
            return True  # A piece ends here, and the rest of the text does not matter.
    return False


def is_glob_match(text: str, pattern: str) -> bool:
    """Variant 3: Return True when a file-name style pattern describes the whole text.

    "?" stands for exactly one character, and "*" stands for any run of characters, even an empty one.
    """
    i = j = 0
    star = -1        # Position of the latest "*" seen in the pattern.
    star_end = 0     # The latest "*" currently covers the text up to this position.
    while i < len(text):
        # Test for "*" first, because the text itself may contain a "*" character.
        if j < len(pattern) and pattern[j] == "*":
            star, star_end = j, i
            j += 1
        elif j < len(pattern) and pattern[j] in ("?", text[i]):
            i += 1
            j += 1
        elif star != -1:
            # Mismatch: let the latest "*" cover one more character and retry after it.
            star_end += 1
            i, j = star_end, star + 1
        else:
            return False
    # The text is used up, so only "*" may remain.
    return all(symbol == "*" for symbol in pattern[j:])


def _parse(pattern: str, marks: str) -> list[tuple[str, str]]:
    """Split a pattern into (symbol, mark) pairs, where mark is "" for exactly one copy."""
    elements: list[tuple[str, str]] = []
    i = 0
    while i < len(pattern):
        symbol = pattern[i]
        if symbol in marks:
            raise ValueError(f"{symbol!r} at index {i} has no element before it")
        i += 1
        mark = ""
        if i < len(pattern) and pattern[i] in marks:
            mark = pattern[i]
            i += 1
        elements.append((symbol, mark))
    return elements


def _first_row(elements: list[tuple[str, str]]) -> list[bool]:
    """Row for the empty text: an element can be skipped when its mark allows zero copies."""
    row = [True]
    for _, mark in elements:
        row.append(row[-1] and mark in ("*", "?"))
    return row


def _next_row(row: list[bool], elements: list[tuple[str, str]], char: str,
              may_start_here: bool) -> list[bool]:
    """Extend the row by one character of text."""
    new_row = [may_start_here]
    for j, (symbol, mark) in enumerate(elements, start=1):
        fits = symbol == "." or symbol == char
        first_copy = fits and row[j - 1]
        another_copy = fits and mark in ("*", "+") and row[j]
        zero_copies = mark in ("*", "?") and new_row[j - 1]
        new_row.append(first_copy or another_copy or zero_copies)
    return new_row
