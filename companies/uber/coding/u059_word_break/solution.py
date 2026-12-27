"""Split a string into reusable dictionary words."""

from __future__ import annotations

from typing import Iterable, List, Optional, Set, Tuple


def _prepare(words: Iterable[str]) -> Tuple[Set[str], List[int]]:
    """Return the distinct words and their distinct lengths in rising order."""
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    vocabulary = set(words)
    if "" in vocabulary:
        raise ValueError("words must not contain an empty string")
    return vocabulary, sorted({len(word) for word in vocabulary})


def _useful_ends(s: str, words: Iterable[str]) -> List[List[int]]:
    """For each start i, list every end e where s[i:e] is a word and s[e:] can
    be finished. The ends rise, so shorter pieces come first."""
    vocabulary, lengths = _prepare(words)
    n = len(s)
    ends: List[List[int]] = [[] for _ in range(n)]
    can_finish = [False] * n + [True]  # Nothing is left to do at position n.
    for start in range(n - 1, -1, -1):
        for length in lengths:
            end = start + length
            if end > n:
                break  # Every later length is longer still.
            if can_finish[end] and s[start:end] in vocabulary:
                ends[start].append(end)
        can_finish[start] = bool(ends[start])
    return ends


def can_segment(s: str, words: Iterable[str]) -> bool:
    """Return True if s is a concatenation of one or more words, else False.

    A word may be used any number of times. An empty s returns False.
    Raise ValueError if words is a single string or contains an empty string.
    """
    vocabulary, lengths = _prepare(words)
    n = len(s)
    if n == 0:
        return False
    # reachable[e] is True when the prefix s[:e] splits into words.
    reachable = [True] + [False] * n
    for end in range(1, n + 1):
        for length in lengths:
            start = end - length
            if start < 0:
                break
            if reachable[start] and s[start:end] in vocabulary:
                reachable[end] = True
                break  # One way to reach this prefix is enough.
    return reachable[n]


def can_segment_second_way(s: str, words: Iterable[str]) -> bool:
    """Return the same answer as can_segment, found by a different method.

    An empty s returns False.
    Raise ValueError if words is a single string or contains an empty string.
    """
    vocabulary, lengths = _prepare(words)
    n = len(s)
    if n == 0:
        return False
    # Top-down search over start positions. Each start is expanded only once,
    # and the explicit stack replaces recursion.
    seen = {0}
    stack = [0]
    while stack:
        start = stack.pop()
        for length in lengths:
            end = start + length
            if end > n:
                break  # Every later length is longer still.
            if end in seen or s[start:end] not in vocabulary:
                continue
            if end == n:
                return True
            seen.add(end)
            stack.append(end)
    return False


def one_segmentation(s: str, words: Iterable[str]) -> Optional[List[str]]:
    """Return one valid split of s as a list of pieces, or None if none exists.

    When several splits exist, return the one whose first piece is shortest,
    then whose second piece is shortest, and so on. An empty s returns None.
    Raise ValueError if words is a single string or contains an empty string.
    """
    ends = _useful_ends(s, words)
    if not s or not ends[0]:
        return None
    pieces: List[str] = []
    start = 0
    while start < len(s):
        end = ends[start][0]  # It exists, because every kept end can finish.
        pieces.append(s[start:end])
        start = end
    return pieces


def all_segmentations(s: str, words: Iterable[str]) -> List[List[str]]:
    """Return every valid split of s, each as a list of pieces.

    Order the splits by the length of the first piece, then of the second
    piece, and so on, shorter first. Each split appears once, even if words
    has duplicates. An empty s returns an empty list.
    Raise ValueError if words is a single string or contains an empty string.
    """
    ends = _useful_ends(s, words)
    n = len(s)
    if n == 0:
        return []
    results: List[List[str]] = []
    pieces: List[str] = []
    # Each stack entry walks over the choices for one piece. An explicit stack
    # keeps long inputs away from Python's recursion limit.
    stack = [(0, iter(ends[0]))]
    while stack:
        start, choices = stack[-1]
        end = next(choices, None)
        if end is None:
            stack.pop()
            if pieces:
                pieces.pop()  # Undo the piece that led to this entry.
        elif end == n:
            results.append(pieces + [s[start:end]])
        else:
            pieces.append(s[start:end])
            stack.append((end, iter(ends[end])))
    return results


def count_segmentations(s: str, words: Iterable[str]) -> int:
    """Return the number of different valid splits of s.

    Two splits differ when their cut positions differ. An empty s returns 0.
    Raise ValueError if words is a single string or contains an empty string.
    """
    ends = _useful_ends(s, words)
    n = len(s)
    if n == 0:
        return 0
    ways = [0] * n + [1]
    for start in range(n - 1, -1, -1):
        ways[start] = sum(ways[end] for end in ends[start])
    return ways[0]
