"""Find every word that is a concatenation of other words, with its splits.

The allowed parts are stored in a trie. For each word, a backward pass finds the
cut positions that can still reach the end, together with the fewest parts that
each suffix needs. A forward walk over those cuts then produces the splits, so
no time is spent on a prefix whose tail cannot be covered.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TrieNode:
    """One character position in the trie of allowed parts."""

    children: dict[str, "TrieNode"] = field(default_factory=dict)
    is_word: bool = False


@dataclass
class SplitPlan:
    """The useful cuts of one word.

    cuts[i] holds, in increasing order, the ends of the parts that start at i
    and leave a suffix that can be covered. fewest[i] is the smallest number of
    parts that covers the suffix from i, or None if no parts cover it.
    """

    cuts: list[list[int]]
    fewest: list[Optional[int]]


def _normalize(words: Iterable[str]) -> list[str]:
    """Validate the input and return its words without the blank entries."""
    if isinstance(words, str):
        raise ValueError("words must be a list of strings, not a single string")
    cleaned = []
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        if word.strip():
            cleaned.append(word)
    return cleaned


def _validate_max_parts(max_parts: Optional[int]) -> None:
    """Raise ValueError unless max_parts is None or an integer of 2 or more."""
    if max_parts is None:
        return
    if isinstance(max_parts, bool) or not isinstance(max_parts, int):
        raise ValueError(f"max_parts must be an integer, got {max_parts!r}")
    if max_parts < 2:
        raise ValueError(f"max_parts must be at least 2, got {max_parts}")


def _build_trie(parts: Iterable[str]) -> TrieNode:
    """Insert every part into a new trie and return its root."""
    root = TrieNode()
    for part in parts:
        node = root
        for char in part:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
        node.is_word = True
    return root


def _make_plan(word: str, root: TrieNode) -> SplitPlan:
    """Work backward through word and record the cuts that can be completed."""
    n = len(word)
    cuts: list[list[int]] = [[] for _ in range(n + 1)]
    fewest: list[Optional[int]] = [None] * n + [0]
    for start in range(n - 1, -1, -1):
        node = root
        for end in range(start + 1, n + 1):
            node = node.children.get(word[end - 1])
            if node is None:
                break
            is_whole_word = start == 0 and end == n
            if not node.is_word or fewest[end] is None or is_whole_word:
                continue
            cuts[start].append(end)
            needed = fewest[end] + 1
            if fewest[start] is None or needed < fewest[start]:
                fewest[start] = needed
    return SplitPlan(cuts, fewest)


def _generate(
    word: str, plan: SplitPlan, max_parts: Optional[int] = None
) -> Iterator[list[str]]:
    """Yield the splits of word, shorter first parts before longer ones.

    The walk keeps its own stack, so long words do not hit the recursion limit.
    """
    n = len(word)
    starts = [0]
    stack = [iter(plan.cuts[0])]
    while stack:
        end = next(stack[-1], None)
        if end is None:
            stack.pop()
            starts.pop()
            continue
        # len(starts) counts the parts chosen so far, including this one.
        if max_parts is not None and len(starts) + plan.fewest[end] >= max_parts:
            continue
        if end == n:
            yield [word[a:b] for a, b in zip(starts, starts[1:] + [n])]
            continue
        starts.append(end)
        stack.append(iter(plan.cuts[end]))


def _collect(
    targets: list[str], parts: list[str], max_parts: Optional[int]
) -> dict[str, list[list[str]]]:
    """Map each buildable target to the full list of its splits."""
    root = _build_trie(parts)
    result: dict[str, list[list[str]]] = {}
    for word in dict.fromkeys(targets):
        splits = list(_generate(word, _make_plan(word, root), max_parts))
        if splits:
            result[word] = splits
    return result


def concatenated_words(
    words: Iterable[str], max_parts: Optional[int] = None
) -> dict[str, list[list[str]]]:
    """Return every buildable word mapped to all of its splits.

    A split has at least two parts, and at most max_parts when that is given.
    Parts come from words and may repeat inside one split.
    """
    _validate_max_parts(max_parts)
    cleaned = _normalize(words)
    return _collect(cleaned, cleaned, max_parts)


def two_word_splits(words: Iterable[str]) -> dict[str, list[tuple[str, str]]]:
    """Return every word that joins exactly two listed words, with its pairs."""
    cleaned = _normalize(words)
    known = set(cleaned)
    result: dict[str, list[tuple[str, str]]] = {}
    for word in dict.fromkeys(cleaned):
        pairs = []
        for cut in range(1, len(word)):
            left, right = word[:cut], word[cut:]
            if left in known and right in known:
                pairs.append((left, right))
        if pairs:
            result[word] = pairs
    return result


def concatenated_words_without_reuse(
    words: Iterable[str],
) -> dict[str, list[list[str]]]:
    """Return all splits that do not use a list entry more than once."""
    unique = list(dict.fromkeys(_normalize(words)))
    root = _build_trie(unique)
    result: dict[str, list[list[str]]] = {}
    for word in unique:
        plan = _make_plan(word, root)
        splits: list[list[str]] = []
        chosen: list[str] = []
        used: set[str] = set()
        starts = [0]
        stack = [iter(plan.cuts[0])]
        while stack:
            end = next(stack[-1], None)
            if end is None:
                stack.pop()
                starts.pop()
                if chosen:
                    used.remove(chosen.pop())
                continue
            part = word[starts[-1]:end]
            if part in used:
                continue
            if end == len(word):
                splits.append(chosen + [part])
                continue
            used.add(part)
            chosen.append(part)
            starts.append(end)
            stack.append(iter(plan.cuts[end]))
        if splits:
            result[word] = splits
    return result


def splits_from_dictionary(
    targets: Iterable[str],
    dictionary: Iterable[str],
    max_parts: Optional[int] = None,
) -> dict[str, list[list[str]]]:
    """Return every target that can be built from dictionary, with its splits."""
    _validate_max_parts(max_parts)
    return _collect(_normalize(targets), _normalize(dictionary), max_parts)


def first_splits(words: Iterable[str]) -> dict[str, list[str]]:
    """Return every buildable word mapped to the first of its splits."""
    cleaned = _normalize(words)
    root = _build_trie(cleaned)
    result: dict[str, list[str]] = {}
    for word in dict.fromkeys(cleaned):
        split = next(_generate(word, _make_plan(word, root)), None)
        if split is not None:
            result[word] = split
    return result


def count_splits(words: Iterable[str]) -> dict[str, int]:
    """Return every buildable word mapped to its number of splits."""
    cleaned = _normalize(words)
    root = _build_trie(cleaned)
    result: dict[str, int] = {}
    for word in dict.fromkeys(cleaned):
        plan = _make_plan(word, root)
        ways = [0] * len(word) + [1]
        for start in range(len(word) - 1, -1, -1):
            ways[start] = sum(ways[end] for end in plan.cuts[start])
        if ways[0]:
            result[word] = ways[0]
    return result


def iter_splits(
    word: str, parts: Iterable[str], max_parts: Optional[int] = None
) -> Iterator[list[str]]:
    """Return an iterator over the splits of word, without storing them all."""
    _validate_max_parts(max_parts)
    if not isinstance(word, str):
        raise ValueError(f"word must be a string, got {word!r}")
    allowed = _normalize(parts)
    if not word:
        return iter(())
    return _generate(word, _make_plan(word, _build_trie(allowed)), max_parts)
