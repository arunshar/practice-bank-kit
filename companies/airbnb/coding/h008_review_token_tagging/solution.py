"""h008: Tag tokens inside a review text."""

from __future__ import annotations

from collections import deque
from typing import Callable, Mapping, Optional

# A match is (start, end, label). The positions index the cleaned review.
_Match = tuple[int, int, str]


def _fold(ch: str) -> str:
    """Fold the case of one character, and never change the length.

    Folding a whole string can change its length ("ß".casefold() is "ss").
    That would break the link between folded and original positions.
    """
    folded = ch.casefold()
    if len(folded) == 1:
        return folded
    lowered = ch.lower()
    return lowered if len(lowered) == 1 else ch


def _clean_text(text: str) -> tuple[list[str], list[int]]:
    """Fold case and turn each whitespace run into one space.

    Cleaned character k came from the original text at starts[k].
    """
    chars: list[str] = []
    starts: list[int] = []
    for i, ch in enumerate(text):
        if ch.isspace():
            if chars and chars[-1] == " ":
                continue  # The run already has its one space.
            chars.append(" ")
        else:
            chars.append(_fold(ch))
        starts.append(i)
    return chars, starts


def _clean_tokens(tokens: Mapping[str, str]) -> dict[str, str]:
    """Validate the map and return cleaned token -> label."""
    cleaned: dict[str, str] = {}
    for token, label in tokens.items():
        if not isinstance(token, str) or not isinstance(label, str):
            raise ValueError("tokens and labels must be strings")
        if not label:
            raise ValueError(f"token {token!r} has an empty label")
        key = "".join(_clean_text(token)[0]).strip(" ")
        if not key:
            raise ValueError("a token must hold a visible character")
        if cleaned.setdefault(key, label) != label:
            raise ValueError(f"token {token!r} has two different labels")
    return cleaned


class _Node:
    """One trie node. `label` is set when a token ends here."""

    __slots__ = ("children", "label")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.label: Optional[str] = None


def _build_trie(cleaned: Mapping[str, str]) -> _Node:
    root = _Node()
    for token, label in cleaned.items():
        node = root
        for ch in token:
            node = node.children.setdefault(ch, _Node())
        node.label = label
    return root


def _longest_from(
    chars: list[str], start: int, root: _Node, may_end: Callable[[int], bool]
) -> Optional[_Match]:
    """Longest token that starts at `start` and ends where may_end allows."""
    best: Optional[_Match] = None
    node = root
    for pos in range(start, len(chars)):
        child = node.children.get(chars[pos])
        if child is None:
            break
        node = child
        if node.label is not None and may_end(pos + 1):
            best = (start, pos + 1, node.label)  # Later means longer.
    return best


def _wrap(review: str, starts: list[int], matches: list[_Match]) -> str:
    """Copy the review and wrap each match. Matches are sorted and disjoint."""
    pieces: list[str] = []
    copied = 0
    for start, end, label in matches:
        # A cleaned token never ends in whitespace, so its last character is
        # one original character and the slice ends right after it.
        left, right = starts[start], starts[end - 1] + 1
        pieces.append(review[copied:left])
        pieces.append(f"[{label}]{{{review[left:right]}}}")
        copied = right
    pieces.append(review[copied:])
    return "".join(pieces)


def _tag_with_trie(
    review: str, tokens: Mapping[str, str], whole_words: bool
) -> str:
    root = _build_trie(_clean_tokens(tokens))
    chars, starts = _clean_text(review)

    def is_edge(cut: int) -> bool:
        """True when a cut before position `cut` does not split a word."""
        if not whole_words or cut == 0 or cut == len(chars):
            return True
        return not (_is_word_char(chars[cut - 1]) and _is_word_char(chars[cut]))

    matches: list[_Match] = []
    pos = 0
    while pos < len(chars):
        match = _longest_from(chars, pos, root, is_edge) if is_edge(pos) else None
        if match is None:
            pos += 1
        else:
            matches.append(match)
            pos = match[1]  # Matches never overlap, so jump past this one.
    return _wrap(review, starts, matches)


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "_"


def tag_review(review: str, tokens: Mapping[str, str]) -> str:
    """Return the review with each chosen token occurrence as [label]{text}."""
    return _tag_with_trie(review, tokens, whole_words=False)


def tag_review_whole_words(review: str, tokens: Mapping[str, str]) -> str:
    """Return the tagged review, with no match that cuts a word in two."""
    return _tag_with_trie(review, tokens, whole_words=True)


def tag_review_many_tokens(review: str, tokens: Mapping[str, str]) -> str:
    """Return the same string as tag_review, for a very large token map."""
    cleaned = _clean_tokens(tokens)
    chars, starts = _clean_text(review)

    # Aho-Corasick over the REVERSED tokens. Reading the review from right to
    # left, "longest token ending here" becomes "longest token starting here".
    goto: list[dict[str, int]] = [{}]
    longest: list[Optional[tuple[int, str]]] = [None]  # (length, label)
    for token, label in cleaned.items():
        state = 0
        for ch in reversed(token):
            if ch not in goto[state]:
                goto[state][ch] = len(goto)
                goto.append({})
                longest.append(None)
            state = goto[state][ch]
        longest[state] = (len(token), label)

    # Breadth-first, so the shorter suffix state is finished before it is used.
    fail = [0] * len(goto)
    queue = deque(goto[0].values())
    while queue:
        state = queue.popleft()
        if longest[state] is None:
            # A state's own token is longer than any token on its fail chain.
            longest[state] = longest[fail[state]]
        for ch, child in goto[state].items():
            back = fail[state]
            while back and ch not in goto[back]:
                back = fail[back]
            # `state` is not the root here, so this suffix is always shorter.
            fail[child] = goto[back].get(ch, 0)
            queue.append(child)

    best_at: list[Optional[tuple[int, str]]] = [None] * len(chars)
    state = 0
    for pos in range(len(chars) - 1, -1, -1):
        ch = chars[pos]
        while state and ch not in goto[state]:
            state = fail[state]
        state = goto[state].get(ch, 0)
        best_at[pos] = longest[state]

    # The same left-to-right choice as tag_review, now with O(1) lookups.
    matches: list[_Match] = []
    pos = 0
    while pos < len(chars):
        best = best_at[pos]
        if best is None:
            pos += 1
        else:
            length, label = best
            matches.append((pos, pos + length, label))
            pos += length
    return _wrap(review, starts, matches)
