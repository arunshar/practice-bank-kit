"""h035: Document redaction with a replacement dictionary."""

from __future__ import annotations

import unicodedata
from collections import deque
from typing import Mapping, Optional


def _check(document: str, replacements: Mapping[str, str]) -> None:
    """Raise ValueError for input that breaks the contract."""
    if not isinstance(document, str):
        raise ValueError("the document must be a string")
    for key, value in replacements.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("keys and replacements must be strings")
        if not key:
            raise ValueError("a key must not be empty")


def _fold(ch: str) -> str:
    """Remove the case of one character without changing the length.

    Folding a whole string can change its length ("ß".casefold() is "ss"),
    and then positions would no longer line up with the document.
    """
    folded = ch.casefold()
    if len(folded) == 1:
        return folded
    lowered = ch.lower()
    return lowered if len(lowered) == 1 else ch


def _is_word_char(ch: str) -> bool:
    # A combining mark, such as a separate accent, belongs to the letter before it.
    return ch.isalnum() or ch == "_" or unicodedata.category(ch).startswith("M")


def _build_trie(
    table: Mapping[str, str],
) -> tuple[list[dict[str, int]], list[Optional[str]]]:
    """Return (children, value). Node 0 is the root.

    value[node] is the replacement when a key ends at the node, else None.
    An empty replacement is a real value, so test it with `is None`.
    """
    children: list[dict[str, int]] = [{}]
    value: list[Optional[str]] = [None]
    for key, replacement in table.items():
        node = 0
        for ch in key:
            if ch not in children[node]:
                children[node][ch] = len(children)
                children.append({})
                value.append(None)
            node = children[node][ch]
        value[node] = replacement
    return children, value


def redact(document: str, replacements: Mapping[str, str]) -> str:
    """Return the document with every chosen key occurrence replaced.

    The earliest match wins, then the longest key. Inserted text is not
    searched. Raise ValueError for an empty key or a non-string input.
    """
    return redact_with_options(document, replacements)


def redact_with_options(
    document: str,
    replacements: Mapping[str, str],
    whole_words: bool = False,
    ignore_case: bool = False,
) -> str:
    """Return the redacted document under the chosen matching rules.

    whole_words refuses a match that cuts a word in two. ignore_case lets
    letters match in any case, and raises ValueError when two keys that
    differ only in case have different replacements.
    """
    _check(document, replacements)
    text = document
    table = dict(replacements)
    if ignore_case:
        text = "".join(map(_fold, document))  # Same length as the document.
        table = {}
        for key, replacement in replacements.items():
            folded = "".join(map(_fold, key))
            if table.setdefault(folded, replacement) != replacement:
                raise ValueError(f"key {key!r} has two different replacements")

    children, value = _build_trie(table)
    n = len(document)

    def may_cut(pos: int) -> bool:
        """True when a match may start or end just before position pos."""
        if not whole_words or pos == 0 or pos == n:
            return True
        return not (
            _is_word_char(document[pos - 1]) and _is_word_char(document[pos])
        )

    pieces: list[str] = []
    pos = 0
    while pos < n:
        best_end = pos  # Stays at pos when nothing matches here.
        best_value = ""
        if may_cut(pos):
            node = 0
            for i in range(pos, n):
                child = children[node].get(text[i])
                if child is None:
                    break
                node = child
                found = value[node]
                if found is not None and may_cut(i + 1):
                    best_end, best_value = i + 1, found  # Later is longer.
        if best_end == pos:
            pieces.append(document[pos])
            pos += 1
        else:
            pieces.append(best_value)
            pos = best_end  # Jump past the key. Never look at best_value.
    return "".join(pieces)


def redact_in_sequence(document: str, replacements: Mapping[str, str]) -> str:
    """Return the result of applying the keys one by one, in dictionary order.

    Each key is applied to the output of the step before, so inserted text
    can be replaced again. Raise ValueError as redact does.
    """
    _check(document, replacements)
    for key, replacement in replacements.items():
        document = document.replace(key, replacement)
    return document


def redact_many_keys(document: str, replacements: Mapping[str, str]) -> str:
    """Return the same string as redact, for a very large dictionary."""
    _check(document, replacements)

    # Aho-Corasick over the REVERSED keys. Reading the document from right to
    # left turns "longest key ending here" into "longest key starting here".
    children, value = _build_trie(
        {key[::-1]: replacement for key, replacement in replacements.items()}
    )
    longest: list[Optional[tuple[int, str]]] = [None] * len(children)
    fail = [0] * len(children)

    # Breadth-first with depths, so a shorter state is finished first.
    queue = deque((child, 1) for child in children[0].values())
    while queue:
        state, depth = queue.popleft()
        own = value[state]
        # A state's own key is longer than any key on its fail chain.
        longest[state] = longest[fail[state]] if own is None else (depth, own)
        for ch, child in children[state].items():
            back = fail[state]
            while back and ch not in children[back]:
                back = fail[back]
            fail[child] = children[back].get(ch, 0)
            queue.append((child, depth + 1))

    best_at: list[Optional[tuple[int, str]]] = [None] * len(document)
    state = 0
    for pos in range(len(document) - 1, -1, -1):
        ch = document[pos]
        while state and ch not in children[state]:
            state = fail[state]
        state = children[state].get(ch, 0)
        best_at[pos] = longest[state]

    # The same left-to-right choice as redact, now with one lookup each.
    pieces: list[str] = []
    pos = 0
    while pos < len(document):
        best = best_at[pos]
        if best is None:
            pieces.append(document[pos])
            pos += 1
        else:
            length, replacement = best
            pieces.append(replacement)
            pos += length
    return "".join(pieces)
