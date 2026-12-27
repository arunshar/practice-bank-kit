"""Reference solution for m015: a string that contains another list entry."""

from __future__ import annotations

import time
import tracemalloc
from collections import Counter, deque
from collections.abc import Callable, Iterator, Mapping, Sequence
from typing import NamedTuple, Optional


class BenchmarkResult(NamedTuple):
    """The answer, fewest seconds of any run and peak extra bytes of one approach."""

    answer: Optional[str]
    seconds: float
    peak_bytes: int


def find_containing_string(words: Sequence[str]) -> Optional[str]:
    """Return the first entry, in list order, that contains a different entry.

    Entries at two positions are different entries even when their text is equal.
    The empty string is contained in every string. Return None if no entry fits.
    """
    pair = find_containing_pair(words)
    return None if pair is None else words[pair[0]]


def find_containing_pair(words: Sequence[str]) -> Optional[tuple[int, int]]:
    """Return indices (outer, inner) where words[outer] contains words[inner].

    The two indices differ. Choose the smallest possible outer, and then the
    smallest inner for that outer. Return None if there is no such pair.
    """
    return next(_containing_pairs(words), None)


def find_all_containing_strings(words: Sequence[str]) -> list[str]:
    """Return every entry that contains a different entry, in list order.

    An entry that appears at several positions is returned once per position.
    """
    return [words[outer] for outer, _ in _containing_pairs(words)]


def find_containing_string_v1(words: Sequence[str]) -> Optional[str]:
    """Return the same answer as find_containing_string.

    This is the simplest correct version, and it is the baseline to improve.
    """
    for i, outer in enumerate(words):
        for j, inner in enumerate(words):
            if i != j and inner in outer:
                return outer
    return None


def find_containing_string_v2(words: Sequence[str]) -> Optional[str]:
    """Return the same answer as find_containing_string.

    This is the first improvement on version 1.
    """
    by_length = sorted(range(len(words)), key=lambda index: len(words[index]))
    for i, outer in enumerate(words):
        for j in by_length:
            if len(words[j]) > len(outer):
                break  # Every later candidate is too long as well.
            if i != j and words[j] in outer:
                return outer
    return None


def find_containing_string_v3(words: Sequence[str]) -> Optional[str]:
    """Return the same answer as find_containing_string.

    This is the second improvement on version 1.
    """
    copies = Counter(words)
    lengths = sorted({len(word) for word in words})
    for outer in words:
        if copies[outer] > 1:
            return outer  # An equal entry sits at another position.
        for length in lengths:
            if length >= len(outer):
                break
            for start in range(len(outer) - length + 1):
                if outer[start : start + length] in copies:
                    return outer
    return None


def find_containing_string_v4(words: Sequence[str]) -> Optional[str]:
    """Return the same answer as find_containing_string.

    This is the third improvement on version 1.
    """
    children: list[dict[str, int]] = [{}]
    copies = [0]  # copies[node] counts the entries that end at this node.
    for word in words:
        copies[_insert(children, copies, word)] += 1

    for outer in words:
        size = len(outer)
        for start in range(size + 1):
            node, end = 0, start
            while True:
                # The whole word matches itself, so that match needs two copies.
                needed = 2 if end - start == size else 1
                if copies[node] >= needed:
                    return outer
                if end == size or outer[end] not in children[node]:
                    break
                node = children[node][outer[end]]
                end += 1
    return None


def find_pair_sharing_substring(
    words: Sequence[str], min_length: int
) -> Optional[tuple[int, int]]:
    """Return indices (i, j), i < j, of entries with a common substring.

    The common substring must have at least min_length characters. Choose the
    smallest possible j, and then the smallest i for that j. Return None if no
    pair fits. Raise ValueError if min_length is less than 1.
    """
    if min_length < 1:
        raise ValueError("min_length must be at least 1")
    first_owner: dict[str, int] = {}
    for j, word in enumerate(words):
        windows = {
            word[start : start + min_length]
            for start in range(len(word) - min_length + 1)
        }
        owners = [first_owner[window] for window in windows if window in first_owner]
        if owners:
            return min(owners), j
        for window in windows:
            first_owner[window] = j
    return None


def compare_approaches(
    approaches: Mapping[str, Callable[[Sequence[str]], Optional[str]]],
    words: Sequence[str],
    repeats: int = 3,
) -> dict[str, BenchmarkResult]:
    """Run every approach on words and return one BenchmarkResult per name.

    The seconds field is the fastest of the timed runs. The peak_bytes field is
    the largest amount of Python memory allocated during one separate run.
    Raise ValueError if repeats is less than 1 or if two answers differ.
    """
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    results: dict[str, BenchmarkResult] = {}
    for name, approach in approaches.items():
        seconds = float("inf")
        for _ in range(repeats):
            started = time.perf_counter()
            answer = approach(words)
            seconds = min(seconds, time.perf_counter() - started)
        # Memory tracing slows the code, so it gets its own run.
        tracemalloc.start()
        try:
            approach(words)
            peak_bytes = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        results[name] = BenchmarkResult(answer, seconds, peak_bytes)
    if len({result.answer for result in results.values()}) > 1:
        raise ValueError("the approaches returned different answers")
    return results


def _insert(children: list[dict[str, int]], payload: list[int], word: str) -> int:
    """Add word to the trie and return its last node. New nodes get payload 0."""
    node = 0
    for char in word:
        following = children[node].get(char)
        if following is None:
            following = len(children)
            children[node][char] = following
            children.append({})
            payload.append(0)
        node = following
    return node


def _containing_pairs(words: Sequence[str]) -> Iterator[tuple[int, int]]:
    """Yield (outer, smallest inner) for each containing entry, in list order.

    This is the Aho-Corasick automaton. After reading a prefix of a word, the
    current node is the longest suffix of that prefix that is in the trie.
    """
    none = len(words)  # Larger than every index, so min() ignores it.
    children: list[dict[str, int]] = [{}]
    unused = [0]
    ends = [_insert(children, unused, word) for word in words]

    # The two smallest entry indices that end exactly at each node.
    first = [none] * len(children)
    second = [none] * len(children)
    for index, node in enumerate(ends):
        if first[node] == none:
            first[node] = index
        elif second[node] == none:
            second[node] = index

    # fail[node] is the longest proper suffix of node that is in the trie.
    # best[node] is the smallest index over node and its whole suffix chain.
    fail = [0] * len(children)
    best = first[:]
    queue = deque([0])
    while queue:
        node = queue.popleft()
        for char, child in children[node].items():
            if node != 0:
                state = fail[node]
                while state and char not in children[state]:
                    state = fail[state]
                fail[child] = children[state].get(char, 0)
            best[child] = min(first[child], best[fail[child]])
            queue.append(child)

    for outer, word in enumerate(words):
        inner = none
        node = 0
        # The word is itself in the trie, so reading it never needs a fail link.
        for char in word:
            inner = min(inner, best[node])
            node = children[node][char]
        # At its last node the word matches itself, so skip its own index.
        own = second[node] if first[node] == outer else first[node]
        inner = min(inner, own)
        if node != 0:
            inner = min(inner, best[fail[node]])
        if inner != none:
            yield outer, inner
