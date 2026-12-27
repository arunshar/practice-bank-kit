"""Pattern matching with dot and star, plus three variants.

The regex functions run a dynamic program over (characters used, pattern elements used) and
keep one row at a time, so they take O(n * m) time and O(m) extra space. The file-name matcher
is greedy and uses constant extra space. Nothing recurses, so long inputs are safe.
"""
from __future__ import annotations

Element = tuple[str, str]  # (symbol, mark), where mark is "" for exactly one copy

_PARSED: dict[str, list[Element]] = {}


def is_full_match(text: str, pattern: str) -> bool:
    """Return True when the pattern describes the whole text, with "." and "*" special.

    Raises ValueError when a "*" has no element directly before it.
    """
    return _matches_whole(text, _parse(pattern, "*"))


def is_full_match_extended(text: str, pattern: str) -> bool:
    """Return True when the pattern describes the whole text, with ".", "*", "+" and "?" special.

    Raises ValueError when "*", "+" or "?" has no element directly before it.
    """
    return _matches_whole(text, _parse(pattern, "*+?"))


def contains_match(text: str, pattern: str) -> bool:
    """Return True when the pattern describes at least one contiguous piece of the text.

    The empty piece counts. Raises ValueError when a "*" has no element directly before it.
    """
    elements = _parse(pattern, "*")
    first = _initial_row(elements)
    if first[-1]:
        return True
    for start in range(len(text)):
        row = first
        for i in range(start, len(text)):
            row = _advance(row, elements, text[i])
            if row[-1]:
                return True
            if not any(row):
                break
    return False


def is_glob_match(text: str, pattern: str) -> bool:
    """Return True when a file-name pattern describes the whole text.

    "?" stands for exactly one character and "*" stands for any run of characters.
    """
    i = j = 0
    star = -1
    resume = 0
    while i < len(text):
        if j < len(pattern) and pattern[j] in ("?", text[i]):
            i += 1
            j += 1
        elif j < len(pattern) and pattern[j] == "*":
            star = j
            resume = i
            j += 1
        elif star != -1:
            resume += 1
            i = resume
            j = star + 1
        else:
            return False
    while j < len(pattern) and pattern[j] == "*":
        j += 1
    return j == len(pattern)


def _parse(pattern: str, marks: str) -> list[Element]:
    """Split a pattern into elements, and reuse the result when a pattern is seen again."""
    if pattern in _PARSED:
        return _PARSED[pattern]
    elements: list[Element] = []
    i = 0
    while i < len(pattern):
        symbol = pattern[i]
        if symbol in marks:
            raise ValueError(f"{symbol!r} at index {i} has nothing to repeat")
        mark = pattern[i + 1] if i + 1 < len(pattern) and pattern[i + 1] in marks else ""
        elements.append((symbol, mark))
        i += 1 + len(mark)
    _PARSED[pattern] = elements
    return elements


def _matches_whole(text: str, elements: list[Element]) -> bool:
    """Run the table over the whole text and read the last cell."""
    row = _initial_row(elements)
    for char in text:
        row = _advance(row, elements, char)
    return row[-1]


def _initial_row(elements: list[Element]) -> list[bool]:
    """Row for the empty text: only elements that allow zero copies can be passed."""
    row = [True]
    for _, mark in elements:
        row.append(row[-1] and mark in ("*", "?"))
    return row


def _advance(row: list[bool], elements: list[Element], char: str) -> list[bool]:
    """Return the next row after reading one more character of the text."""
    new_row = [False]
    for j, (symbol, mark) in enumerate(elements, start=1):
        fits = symbol in (".", char)
        reachable = fits and row[j - 1]
        if mark in ("*", "+"):
            reachable = reachable or (fits and row[j])
        if mark in ("*", "?"):
            reachable = reachable or new_row[j - 1]
        new_row.append(reachable)
    return new_row
