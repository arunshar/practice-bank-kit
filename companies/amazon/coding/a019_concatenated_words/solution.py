"""a019: Concatenated words that return the actual splits.

Rules shared by every function (see Assumptions in question.md):
  * A split has at least two parts, and joining its parts gives the word.
  * Empty strings are ignored, and matching is exact.
  * Splits are ordered by the length of the first part, then the second, etc.
  * Results follow the first appearance of each word in the input.
"""

from __future__ import annotations

from collections import Counter
from typing import Iterable, Iterator, Optional


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------
def _clean(words: Iterable[str]) -> list[str]:
    """Return the non-empty words in order, or raise ValueError."""
    if isinstance(words, str):
        raise ValueError("expected a list of words, got a single string")
    result = []
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        if word:
            result.append(word)
    return result


def _check_max_parts(max_parts: Optional[int]) -> None:
    if max_parts is None:
        return
    if isinstance(max_parts, bool) or not isinstance(max_parts, int) or max_parts < 2:
        raise ValueError("max_parts must be None or an integer of 2 or more")


# --------------------------------------------------------------------------
# Trie over the allowed parts
# --------------------------------------------------------------------------
class _Node:
    __slots__ = ("children", "is_word")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.is_word = False


def _build_trie(parts: Iterable[str]) -> _Node:
    root = _Node()
    for part in parts:
        node = root
        for char in part:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _Node()
            node = child
        node.is_word = True
    return root


# --------------------------------------------------------------------------
# Plan: which cuts can still reach the end of the word
# --------------------------------------------------------------------------
def _plan(word: str, root: _Node) -> tuple[list[list[int]], list[Optional[int]]]:
    """Return (cuts, fewest) for one non-empty word.

    cuts[i] lists, in increasing order, every j where word[i:j] is a part and
    word[j:] can be finished. fewest[i] is the smallest number of parts that
    covers word[i:], or None when no parts cover it.
    """
    n = len(word)
    cuts: list[list[int]] = [[] for _ in range(n + 1)]
    fewest: list[Optional[int]] = [None] * (n + 1)
    fewest[n] = 0  # nothing is left to cover
    for start in range(n - 1, -1, -1):
        node = root
        best: Optional[int] = None
        for index in range(start, n):
            child = node.children.get(word[index])
            if child is None:
                break  # no part continues with this prefix
            node = child
            end = index + 1
            rest = fewest[end]
            if not node.is_word or rest is None:
                continue
            if start == 0 and end == n:
                continue  # the whole word alone is not a combination
            cuts[start].append(end)
            if best is None or rest + 1 < best:
                best = rest + 1
        fewest[start] = best
    return cuts, fewest


def _walk(
    word: str,
    cuts: list[list[int]],
    fewest: list[Optional[int]],
    max_parts: Optional[int],
) -> Iterator[list[str]]:
    """Yield the splits in order with an explicit stack, so depth is no issue."""
    n = len(word)
    path = [0]  # cut positions so far, so len(path) - 1 parts are chosen
    stack = [iter(cuts[0])]
    while stack:
        end = next(stack[-1], None)
        if end is None:
            stack.pop()
            path.pop()
            continue
        # Taking this part makes len(path) parts, and the rest needs at least
        # fewest[end] more. fewest[end] is never None for a listed cut.
        if max_parts is not None and len(path) + fewest[end] > max_parts:
            continue
        if end == n:
            bounds = path + [n]
            yield [word[a:b] for a, b in zip(bounds, bounds[1:])]
            continue
        path.append(end)
        stack.append(iter(cuts[end]))


def _all_splits(
    targets: list[str], parts: list[str], max_parts: Optional[int]
) -> dict[str, list[list[str]]]:
    root = _build_trie(parts)
    result = {}
    for word in dict.fromkeys(targets):  # drops repeats and keeps the order
        cuts, fewest = _plan(word, root)
        splits = list(_walk(word, cuts, fewest, max_parts))
        if splits:
            result[word] = splits
    return result


# --------------------------------------------------------------------------
# Public functions
# --------------------------------------------------------------------------
def concatenated_words(
    words: Iterable[str], max_parts: Optional[int] = None
) -> dict[str, list[list[str]]]:
    """Return every buildable word mapped to all of its splits.

    Parts come from words and may repeat. A split has at least two parts, and
    at most max_parts parts when that is given. Words with no split are left
    out. Raise ValueError for a bare string, a non-string entry, or a
    max_parts that is not an integer of 2 or more.
    """
    _check_max_parts(max_parts)
    cleaned = _clean(words)
    return _all_splits(cleaned, cleaned, max_parts)


