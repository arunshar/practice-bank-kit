"""Find list entries that contain another entry as a substring.

The module offers four versions of increasing sophistication, a linear-time
Aho-Corasick version, the pair and shared-substring variants, and a small
benchmark harness. In the complexity notes, n is the number of entries, L the
longest length, T the total number of characters and D the number of distinct
lengths.
"""

from __future__ import annotations

import time
import tracemalloc
from collections import deque
from collections.abc import Callable, Iterator, Mapping, Sequence
from typing import NamedTuple, Optional


class BenchmarkResult(NamedTuple):
    """The answer, fewest seconds of any run and peak extra bytes of one approach."""

    answer: Optional[str]
    seconds: float
    peak_bytes: int


def find_containing_string(words: Sequence[str]) -> Optional[str]:
    """Return the first entry that contains a different entry, or None.

    Time O(T), space O(T).
    """
    pair = find_containing_pair(words)
    return words[pair[0]] if pair is not None else None


def find_containing_pair(words: Sequence[str]) -> Optional[tuple[int, int]]:
    """Return (outer, inner) with the smallest outer, then the smallest inner.

    Time O(T), space O(T).
    """
    return next(_iter_pairs(words), None)


def find_all_containing_strings(words: Sequence[str]) -> list[str]:
    """Return every entry that contains a different entry, in list order."""
    return [words[outer] for outer, _ in _iter_pairs(words)]


def find_containing_string_v1(words: Sequence[str]) -> Optional[str]:
    """Compare every ordered pair of positions. Time O(n^2 L), space O(1)."""
    for i, outer in enumerate(words):
        if any(i != j and inner in outer for j, inner in enumerate(words)):
            return outer
    return None


def find_containing_string_v2(words: Sequence[str]) -> Optional[str]:
    """Try candidates from shortest to longest and stop early.

    Time O(n^2 L) in the worst case, space O(n).
    """
    order = sorted(range(len(words)), key=lambda index: len(words[index]))
    for i, outer in enumerate(words):
        for j in order:
            if len(words[j]) >= len(outer):
                break
            if i != j and words[j] in outer:
                return outer
    return None


def find_containing_string_v3(words: Sequence[str]) -> Optional[str]:
    """Look up every window of every shorter length in a hash set.

    Expected time O(T D L), space O(n + L).
    """
    vocabulary = set(words)
    lengths = sorted({len(word) for word in vocabulary})
    for outer in words:
        if words.count(outer) > 1:
            return outer
        for length in lengths:
            if length >= len(outer):
                break
            for start in range(len(outer) - length + 1):
                if outer[start : start + length] in vocabulary:
                    return outer
    return None


def find_containing_string_v4(words: Sequence[str]) -> Optional[str]:
    """Walk a trie of all entries from every start position.

    Time O(T L), space O(T).
    """
    children: list[dict[str, int]] = [{}]
    end_count = [0]
    for word in words:
        node = _add_word(children, word)
        end_count.extend([0] * (len(children) - len(end_count)))
        end_count[node] += 1

    for outer in words:
        size = len(outer)
        for start in range(size + 1):
            node = 0
            for end in range(start, size + 1):
                is_whole_word = end - start == size
                if end_count[node] > (1 if is_whole_word else 0):
                    return outer
                if end == size:
                    break
                following = children[node].get(outer[end])
                if following is None:
                    break
                node = following
    return None


def find_pair_sharing_substring(
    words: Sequence[str], min_length: int
) -> Optional[tuple[int, int]]:
    """Return (i, j), i < j, of entries sharing min_length or more characters.

    The smallest j wins, and then the smallest i. Raise ValueError if
    min_length is less than 1. Expected time O(T k) for k = min_length.
    """
    if min_length < 1:
        raise ValueError("min_length must be at least 1")
    earliest: dict[str, int] = {}
    for j, word in enumerate(words):
        windows = {
            word[start : start + min_length]
            for start in range(len(word) - min_length + 1)
        }
        partner = min(
            (earliest[window] for window in windows if window in earliest),
            default=None,
        )
        if partner is not None:
            return partner, j
        earliest.update(dict.fromkeys(windows, j))
    return None


def compare_approaches(
    approaches: Mapping[str, Callable[[Sequence[str]], Optional[str]]],
    words: Sequence[str],
    repeats: int = 3,
) -> dict[str, BenchmarkResult]:
    """Time every approach on words and measure its peak memory.

    The seconds field is the fastest timed run, and peak_bytes comes from one
    separate traced run. Raise ValueError if repeats is less than 1 or if the
    approaches disagree.
    """
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    results: dict[str, BenchmarkResult] = {}
    for name, approach in approaches.items():
        timings: list[float] = []
        answer: Optional[str] = None
        for _ in range(repeats):
            started = time.perf_counter()
            answer = approach(words)
            timings.append(time.perf_counter() - started)
        tracemalloc.start()
        try:
            approach(words)
            _, peak_bytes = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        results[name] = BenchmarkResult(answer, min(timings), peak_bytes)
    if len({result.answer for result in results.values()}) > 1:
        raise ValueError("the approaches returned different answers")
    return results


def _add_word(children: list[dict[str, int]], word: str) -> int:
    """Insert word into the trie and return the node where it ends."""
    node = 0
    for char in word:
        if char not in children[node]:
            children[node][char] = len(children)
            children.append({})
        node = children[node][char]
    return node


def _iter_pairs(words: Sequence[str]) -> Iterator[tuple[int, int]]:
    """Yield (outer, smallest inner) for each containing entry, in list order.

    An Aho-Corasick automaton is built over all entries. best[node] is the
    index of the entry matched when the scan reaches that node.
    """
    missing = len(words)
    children: list[dict[str, int]] = [{}]
    ends = [_add_word(children, word) for word in words]

    first = [missing] * len(children)
    second = [missing] * len(children)
    for index, node in enumerate(ends):
        if first[node] == missing:
            first[node] = index
        elif second[node] == missing:
            second[node] = index

    fail = [0] * len(children)
    best = first[:]
    queue = deque([0])
    while queue:
        node = queue.popleft()
        for char, child in children[node].items():
            if node:
                state = fail[node]
                while state and char not in children[state]:
                    state = fail[state]
                fail[child] = children[state].get(char, 0)
            if first[child] == missing:
                best[child] = best[fail[child]]
            queue.append(child)

    for outer, word in enumerate(words):
        inner = missing
        node = 0
        for char in word:
            inner = min(inner, best[node])
            node = children[node][char]
        twin = second[node] if first[node] == outer else first[node]
        inner = min(inner, twin)
        if node:
            inner = min(inner, best[fail[node]])
        if inner != missing:
            yield outer, inner
