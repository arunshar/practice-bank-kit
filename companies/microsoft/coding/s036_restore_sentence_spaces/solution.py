"""Put the spaces back into a text, using only words from a dictionary."""

from __future__ import annotations

import math
from typing import Iterable, List, Mapping, Optional


def _useful_ends(text: str, words: Iterable[str]) -> List[List[int]]:
    """For each start i, list every end e where text[i:e] is a word and text[e:]
    can be finished. The ends rise, so shorter words come first."""
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    vocabulary = set(words)
    if "" in vocabulary:
        raise ValueError("words must not contain an empty string")
    if " " in text or any(" " in word for word in vocabulary):
        raise ValueError("text and words must not contain spaces")
    lengths = sorted({len(word) for word in vocabulary})

    n = len(text)
    ends: List[List[int]] = [[] for _ in range(n)]
    can_finish = [False] * n + [True]  # Nothing is left to do at position n.
    for start in range(n - 1, -1, -1):
        for length in lengths:
            end = start + length
            if end > n:
                break  # Every later length is longer still.
            # The cheap flag comes first, so most slices are never built.
            if can_finish[end] and text[start:end] in vocabulary:
                ends[start].append(end)
        can_finish[start] = bool(ends[start])
    return ends


def _follow(text: str, next_end: List[int]) -> str:
    """Join the words found by jumping from 0 through next_end."""
    pieces: List[str] = []
    start = 0
    while start < len(text):
        pieces.append(text[start:next_end[start]])
        start = next_end[start]
    return " ".join(pieces)


def restore_sentence(text: str, words: Iterable[str]) -> Optional[str]:
    """Return text with single spaces added so that every piece is in words.

    Return None if that cannot be done. A word may be used any number of times.
    When several sentences exist, return the one whose first word is shortest,
    then whose second word is shortest, and so on. Empty text returns "".
    Raise ValueError if words is a single string or contains an empty string,
    or if text or any word contains a space.
    """
    ends = _useful_ends(text, words)
    if text and not ends[0]:
        return None
    # A position without an end is never visited, so 0 is only a filler there.
    return _follow(text, [choices[0] if choices else 0 for choices in ends])


def all_sentences(text: str, words: Iterable[str]) -> List[str]:
    """Return every valid sentence, or an empty list if there is none.

    Order the sentences by the length of the first word, then of the second
    word, and so on, shorter first. Each sentence appears once, even if words
    has duplicates. Empty text returns [""].
    Raise ValueError in the same cases as restore_sentence.
    """
    ends = _useful_ends(text, words)
    n = len(text)
    if n == 0:
        return [""]
    results: List[str] = []
    pieces: List[str] = []
    # Each stack entry walks over the choices for one word. An explicit stack
    # keeps long texts away from Python's recursion limit.
    stack = [(0, iter(ends[0]))]
    while stack:
        start, choices = stack[-1]
        end = next(choices, None)
        if end is None:
            stack.pop()
            if pieces:
                pieces.pop()  # Undo the word that led to this entry.
        elif end == n:
            results.append(" ".join(pieces + [text[start:end]]))
        else:
            pieces.append(text[start:end])
            stack.append((end, iter(ends[end])))
    return results


def count_sentences(text: str, words: Iterable[str]) -> int:
    """Return the number of different valid sentences. Empty text returns 1.

    Raise ValueError in the same cases as restore_sentence.
    """
    ends = _useful_ends(text, words)
    n = len(text)
    ways = [0] * n + [1]
    for start in range(n - 1, -1, -1):
        ways[start] = sum(ways[end] for end in ends[start])
    return ways[0]


def best_sentence(text: str, word_scores: Mapping[str, float]) -> Optional[str]:
    """Return the valid sentence with the largest total score, or None.

    The keys of word_scores are the allowed words. A word that is used twice
    adds its score twice. On equal totals, return the sentence whose first word
    is shortest, then whose second word is shortest, and so on. Empty text
    returns "". Raise ValueError in the same cases as restore_sentence, or if a
    score is infinite or not a number.
    """
    # Only NaN differs from itself. These tests also work for huge integers.
    if any(s != s or s in (math.inf, -math.inf) for s in word_scores.values()):
        raise ValueError("every score must be a finite number")
    ends = _useful_ends(text, word_scores.keys())
    n = len(text)
    if text and not ends[0]:
        return None
    # best[i] is the largest total for text[i:]. The integer 0 keeps integer
    # scores exact, while 0.0 would round totals above 2**53.
    best = [0] * (n + 1)
    next_end = [0] * n
    for start in range(n - 1, -1, -1):
        found = False
        for end in ends[start]:
            total = word_scores[text[start:end]] + best[end]
            # A strict comparison keeps the shorter word on equal totals.
            if not found or total > best[start]:
                found, best[start], next_end[start] = True, total, end
    return _follow(text, next_end)