def two_word_splits(words: Iterable[str]) -> dict[str, list[tuple[str, str]]]:
    """Return every word that is exactly two listed words joined together.

    Each such word maps to its (left, right) pairs, shorter left part first.
    Both parts may be the same word. Raise ValueError for a bare string or a
    non-string entry.
    """
    cleaned = _clean(words)
    known = set(cleaned)
    result = {}
    for word in dict.fromkeys(cleaned):
        pairs = [
            (word[:cut], word[cut:])
            for cut in range(1, len(word))
            if word[:cut] in known and word[cut:] in known
        ]
        if pairs:
            result[word] = pairs
    return result


def concatenated_words_without_reuse(
    words: Iterable[str],
) -> dict[str, list[list[str]]]:
    """Return all splits that use each list entry at most once per split.

    A word listed k times may appear up to k times in one split. Words with no
    such split are left out. Raise ValueError for a bare string or a
    non-string entry.
    """
    cleaned = _clean(words)
    copies = Counter(cleaned)
    root = _build_trie(copies)
    result = {}
    for word in copies:  # a Counter keeps first-appearance order
        cuts, _ = _plan(word, root)
        n = len(word)
        splits = []
        chosen: list[str] = []
        starts = [0]
        stack = [iter(cuts[0])]
        while stack:
            end = next(stack[-1], None)
            if end is None:
                stack.pop()
                starts.pop()
                if chosen:  # give back the part that led to this position
                    copies[chosen.pop()] += 1
                continue
            part = word[starts[-1]:end]
            if copies[part] == 0:
                continue
            if end == n:
                splits.append(chosen + [part])
                continue
            copies[part] -= 1
            chosen.append(part)
            starts.append(end)
            stack.append(iter(cuts[end]))
        if splits:
            result[word] = splits
    return result


def splits_from_dictionary(
    targets: Iterable[str],
    dictionary: Iterable[str],
    max_parts: Optional[int] = None,
) -> dict[str, list[list[str]]]:
    """Return every buildable target mapped to all of its splits.

    Parts come only from dictionary and may repeat. A split has at least two
    parts, and at most max_parts when that is given. Targets with no split are
    left out. Raise ValueError on the same bad input as concatenated_words.
    """
    _check_max_parts(max_parts)
    return _all_splits(_clean(targets), _clean(dictionary), max_parts)


def first_splits(words: Iterable[str]) -> dict[str, list[str]]:
    """Return every buildable word mapped to one split.

    The split is the first one in the order that concatenated_words uses.
    Raise ValueError for a bare string or a non-string entry.
    """
    cleaned = _clean(words)
    root = _build_trie(cleaned)
    result = {}
    for word in dict.fromkeys(cleaned):
        cuts, fewest = _plan(word, root)
        split = next(_walk(word, cuts, fewest, None), None)
        if split is not None:
            result[word] = split
    return result


def count_splits(words: Iterable[str]) -> dict[str, int]:
    """Return every buildable word mapped to its number of splits.

    The number equals the length of the list from concatenated_words. Raise
    ValueError for a bare string or a non-string entry.
    """
    cleaned = _clean(words)
    root = _build_trie(cleaned)
    result = {}
    for word in dict.fromkeys(cleaned):
        cuts, _ = _plan(word, root)
        n = len(word)
        ways = [0] * n + [1]
        for start in range(n - 1, -1, -1):
            ways[start] = sum(ways[end] for end in cuts[start])
        if ways[0]:
            result[word] = ways[0]
    return result


def iter_splits(
    word: str, parts: Iterable[str], max_parts: Optional[int] = None
) -> Iterator[list[str]]:
    """Return an iterator that gives the splits of word one at a time.

    Parts come from parts and may repeat. The order and the rules are those of
    concatenated_words. An empty word has no splits. Raise ValueError at the
    call itself for a word that is not a string or for other bad input.
    """
    _check_max_parts(max_parts)
    if not isinstance(word, str):
        raise ValueError("word must be a string")
    allowed = _clean(parts)
    if not word:
        return iter(())
    cuts, fewest = _plan(word, _build_trie(allowed))
    return _walk(word, cuts, fewest, max_parts)
