"""f055: valid parentheses.

is_valid answers the base problem. The other functions answer the variants and
the follow-ups in question.md.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Optional

# Every function below is iterative, so deep nesting cannot hit Python's recursion
# limit. The base answer makes one pass with a stack: O(n) time and O(n) space.

# Each opening bracket maps to the closing bracket that it needs.
PAIRS: dict[str, str] = {"(": ")", "[": "]", "{": "}"}
CLOSERS: frozenset[str] = frozenset(PAIRS.values())


def is_valid(text: str) -> bool:
    """Return True when every bracket is closed by the right type in the right order.

    A character that is not a bracket makes the string invalid.
    """
    expected: list[str] = []  # closing brackets still needed, innermost last
    for ch in text:
        if ch in PAIRS:
            expected.append(PAIRS[ch])
        elif not expected or expected.pop() != ch:
            # Nothing is open, the type is wrong, or ch is not a bracket.
            return False
    return not expected


def is_valid_round_only(text: str) -> bool:
    """Variant 1: return True when text is valid and holds only ( and ).

    Any other character, including a square or curly bracket, gives False.
    """
    depth = 0  # with one bracket type, the stack height is enough
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:  # this bracket closes nothing, and later text cannot fix it
                return False
        else:
            return False
    return depth == 0


def is_valid_ignoring_text(text: str) -> bool:
    """Variant 2: return True when the brackets in text are valid.

    Every character that is not a bracket is skipped.
    """
    expected: list[str] = []
    for ch in text:
        if ch in PAIRS:
            expected.append(PAIRS[ch])
        elif ch in CLOSERS and (not expected or expected.pop() != ch):
            return False
    return not expected


def is_valid_with_pairs(text: str, pairs: Mapping[str, str]) -> bool:
    """Variant 3: return True when text is valid for the bracket types in pairs.

    pairs maps each opening character to its closing character. Raise ValueError
    when an entry is not one character or when a character appears twice.
    """
    seen: set[str] = set()
    for opener, closer in pairs.items():
        for ch in (opener, closer):
            if not isinstance(ch, str) or len(ch) != 1:
                raise ValueError(f"each bracket must be one character, got {ch!r}")
            if ch in seen:
                raise ValueError(f"the character {ch!r} appears twice in the table")
            seen.add(ch)

    expected: list[str] = []
    for ch in text:
        if ch in pairs:
            expected.append(pairs[ch])
        elif not expected or expected.pop() != ch:
            return False
    return not expected


def first_error(text: str) -> Optional[tuple[int, str]]:
    """Follow-up 1: return None for a valid string, or (index, kind) of the first error.

    When the scan finishes with open brackets, report the leftmost open one.
    """
    open_indices: list[int] = []  # positions of open brackets, innermost last
    for i, ch in enumerate(text):
        if ch in PAIRS:
            open_indices.append(i)
        elif ch not in CLOSERS:
            return i, "not_a_bracket"
        elif not open_indices:
            return i, "unmatched_closer"
        elif PAIRS[text[open_indices.pop()]] != ch:
            return i, "wrong_type"
    if open_indices:
        return open_indices[0], "unclosed_opener"
    return None


def is_valid_stream(chunks: Iterable[str]) -> bool:
    """Follow-up 2: return True when the chunks, joined in order, form a valid string.

    A pair can span two chunks. No chunk is read after the first error.
    """
    expected: list[str] = []  # kept across chunks, so memory is one chunk plus the depth
    for chunk in chunks:
        for ch in chunk:
            if ch in PAIRS:
                expected.append(PAIRS[ch])
            elif not expected or expected.pop() != ch:
                return False
    return not expected


def is_valid_low_memory(text: str) -> bool:
    """Follow-up 3: return the same result as is_valid.

    Beyond the input, the memory may hold only a few integers.
    """
    # For each closing bracket, walk left and count depth without looking at types.
    # The walk stops at the partner, and only then does the type matter. This costs
    # O(n^2) time in the worst case.
    open_count = 0
    for i, ch in enumerate(text):
        if ch in PAIRS:
            open_count += 1
            continue
        if ch not in CLOSERS or open_count == 0:
            return False
        open_count -= 1
        # open_count was positive, so a partner exists and the walk ends at j >= 0.
        depth = 1
        j = i
        while depth > 0:
            j -= 1
            depth += -1 if text[j] in PAIRS else 1
        if PAIRS[text[j]] != ch:
            return False
    return open_count == 0
