"""q007: Search suggestions from a timestamped query log."""

from __future__ import annotations

import json
from bisect import bisect_left, insort
from typing import Optional, Sequence

# Sorting these tuples in ascending order gives the required ranking:
# (-count, first search time, query text).
_Key = tuple[int, int, str]


class _Node:
    """One trie node. `ranked` is None when no answer is stored here."""

    __slots__ = ("children", "ranked")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.ranked: Optional[list] = None


def _check_int(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _check_log(queries: Sequence[str], timestamps: Sequence[int]) -> None:
    if len(queries) != len(timestamps):
        raise ValueError("every search needs exactly one timestamp")
    for query in queries:
        _check_query(query)
    for timestamp in timestamps:
        _check_int(timestamp, "timestamp")


def _check_query(query: object) -> None:
    if not isinstance(query, str) or not query:
        raise ValueError("a query must be a non-empty string")


def _check_prefix(prefix: object) -> None:
    if not isinstance(prefix, str):
        raise ValueError("a prefix must be a string")


def _build_prefix_trie(prefixes: Sequence[str]) -> tuple[_Node, list[_Node]]:
    """Return the root and, for each prefix, the node where it ends."""
    root = _Node()
    ends = []
    for prefix in prefixes:
        node = root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _Node()
            node = child
        if node.ranked is None:
            node.ranked = []
        ends.append(node)
    return root, ends


def _promote(ranked: list[_Key], old: Optional[_Key], new: _Key, limit: int) -> None:
    """Replace `old` by the better key `new` and keep the best `limit` keys."""
    if old is not None:
        # A missing old key was worse than every stored key, so its position
        # is the end of the list. Any other position holds the old key itself.
        at = bisect_left(ranked, old)
        if at < len(ranked):
            del ranked[at]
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
    """Return one list of suggestions per request, in request order.

    Request j uses only the searches made at or before prefix_timestamps[j]
    whose text starts with prefixes[j]. Different texts are ordered by number
    of those searches (high first), then by first search time (early first),
    then alphabetically. Each list has at most result_count texts.

    Raise ValueError for lists of different lengths, an empty query, or a
    timestamp or result_count that is not a non-negative integer.
    """
    _check_log(search_queries, search_timestamps)
    if len(prefixes) != len(prefix_timestamps):
        raise ValueError("every prefix needs exactly one timestamp")
    for prefix in prefixes:
        _check_prefix(prefix)
    for timestamp in prefix_timestamps:
        _check_int(timestamp, "prefix timestamp")
    _check_int(result_count, "result_count")

    answers: list[list[str]] = [[] for _ in prefixes]
    if result_count == 0:
        return answers

    # Only prefixes that somebody asks for need a stored ranking.
    root, ends = _build_prefix_trie(prefixes)
    by_time = sorted(range(len(search_queries)), key=search_timestamps.__getitem__)
    requests = sorted(range(len(prefixes)), key=prefix_timestamps.__getitem__)

    current: dict[str, _Key] = {}  # query -> its key at the sweep time
    done = 0  # how many searches of by_time are already applied
    for j in requests:
        # "<=" makes a search at exactly the request time count.
        while (
            done < len(by_time)
            and search_timestamps[by_time[done]] <= prefix_timestamps[j]
        ):
            i = by_time[done]
            done += 1
            query = search_queries[i]
            old = current.get(query)
            if old is None:
                # Searches arrive in time order, so this is the first time.
                new = (-1, search_timestamps[i], query)
            else:
                new = (old[0] - 1, old[1], query)
            current[query] = new

            node = root
            if node.ranked is not None:
                _promote(node.ranked, old, new, result_count)
            for char in query:
                child = node.children.get(char)
                if child is None:
                    break  # no requested prefix continues this way
                node = child
                if node.ranked is not None:
                    _promote(node.ranked, old, new, result_count)
        answers[j] = [key[2] for key in ends[j].ranked]
    return answers


def autocomplete_batch(
    queries: Sequence[str],
    timestamps: Sequence[int],
    prefixes: Sequence[str],
    k: Optional[int] = None,
) -> list[list[str]]:
    """Return, for each prefix, the different queries that start with it.

    The whole log counts. The order is number of searches (high first), then
    first search time (early first), then alphabetical. With k=None each list
    holds every match, and otherwise it holds at most the first k.

    Raise ValueError for lists of different lengths, an empty query, or a
    timestamp or k that is not a non-negative integer.
    """
    _check_log(queries, timestamps)
    for prefix in prefixes:
        _check_prefix(prefix)
    if k is not None:
        _check_int(k, "k")

    stats: dict[str, tuple[int, int]] = {}  # query -> (count, first time)
    for query, timestamp in zip(queries, timestamps):
        count, first = stats.get(query, (0, timestamp))
        stats[query] = (count + 1, min(first, timestamp))
    best_first = sorted(stats, key=lambda q: (-stats[q][0], stats[q][1], q))

    root, ends = _build_prefix_trie(prefixes)
    # Queries are handed out best first, so every list is built in order.
    for query in best_first:
        node = root
        if node.ranked is not None and (k is None or len(node.ranked) < k):
            node.ranked.append(query)
        for char in query:
            child = node.children.get(char)
            if child is None:
                break
            node = child
            if node.ranked is not None and (k is None or len(node.ranked) < k):
                node.ranked.append(query)
    return [list(end.ranked) for end in ends]


def solve(text: str) -> str:
    """Return the suggestions for one JSON request, as JSON text.

    The input object has the fields searchQueries, searchTimestamps, prefixes,
    prefixTimestamps and resultCount. The output is an array of string arrays
    without extra spaces. Raise ValueError for malformed input.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:
        raise ValueError("the input is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("the input must be a JSON object")
    names = ("searchQueries", "searchTimestamps", "prefixes", "prefixTimestamps")
    for name in names:
        if not isinstance(data.get(name), list):
            raise ValueError(f"{name} must be a list")
    if "resultCount" not in data:
        raise ValueError("resultCount is missing")
    answer = autocomplete(*(data[name] for name in names), data["resultCount"])
    return json.dumps(answer, separators=(",", ":"))


class SearchSuggester:
    """Suggestions over a log that grows one search at a time."""

    def __init__(self, result_count: int) -> None:
        """Set the largest number of suggestions in one answer.

        Raise ValueError when it is not a non-negative integer.
        """
        _check_int(result_count, "result_count")
        self._limit = result_count
        self._root = _Node()
        self._root.ranked = []
        self._current: dict[str, _Key] = {}

    def record(self, query: str, timestamp: int) -> None:
        """Add one search. Times may arrive in any order.

        Raise ValueError for an empty query or a timestamp that is not a
        non-negative integer.
        """
        _check_query(query)
        _check_int(timestamp, "timestamp")
        old = self._current.get(query)
        if old is None:
            new = (-1, timestamp, query)
        else:
            new = (old[0] - 1, min(old[1], timestamp), query)
        self._current[query] = new
        if self._limit == 0:
            return
        node = self._root
        _promote(node.ranked, old, new, self._limit)
        for char in query:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _Node()
                child.ranked = []
            node = child
            _promote(node.ranked, old, new, self._limit)

    def suggest(self, prefix: str) -> list[str]:
        """Return the suggestions for prefix over all recorded searches.

        The order is the same as in autocomplete. The list is new each time.
        """
        _check_prefix(prefix)
        node = self._root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return []
            node = child
        return [key[2] for key in node.ranked]
