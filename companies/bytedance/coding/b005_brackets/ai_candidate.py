"""Bracket validation with a stack, plus variants and follow-ups.

Every function scans the text from left to right and is iterative, so the
nesting depth is limited only by memory.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Optional

PAIRS: dict[str, str] = {"(": ")", "[": "]", "{": "}"}
CLOSERS: frozenset[str] = frozenset(PAIRS.values())


def is_valid(text: str) -> bool:
    """Return True if every bracket in text is matched and correctly nested.

    Any character that is not a bracket makes the string invalid.
    Time O(n), space O(n).
    """
    if len(text) % 2 == 1:
        return False
    stack: list[str] = []
    for ch in text:
        if ch in PAIRS:
            stack.append(PAIRS[ch])
        elif not stack or stack.pop() != ch:
            return False
    return not stack


def is_valid_round_only(text: str) -> bool:
    """Validate a string of round brackets with a single counter, in O(1) space."""
    balance = 0
    for ch in text:
        if ch == "(":
            balance += 1
        elif ch == ")":
            balance -= 1
        else:
            return False
        if balance < 0:
            return False
    return balance == 0


def is_valid_ignoring_text(text: str) -> bool:
    """Validate the brackets in text and skip every other character."""
    stack: list[str] = []
    for ch in text:
        if ch in PAIRS:
            stack.append(PAIRS[ch])
        elif ch in CLOSERS:
            if not stack or stack.pop() != ch:
                return False
    return not stack


def is_valid_with_pairs(text: str, pairs: Mapping[str, str]) -> bool:
    """Validate text against a custom table of opening to closing characters.

    Raises ValueError if a table entry is not a single character, or if a
    character appears more than once in the table.
    """
    if len(text) % 2 == 1:
        return False

    symbols = [*pairs.keys(), *pairs.values()]
    for symbol in symbols:
        if not isinstance(symbol, str) or len(symbol) != 1:
            raise ValueError(f"expected a single character, got {symbol!r}")
    if len(set(symbols)) != len(symbols):
        raise ValueError("a character may appear only once in the table")

    stack: list[str] = []
    for ch in text:
        if ch in pairs:
            stack.append(pairs[ch])
        elif not stack or stack.pop() != ch:
            return False
    return not stack


def first_error(text: str) -> Optional[tuple[int, str]]:
    """Return None if text is valid, otherwise (index, kind) of the first error.

    The kind is "not_a_bracket", "unmatched_closer", "wrong_type" or
    "unclosed_opener".
    """
    stack: list[tuple[int, str]] = []  # (index of the opener, closer it needs)
    for i, ch in enumerate(text):
        if ch in PAIRS:
            stack.append((i, PAIRS[ch]))
            continue
        if ch not in CLOSERS:
            return i, "not_a_bracket"
        if not stack:
            return i, "unmatched_closer"
        _, needed = stack.pop()
        if needed != ch:
            return i, "wrong_type"
    if stack:
        index, _ = stack[-1]
        return index, "unclosed_opener"
    return None


def is_valid_stream(chunks: Iterable[str]) -> bool:
    """Validate text that arrives in chunks, without joining the chunks.

    The stack is kept between chunks, so a pair may span a chunk boundary.
    Reading stops at the first error.
    """
    stack: list[str] = []
    for chunk in chunks:
        if not chunk:
            break
        for ch in chunk:
            if ch in PAIRS:
                stack.append(PAIRS[ch])
            elif not stack or stack.pop() != ch:
                return False
    return not stack


def is_valid_constant_space(text: str) -> bool:
    """Validate all three bracket types with O(1) extra space and O(n^2) time.

    For each closer, walk left to the opener at the same depth and compare types.
    """
    balance = 0
    for i, ch in enumerate(text):
        if ch in PAIRS:
            balance += 1
            continue
        if ch not in CLOSERS or balance == 0:
            return False
        balance -= 1

        partner = i - 1
        nested = 0
        while nested > 0 or text[partner] in CLOSERS:
            nested += 1 if text[partner] in CLOSERS else -1
            partner -= 1
        if PAIRS[text[partner]] != ch:
            return False
    return balance == 0
