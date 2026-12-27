"""Ranked search suggestions from a timestamped query log.

Requests are answered offline in time order. Each requested prefix keeps a
short ranked list in a trie, and every search updates the lists on its path.
"""

from __future__ import annotations

import json
from bisect import bisect_left, insort
from collections import Counter
from typing import Any, Iterator, Optional, Sequence

# (-count, first search time, text): ascending order is best first.
RankKey = tuple[int, int, str]


class TrieNode:
    """A trie node that may hold a ranked list of suggestions."""

    __slots__ = ("children", "ranked")

    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.ranked: Optional[list[Any]] = None


def _require_count(value: Any, label: str) -> None:
    if type(value) is bool or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")


def _require_query(query: Any) -> None:
    if not isinstance(query, str) or query == "":
        raise ValueError("query must be a non-empty string")


def _require_prefix(prefix: Any) -> None:
    if not isinstance(prefix, str):
        raise ValueError("prefix must be a string")


def _validate_log(queries: Sequence[str], timestamps: Sequence[int]) -> None:
    if len(queries) != len(timestamps):
        raise ValueError("queries and timestamps must have the same length")
    for query, timestamp in zip(queries, timestamps):
        _require_query(query)
        _require_count(timestamp, "timestamp")


def _insert_prefix(root: TrieNode, prefix: str) -> TrieNode:
    """Add a prefix to the trie and return the node where it ends."""
    node = root
    for char in prefix:
        if char not in node.children:
            node.children[char] = TrieNode()
        node = node.children[char]
    if node.ranked is None:
        node.ranked = []
    return node


def _ranked_lists(root: TrieNode, query: str) -> Iterator[list[Any]]:
    """Yield the ranked list of every stored prefix of the query."""
    node: Optional[TrieNode] = root
    if root.ranked is not None:
        yield root.ranked
    for char in query:
        node = node.children.get(char)
        if node is None:
            return
        if node.ranked is not None:
            yield node.ranked


def _update_ranked(
    ranked: list[RankKey], old: Optional[RankKey], new: RankKey, limit: int
) -> None:
    """Move one text from its old key to its new key in a top-`limit` list."""
    # Skip the update when the text cannot enter a full list.
    if len(ranked) >= limit and new[0] >= ranked[-1][0]:
        return
    if old is not None:
        index = bisect_left(ranked, old)
        if index < len(ranked) and ranked[index] == old:
            ranked.pop(index)
    insort(ranked, new)
    if len(ranked) > limit:
        ranked.pop()


def autocomplete(
    search_queries: Sequence[str],
    search_timestamps: Sequence[int],
    prefixes: Sequence[str],
    prefix_timestamps: Sequence[int],
    result_count: int,
) -> list[list[str]]:
    """Return up to `result_count` suggestions for each (prefix, time) request.

    Raises ValueError for malformed input.
    """
    _validate_log(search_queries, search_timestamps)
    if len(prefixes) != len(prefix_timestamps):
        raise ValueError("prefixes and prefix_timestamps must have the same length")
    for prefix, timestamp in zip(prefixes, prefix_timestamps):
        _require_prefix(prefix)
        _require_count(timestamp, "prefix timestamp")
    _require_count(result_count, "result_count")

    if result_count == 0:
        return [[]] * len(prefixes)

    root = TrieNode()
    end_nodes = [_insert_prefix(root, prefix) for prefix in prefixes]
    searches = sorted(zip(search_timestamps, search_queries))
    request_order = sorted(range(len(prefixes)), key=lambda j: prefix_timestamps[j])

    answers: list[list[str]] = [[] for _ in prefixes]
    keys: dict[str, RankKey] = {}
    position = 0
    for j in request_order:
        while position < len(searches) and searches[position][0] <= prefix_timestamps[j]:
            timestamp, query = searches[position]
            position += 1
            old = keys.get(query)
            # The sweep runs in time order, so the first key has the first time.
            new = (-1, timestamp, query) if old is None else (old[0] - 1, old[1], query)
            keys[query] = new
            for ranked in _ranked_lists(root, query):
                _update_ranked(ranked, old, new, result_count)
        answers[j] = [text for _, _, text in end_nodes[j].ranked]
    return answers


def autocomplete_batch(
    queries: Sequence[str],
    timestamps: Sequence[int],
    prefixes: Sequence[str],
    k: Optional[int] = None,
) -> list[list[str]]:
    """Return the ranked matches of each prefix over the whole log.

    With k=None every match is returned, otherwise at most k of them.
    Raises ValueError for malformed input.
    """
    _validate_log(queries, timestamps)
    for prefix in prefixes:
        _require_prefix(prefix)
    if k is not None:
        _require_count(k, "k")

    counts = Counter(queries)
    first_time: dict[str, int] = {}
    for query, timestamp in zip(queries, timestamps):
        first_time.setdefault(query, timestamp)
    ordered = sorted(counts, key=lambda q: (-counts[q], first_time[q], q))

    root = TrieNode()
    end_nodes = [_insert_prefix(root, prefix) for prefix in prefixes]
    # Texts are visited best first, so appending keeps every list ranked.
    for query in ordered:
        for ranked in _ranked_lists(root, query):
            if k is None or len(ranked) < k:
                ranked.append(query)
    return [list(node.ranked) for node in end_nodes]


def solve(text: str) -> str:
    """Answer one JSON request and return compact JSON text.

    Raises ValueError when the text is not a valid request.
    """
    try:
        payload = json.loads(text)
    except RecursionError as exc:
        raise ValueError("input is nested too deeply") from exc
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    fields = []
    for name in ("searchQueries", "searchTimestamps", "prefixes", "prefixTimestamps"):
        value = payload.get(name)
        if not isinstance(value, list):
            raise ValueError(f"{name} must be a list")
        fields.append(value)
    result = autocomplete(*fields, payload.get("resultCount"))
    return json.dumps(result, separators=(",", ":"))


class SearchSuggester:
    """Live suggestions over a log that grows one search at a time."""

    def __init__(self, result_count: int) -> None:
        _require_count(result_count, "result_count")
        self._limit = result_count
        self._root = TrieNode()
        self._root.ranked = []
        self._keys: dict[str, RankKey] = {}

    def record(self, query: str, timestamp: int) -> None:
        """Add one search. Timestamps may arrive in any order."""
        _require_query(query)
        _require_count(timestamp, "timestamp")
        old = self._keys.get(query)
        if old is None:
            new = (-1, timestamp, query)
        else:
            new = (old[0] - 1, min(old[1], timestamp), query)
        self._keys[query] = new
        if self._limit == 0:
            return

        node = self._root
        _update_ranked(node.ranked, old, new, self._limit)
        for char in query:
            if char not in node.children:
                child = TrieNode()
                child.ranked = []
                node.children[char] = child
            node = node.children[char]
            _update_ranked(node.ranked, old, new, self._limit)

    def suggest(self, prefix: str) -> list[str]:
        """Return the current suggestions for a prefix, best first."""
        _require_prefix(prefix)
        node = self._root
        for char in prefix:
            if char not in node.children:
                return []
            node = node.children[char]
        return [text for _, _, text in node.ranked]
