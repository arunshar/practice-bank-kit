"""t012: First anagram occurrence (anagrammed indexOf).

Rules shared by every function (see Assumptions in question.md):
  * Indices are zero-based and count Python characters (code points) of the text.
  * An empty query matches at index 0, even in an empty text.
  * -1 means "no match". An argument of the wrong type raises ValueError.
"""

from __future__ import annotations

import random
import unicodedata
from collections import Counter, deque
from typing import Hashable, Iterable, Iterator, Sequence


# --------------------------------------------------------------------------
# Input check and shared core
# --------------------------------------------------------------------------
def _check_text(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string, got {type(value).__name__}")


def _iterate(value: Iterable[str], name: str) -> Iterator[str]:
    try:
        return iter(value)
    except TypeError:
        raise ValueError(f"{name} must be iterable, got {type(value).__name__}") from None


class _Tally:
    """Tracks how far the current window is from holding the wanted symbols.

    need[s] = (copies of s wanted) - (copies of s in the window).
    missing = sum of the positive values of need.
    Symbols that nobody wants get no entry, so memory depends on the query only.
    """

    __slots__ = ("need", "missing")

    def __init__(self, wanted: Iterable[Hashable]) -> None:
        self.need = dict(Counter(wanted))
        self.missing = sum(self.need.values())

    def enter(self, symbol: Hashable) -> None:
        if symbol in self.need:
            if self.need[symbol] > 0:  # this copy fills a gap
                self.missing -= 1
            self.need[symbol] -= 1

    def leave(self, symbol: Hashable) -> None:
        if symbol in self.need:
            self.need[symbol] += 1
            if self.need[symbol] > 0:  # the window needed this copy
                self.missing += 1


def _match_starts(symbols: Sequence[Hashable], wanted: Sequence[Hashable]) -> Iterator[int]:
    """Yield each i where symbols[i : i + len(wanted)] is a permutation of wanted.

    wanted must not be empty.
    """
    size = len(wanted)
    if size > len(symbols):
        return
    tally = _Tally(wanted)
    for end, symbol in enumerate(symbols):
        if end >= size:
            tally.leave(symbols[end - size])
        tally.enter(symbol)
        # The window holds at most `size` symbols, so missing == 0 means that
        # it is full and holds exactly the wanted ones.
        if tally.missing == 0:
            yield end - size + 1


def _first_start(symbols: Sequence[Hashable], wanted: Sequence[Hashable]) -> int:
    if not wanted:
        return 0
    return next(_match_starts(symbols, wanted), -1)


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------
def anagram_index(lookup_string: str, query: str) -> int:
    """Return the start of the first substring that is an anagram of query.

    Return -1 when there is none, and 0 when query is empty. Raise ValueError
    when an argument is not a string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    return _first_start(lookup_string, query)


# --------------------------------------------------------------------------
# Variant 1: every match
# --------------------------------------------------------------------------
def find_all_anagram_indices(lookup_string: str, query: str) -> list[int]:
    """Return the start of every anagram of query, in increasing order.

    Overlapping matches all count. An empty query matches at every index from
    0 to len(lookup_string), both included. Raise ValueError when an argument
    is not a string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    if not query:
        return list(range(len(lookup_string) + 1))
    return list(_match_starts(lookup_string, query))


# --------------------------------------------------------------------------
# Variant 2: ignore letter case
# --------------------------------------------------------------------------
def anagram_index_ignore_case(lookup_string: str, query: str) -> int:
    """Return the same answer as anagram_index, but with letter case ignored.

    Two characters match when their str.lower() values are equal. The index
    refers to the original lookup_string. Raise ValueError when an argument is
    not a string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    # Lowercase one character at a time. Lowercasing the whole string can
    # change its length, and then the index would be wrong.
    return _first_start([c.lower() for c in lookup_string], [c.lower() for c in query])


# --------------------------------------------------------------------------
# Variant 3: letters only
# --------------------------------------------------------------------------
def anagram_index_letters_only(lookup_string: str, query: str) -> int:
    """Return the first match when every non-letter is skipped in both strings.

    A letter is a character for which str.isalpha() is true, and case matters.
    The result is the index, in the original lookup_string, of the first letter
    of the match. Return 0 when query has no letters, and -1 when there is no
    match. Raise ValueError when an argument is not a string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    wanted = [c for c in query if c.isalpha()]
    if not wanted:
        return 0
    positions = [i for i, c in enumerate(lookup_string) if c.isalpha()]
    first = _first_start([lookup_string[i] for i in positions], wanted)
    return -1 if first == -1 else positions[first]


# --------------------------------------------------------------------------
# Variant 4: many queries against one text
# --------------------------------------------------------------------------
def anagram_indices_for_queries(lookup_string: str, queries: Sequence[str]) -> list[int]:
    """Return anagram_index(lookup_string, q) for each q, in the order given.

    Raise ValueError when lookup_string is not a string, when queries is a
    single string or not iterable, or when an item of queries is not a string.
    """
    _check_text(lookup_string, "lookup_string")
    if isinstance(queries, str):
        raise ValueError("queries must be a collection of strings, got one string")
    queries = list(_iterate(queries, "queries"))
    for query in queries:
        _check_text(query, "each query")

    n = len(lookup_string)
    # Queries that are anagrams of each other share one sorted key.
    keys = ["".join(sorted(query)) for query in queries]
    answer = {key: 0 if not key else -1 for key in keys}

    # Every character gets a random 64-bit value. A sum ignores order, so
    # anagrams have equal sums. Unequal multisets rarely do.
    value = {c: random.getrandbits(64) for c in set(lookup_string)}
    by_length: dict[int, dict[int, set[str]]] = {}
    for key in answer:
        # A key that is empty, too long, or uses a character that the text
        # lacks already has its final answer.
        if key and len(key) <= n and all(c in value for c in key):
            waiting = by_length.setdefault(len(key), {})
            waiting.setdefault(sum(value[c] for c in key), set()).add(key)

    for size, waiting in by_length.items():
        total = 0
        for end, char in enumerate(lookup_string):
            total += value[char]
            if end >= size:
                total -= value[lookup_string[end - size]]
            if end + 1 < size or total not in waiting:
                continue
            start = end + 1 - size
            # Compare the real letters, so a chance collision does no harm.
            found = "".join(sorted(lookup_string[start : end + 1]))
            if found in waiting[total]:
                answer[found] = start
                waiting[total].remove(found)
                if not waiting[total]:
                    del waiting[total]
                    if not waiting:
                        break  # every query of this length has its answer
    return [answer[key] for key in keys]


# --------------------------------------------------------------------------
# Variant 5: longest section made from the letters of the query
# --------------------------------------------------------------------------
def longest_section(lookup_string: str, query: str) -> tuple[int, int]:
    """Return (start, end) of the longest substring built from query's letters.

    Each letter may be used at most as many times as it appears in query. The
    end is exclusive. The leftmost section wins a tie, and (0, 0) means that no
    letter fits. Raise ValueError when an argument is not a string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    left = dict(Counter(query))  # copies that the window may still take
    best = (0, 0)
    start = 0
    for end, char in enumerate(lookup_string):
        if char not in left:
            # No section can cross this character, so give everything back.
            for i in range(start, end):
                left[lookup_string[i]] += 1
            start = end + 1
            continue
        left[char] -= 1
        while left[char] < 0:
            left[lookup_string[start]] += 1
            start += 1
        if end + 1 - start > best[1] - best[0]:
            best = (start, end + 1)
    return best


def longest_section_with_reuse(lookup_string: str, query: str) -> tuple[int, int]:
    """Return (start, end) as longest_section does, with unlimited letter use.

    A section may repeat any letter of query as often as it likes. The end is
    exclusive, the leftmost section wins a tie, and (0, 0) means that no letter
    fits. Raise ValueError when an argument is not a string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    allowed = set(query)
    best = (0, 0)
    start = 0
    for end, char in enumerate(lookup_string):
        if char not in allowed:
            start = end + 1
        elif end + 1 - start > best[1] - best[0]:
            best = (start, end + 1)
    return best


# --------------------------------------------------------------------------
# Follow-up 1: Unicode characters as a reader sees them
# --------------------------------------------------------------------------
def _clusters(text: str) -> tuple[list[str], list[int]]:
    """Split text into base characters with their marks, plus start indices."""
    starts = [
        i for i, c in enumerate(text)
        if i == 0 or not unicodedata.category(c).startswith("M")
    ]
    ends = starts[1:] + [len(text)]
    # NFC gives the one-character and the two-character spelling one form.
    parts = [unicodedata.normalize("NFC", text[s:e]) for s, e in zip(starts, ends)]
    return parts, starts


def anagram_index_visible_chars(lookup_string: str, query: str) -> int:
    """Return the first match when a character and its marks count as one unit.

    A unit is one character plus all Unicode marks (categories Mn, Mc and Me)
    that follow it. Two units match when their NFC forms are equal. The result
    is an index into the original lookup_string. Return 0 for an empty query
    and -1 when there is no match. Raise ValueError when an argument is not a
    string.
    """
    _check_text(lookup_string, "lookup_string")
    _check_text(query, "query")
    if not query:
        return 0
    units, starts = _clusters(lookup_string)
    first = _first_start(units, _clusters(query)[0])
    return -1 if first == -1 else starts[first]


# --------------------------------------------------------------------------
# Follow-up 4: a text that does not fit in memory
# --------------------------------------------------------------------------
def anagram_index_in_chunks(chunks: Iterable[str], query: str) -> int:
    """Return anagram_index of the joined chunks, without joining them.

    A match may cross chunk borders, and chunks may be empty. No chunk is read
    after the one that completes the first match, and none is read for an empty
    query. Raise ValueError when chunks is not iterable, or when query or a
    chunk that was read is not a string.
    """
    _check_text(query, "query")
    chunks = _iterate(chunks, "chunks")
    if not query:
        return 0
    size = len(query)
    tally = _Tally(query)
    recent: deque[str] = deque()  # the last `size` characters
    count = 0
    for chunk in chunks:
        _check_text(chunk, "each chunk")
        for char in chunk:
            if len(recent) == size:
                tally.leave(recent.popleft())
            recent.append(char)
            tally.enter(char)
            count += 1
            if tally.missing == 0:
                return count - size
    return -1
