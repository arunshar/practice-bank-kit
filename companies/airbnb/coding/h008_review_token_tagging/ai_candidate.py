"""Tag known tokens inside a review.

The review and the tokens are normalized in the same way: each character is
case-folded and each whitespace run becomes one space. Matching runs on the
normalized text, and an index map turns every match back into a slice of the
original review, so casing and spacing are preserved in the output.

- tag_review: trie scan, longest token at the leftmost position.
- tag_review_whole_words: the same scan, restricted to whole-word matches.
- tag_review_many_tokens: Aho-Corasick, linear in the review and the tokens.
"""

from __future__ import annotations

import string
from collections import deque
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional

_WORD_CHARS = frozenset(string.ascii_letters + string.digits + "_")


@dataclass
class _TrieNode:
    children: dict[str, "_TrieNode"] = field(default_factory=dict)
    label: Optional[str] = None


@dataclass(frozen=True)
class _Span:
    """A match over the normalized review, with an exclusive end."""

    start: int
    end: int
    label: str


def _fold_char(ch: str) -> str:
    """Case-fold one character without ever changing its length."""
    for candidate in (ch.casefold(), ch.lower()):
        if len(candidate) == 1:
            return candidate
    return ch


def _normalize(text: str) -> tuple[str, list[int]]:
    """Return the normalized text and the original index of each character."""
    chars: list[str] = []
    origin: list[int] = []
    in_space = False
    for index, ch in enumerate(text):
        if ch.isspace():
            if in_space:
                continue
            in_space = True
            chars.append(" ")
        else:
            in_space = False
            chars.append(_fold_char(ch))
        origin.append(index)
    return "".join(chars), origin


def _normalize_tokens(tokens: Mapping[str, str]) -> dict[str, str]:
    """Validate the token map and return normalized token -> label."""
    result: dict[str, str] = {}
    for token, label in tokens.items():
        if not isinstance(token, str) or not isinstance(label, str):
            raise ValueError("tokens and labels must be strings")
        if not label:
            raise ValueError(f"empty label for token {token!r}")
        key = _normalize(token)[0].strip(" ")
        if not key:
            raise ValueError("tokens must contain a non-whitespace character")
        if key in result and result[key] != label:
            raise ValueError(f"conflicting labels for token {token!r}")
        result[key] = label
    return result


def _build_trie(tokens: Mapping[str, str]) -> _TrieNode:
    root = _TrieNode()
    for token, label in tokens.items():
        node = root
        for ch in token:
            if ch not in node.children:
                node.children[ch] = _TrieNode()
            node = node.children[ch]
        node.label = label
    return root


def _longest_match(text: str, start: int, root: _TrieNode) -> Optional[_Span]:
    """Return the longest token that begins at `start`, if there is one."""
    best: Optional[_Span] = None
    node = root
    for index in range(start, len(text)):
        next_node = node.children.get(text[index])
        if next_node is None:
            break
        node = next_node
        if node.label is not None:
            best = _Span(start, index + 1, node.label)
    return best


def _splits_word(text: str, cut: int) -> bool:
    """Return True when position `cut` falls between two word characters."""
    if cut <= 0 or cut >= len(text):
        return False
    return text[cut - 1] in _WORD_CHARS and text[cut] in _WORD_CHARS


def _render(review: str, origin: list[int], spans: Iterable[_Span]) -> str:
    """Wrap each span of the original review as [label]{text}."""
    parts: list[str] = []
    cursor = 0
    for span in spans:
        left = origin[span.start]
        right = origin[span.end - 1] + 1
        parts.append(review[cursor:left])
        parts.append("[" + span.label + "]{" + review[left:right] + "}")
        cursor = right
    parts.append(review[cursor:])
    return "".join(parts)


def tag_review(review: str, tokens: Mapping[str, str]) -> str:
    """Return the review with each token occurrence written as [label]{text}."""
    root = _build_trie(_normalize_tokens(tokens))
    text, origin = _normalize(review)
    spans: list[_Span] = []
    index = 0
    while index < len(text):
        span = _longest_match(text, index, root)
        if span is None:
            index += 1
        else:
            spans.append(span)
            index = span.end
    return _render(review, origin, spans)


def tag_review_whole_words(review: str, tokens: Mapping[str, str]) -> str:
    """Return the tagged review, accepting only matches on word boundaries."""
    root = _build_trie(_normalize_tokens(tokens))
    text, origin = _normalize(review)
    spans: list[_Span] = []
    index = 0
    while index < len(text):
        span = None
        if not _splits_word(text, index):
            span = _longest_match(text, index, root)
        if span is None or _splits_word(text, span.end):
            index += 1
        else:
            spans.append(span)
            index = span.end
    return _render(review, origin, spans)


def tag_review_many_tokens(review: str, tokens: Mapping[str, str]) -> str:
    """Return the same result as tag_review in O(review + tokens) time.

    The automaton is built from the reversed tokens and reads the review from
    right to left, so a token that ends in the automaton starts in the review.
    """
    normalized = _normalize_tokens(tokens)
    text, origin = _normalize(review)

    children: list[dict[str, int]] = [{}]
    output: list[Optional[tuple[int, str]]] = [None]
    for token, label in normalized.items():
        state = 0
        for ch in reversed(token):
            if ch not in children[state]:
                children[state][ch] = len(children)
                children.append({})
                output.append(None)
            state = children[state][ch]
        output[state] = (len(token), label)

    fail = [0] * len(children)
    queue = deque(children[0].values())
    while queue:
        state = queue.popleft()
        for ch, child in children[state].items():
            fallback = fail[state]
            while fallback and ch not in children[fallback]:
                fallback = fail[fallback]
            fail[child] = children[fallback].get(ch, 0)
            queue.append(child)

    token_at: list[Optional[tuple[int, str]]] = [None] * len(text)
    state = 0
    for index in range(len(text) - 1, -1, -1):
        ch = text[index]
        while state and ch not in children[state]:
            state = fail[state]
        state = children[state].get(ch, 0)
        token_at[index] = output[state]

    spans: list[_Span] = []
    index = 0
    while index < len(text):
        found = token_at[index]
        if found is None:
            index += 1
        else:
            length, label = found
            spans.append(_Span(index, index + length, label))
            index += length
    return _render(review, origin, spans)
