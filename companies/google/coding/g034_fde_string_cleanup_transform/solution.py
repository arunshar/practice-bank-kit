"""g034: FDE string cleanup and transformation round.

Every function builds its output in a list and joins once at the end,
so each runs in linear time in Python.
"""

from __future__ import annotations

import unicodedata
from typing import Callable, Dict, Iterable, List, Optional


def _is_control(c: str) -> bool:
    """Return True for a non-whitespace control character (category Cc)."""
    return not c.isspace() and unicodedata.category(c) == "Cc"


# ---------------------------------------------------------------------------
# Base task: normalize a raw text field in one pass.
# ---------------------------------------------------------------------------
def normalize(s: str) -> str:
    """Drop control chars, collapse whitespace runs to one space, trim, lower-case."""
    out: List[str] = []
    pending_space = False  # True when we saw whitespace after real output
    for c in s:
        if c.isspace():
            # Only remember the gap if something was already emitted,
            # which trims leading whitespace for free.
            if out:
                pending_space = True
        elif _is_control(c):
            continue  # vanishes without creating a gap
        else:
            if pending_space:
                out.append(" ")
                pending_space = False
            out.append(c.lower())
    # A pending space at the end is trailing whitespace, so drop it.
    return "".join(out)


# ---------------------------------------------------------------------------
# Variant A: backspace markers.
# ---------------------------------------------------------------------------
def apply_backspaces(s: str, marker: str = "#") -> str:
    """Each marker deletes the closest kept character to its left."""
    if len(marker) != 1:
        raise ValueError("marker must be a single character")
    stack: List[str] = []
    for c in s:
        if c == marker:
            if stack:
                stack.pop()
        else:
            stack.append(c)
    return "".join(stack)


# ---------------------------------------------------------------------------
# Variant B: remove blocks of k equal adjacent characters, repeatedly.
# ---------------------------------------------------------------------------
def remove_k_adjacent(s: str, k: int) -> str:
    """Stack of [char, run_length]. A run that reaches k is popped at once."""
    if k < 2:
        raise ValueError("k must be at least 2")
    stack: List[List[object]] = []
    for c in s:
        if stack and stack[-1][0] == c:
            stack[-1][1] = int(stack[-1][1]) + 1  # type: ignore[index]
            if stack[-1][1] == k:
                stack.pop()
        else:
            stack.append([c, 1])
    return "".join(str(ch) * int(n) for ch, n in stack)  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Variant C: leftmost, longest-match dictionary replacement with a trie.
# ---------------------------------------------------------------------------
_END = object()  # sentinel key that marks a complete pattern in the trie


def _build_trie(table: Dict[str, str]) -> dict:
    root: dict = {}
    for key, value in table.items():
        if not key:
            raise ValueError("replacement keys must be non-empty")
        node = root
        for ch in key:
            node = node.setdefault(ch, {})
        node[_END] = value
    return root


class Replacer:
    """Reusable replacer. Build the trie once, then call replace() many times."""

    def __init__(self, table: Dict[str, str]) -> None:
        self._root = _build_trie(table)

    def replace(self, text: str) -> str:
        out: List[str] = []
        i, n = 0, len(text)
        root = self._root
        while i < n:
            node = root
            j = i
            best_len = 0
            best_val: Optional[str] = None
            # Walk the trie as far as the text allows and remember the
            # longest complete key seen along the way.
            while j < n and text[j] in node:
                node = node[text[j]]
                j += 1
                if _END in node:
                    best_len = j - i
                    best_val = node[_END]
            if best_val is not None:
                out.append(best_val)
                i += best_len
            else:
                out.append(text[i])
                i += 1
        return "".join(out)


def replace_longest(text: str, table: Dict[str, str]) -> str:
    """One-shot helper around Replacer."""
    return Replacer(table).replace(text)


# ---------------------------------------------------------------------------
# Variant D: identifier case conversion.
# ---------------------------------------------------------------------------
def split_words(s: str) -> List[str]:
    """Split a header into words using the rules in question.md."""
    words: List[str] = []
    cur: List[str] = []
    n = len(s)
    for i, c in enumerate(s):
        if not c.isalnum():
            if cur:
                words.append("".join(cur))
                cur = []
            continue
        if cur:
            p = cur[-1]
            nxt = s[i + 1] if i + 1 < n else ""
            boundary = (
                # fooBar, v2Beta: lower or digit, then upper
                ((p.islower() or p.isdigit()) and c.isupper())
                # HTTPServer: last capital of a run starts the next word
                or (p.isupper() and c.isupper() and nxt.islower())
            )
            if boundary:
                words.append("".join(cur))
                cur = []
        cur.append(c)
    if cur:
        words.append("".join(cur))
    return words


def to_snake_case(s: str) -> str:
    return "_".join(w.lower() for w in split_words(s))


def to_camel_case(s: str) -> str:
    words = [w.lower() for w in split_words(s)]
    if not words:
        return ""
    return words[0] + "".join(w[:1].upper() + w[1:] for w in words[1:])


# ---------------------------------------------------------------------------
# Variant E: streaming normalizer with the same output as normalize().
# ---------------------------------------------------------------------------
class StreamingNormalizer:
    """Feed chunks of any size. The joined output equals normalize(full_text)."""

    def __init__(self) -> None:
        self._started = False  # emitted at least one real character
        self._pending_space = False  # a gap waits for the next real character

    def feed(self, chunk: str) -> str:
        out: List[str] = []
        for c in chunk:
            if c.isspace():
                if self._started:
                    self._pending_space = True
            elif _is_control(c):
                continue
            else:
                if self._pending_space:
                    out.append(" ")
                    self._pending_space = False
                out.append(c.lower())
                self._started = True
        return "".join(out)

    def finish(self) -> str:
        # Any pending space is trailing whitespace, so nothing is emitted.
        self._pending_space = False
        return ""


def normalize_stream(chunks: Iterable[str]) -> str:
    sn = StreamingNormalizer()
    parts = [sn.feed(ch) for ch in chunks]
    parts.append(sn.finish())
    return "".join(parts)


# ---------------------------------------------------------------------------
# Follow-up 6: a small composable pipeline.
# ---------------------------------------------------------------------------
Step = Callable[[str], str]


def run_pipeline(s: str, steps: Iterable[Step]) -> str:
    """Apply steps left to right. Order matters, so the caller fixes it."""
    for step in steps:
        s = step(s)
    return s
