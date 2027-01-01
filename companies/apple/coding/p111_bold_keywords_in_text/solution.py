"""p111: put bold tags around every keyword in a string."""

from __future__ import annotations

from collections import deque
from html import escape
from typing import Callable, Sequence

OPEN_TAG = "<b>"
CLOSE_TAG = "</b>"

# A range is (start, end), and end is one past the last index.
_Range = tuple[int, int]


def _checked_words(words: Sequence[str]) -> list[str]:
    """Return the distinct words in order, or raise ValueError."""
    if not isinstance(words, (list, tuple)):
        raise ValueError("words must be a list or a tuple of strings")
    for word in words:  # check first, because a list inside cannot be hashed
        if not isinstance(word, str) or not word:
            raise ValueError("every word must be a non-empty string")
    return list(dict.fromkeys(words))


def _scan(text: str, words: Sequence[str], join_touching: bool) -> list[_Range]:
    """Collect the longest match at each start, and merge while scanning."""
    distinct = _checked_words(words)
    ranges: list[_Range] = []
    for start in range(len(text)):
        # Shorter matches at this start lie inside the longest one.
        longest = max(
            (len(word) for word in distinct if text.startswith(word, start)),
            default=0,
        )
        if longest == 0:
            continue
        end = start + longest
        if ranges:
            last_start, last_end = ranges[-1]
            # Starts only grow, so only the last range can meet this match.
            if start < last_end or (join_touching and start == last_end):
                ranges[-1] = (last_start, max(last_end, end))
                continue
        ranges.append((start, end))
    return ranges


def _render(
    text: str,
    ranges: Sequence[_Range],
    show: Callable[[str], str] = lambda piece: piece,
) -> str:
    """Copy the text and wrap each range. Ranges are sorted and disjoint."""
    pieces: list[str] = []
    copied = 0
    for start, end in ranges:
        pieces.append(show(text[copied:start]))
        pieces.append(OPEN_TAG + show(text[start:end]) + CLOSE_TAG)
        copied = end
    pieces.append(show(text[copied:]))
    return "".join(pieces)


def add_bold_tags(text: str, words: Sequence[str]) -> str:
    """Return the text with each bold part inside one pair of tags."""
    return _render(text, bold_ranges(text, words))


def bold_ranges(text: str, words: Sequence[str]) -> list[tuple[int, int]]:
    """Return the bold parts as sorted (start, end) pairs, end not included."""
    return _scan(text, words, join_touching=True)


def add_bold_tags_many_words(text: str, words: Sequence[str]) -> str:
    """Return the same string as add_bold_tags, for a much larger input."""
    # Aho-Corasick. Each state stands for one prefix of some word.
    children: list[dict[str, int]] = [{}]
    longest = [0]  # Length of the longest word that ends at this state.
    for word in _checked_words(words):
        state = 0
        for ch in word:
            if ch not in children[state]:
                children[state][ch] = len(children)
                children.append({})
                longest.append(0)
            state = children[state][ch]
        longest[state] = len(word)

    # fail[s] is the state of the longest proper suffix that is also a prefix.
    # Breadth-first order finishes shorter prefixes before longer ones.
    fail = [0] * len(children)
    queue = deque(children[0].values())
    while queue:
        state = queue.popleft()
        if longest[state] == 0:
            longest[state] = longest[fail[state]]
        for ch, child in children[state].items():
            back = fail[state]
            while back and ch not in children[back]:
                back = fail[back]
            fail[child] = children[back].get(ch, 0)
            queue.append(child)

    ranges: list[_Range] = []
    state = 0
    for pos, ch in enumerate(text):
        while state and ch not in children[state]:
            state = fail[state]
        state = children[state].get(ch, 0)
        if longest[state] == 0:
            continue
        end = pos + 1
        start = end - longest[state]
        # Ends only grow, but a long match can reach back over many ranges.
        while ranges and ranges[-1][1] >= start:
            start = min(start, ranges.pop()[0])
        ranges.append((start, end))
    return _render(text, ranges)


def _fold(ch: str) -> str:
    """Fold the case of one character, and never change the length."""
    for folded in (ch.casefold(), ch.lower()):
        if len(folded) == 1:
            return folded
    return ch


def _fold_all(value: str) -> str:
    return "".join(map(_fold, value))


def add_bold_tags_ignore_case(text: str, words: Sequence[str]) -> str:
    """Return the tagged text when upper and lower case count as equal."""
    folded_words = [_fold_all(word) for word in _checked_words(words)]
    # Folding keeps every index, so the ranges also fit the original text.
    return _render(text, bold_ranges(_fold_all(text), folded_words))


def add_bold_tags_split_touching(text: str, words: Sequence[str]) -> str:
    """Return the tagged text when parts that only touch stay separate."""
    return _render(text, _scan(text, words, join_touching=False))


def add_bold_tags_html(text: str, words: Sequence[str]) -> str:
    """Return tagged HTML in which the text itself holds no live markup."""
    # Match first and escape last, so no word can match inside "&amp;".
    return _render(text, bold_ranges(text, words), show=escape)
