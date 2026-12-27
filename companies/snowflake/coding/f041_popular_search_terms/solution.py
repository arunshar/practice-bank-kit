"""f041: Top-K search terms counted once per user.

The popularity of a term is the number of different users who searched it.
Every function ranks terms the same way: the most popular term comes first, and terms with
equal popularity go in ascending string order. A result is shorter than k when there are
fewer than k terms.
"""
from __future__ import annotations

import heapq
import sqlite3
import threading
from bisect import bisect_left, insort
from collections import Counter, OrderedDict
from collections.abc import Hashable, Iterable, Mapping
from zlib import crc32

Search = tuple[Hashable, str]  # (user, term)

_SHARD_COUNT = 16
_SQLITE_MAX_INT = 2**63 - 1


def _check_positive(value: int, name: str) -> None:
    """Python treats True as the integer 1, so exclude booleans."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


def _best(popularity: Mapping[str, int], k: int) -> list[tuple[str, int]]:
    """Return the k best (term, popularity) pairs with a heap of at most k items."""
    return heapq.nsmallest(k, popularity.items(), key=lambda item: (-item[1], item[0]))


def top_search_terms(searches: Iterable[Search], k: int) -> list[str]:
    """Return the k most popular terms of the (user, term) searches, best first.

    Raise ValueError when k is not an integer of at least 1.
    """
    _check_positive(k, "k")
    # The set drops repeats, so each (user, term) pair adds exactly 1 to its term.
    popularity = Counter(term for _, term in set(searches))
    return [term for term, _ in _best(popularity, k)]


def top_search_terms_normalized(searches: Iterable[Search], k: int) -> list[str]:
    """Return the k most popular terms, best first, when case and extra spaces do not matter.

    Terms are returned in their case-folded form, with single spaces between words and no
    outer spaces. Searches whose term is blank are ignored.
    Raise ValueError when k is not an integer of at least 1.
    """
    _check_positive(k, "k")
    cleaned = ((user, " ".join(term.casefold().split())) for user, term in searches)
    return top_search_terms(((user, term) for user, term in cleaned if term), k)


def top_search_terms_sorted_input(sorted_searches: Iterable[tuple[str, str]], k: int) -> list[str]:
    """Return the k most popular terms, best first, for searches that arrive in sorted order.

    Each item is (term, user), and items arrive in ascending order. Equal items may repeat.
    Raise ValueError when an item is smaller than the one before it, or when k is not an
    integer of at least 1.
    """
    _check_positive(k, "k")
    # board holds at most k keys (-popularity, term) in ascending order, so the worst is last.
    board: list[tuple[int, str]] = []

    def finish(term: str, users: int) -> None:
        insort(board, (-users, term))
        if len(board) > k:
            board.pop()

    previous: tuple[str, str] | None = None
    users = 0
    for item in sorted_searches:
        if previous is not None:
            if item < previous:
                raise ValueError(f"{item!r} arrived after {previous!r}")
            if item == previous:
                continue
            if item[0] != previous[0]:
                finish(previous[0], users)
                users = 0
        users += 1
        previous = item
    if previous is not None:
        finish(previous[0], users)
    return [term for _, term in board]


class TrendingTerms:
    """Report the k most popular terms at any moment while searches keep arriving."""

    def __init__(self, k: int) -> None:
        """Fix k. Raise ValueError when k is not an integer of at least 1."""
        _check_positive(k, "k")
        self._k = k
        self._seen: set[Search] = set()
        self._popularity: Counter[str] = Counter()
        # The k best keys (-popularity, term) in ascending order. Popularity never falls,
        # so a term that drops off can return only when it is searched by a new user.
        self._board: list[tuple[int, str]] = []

    def record(self, user: Hashable, term: str) -> None:
        """Add one search."""
        if (user, term) in self._seen:
            return
        self._seen.add((user, term))
        old_key = (-self._popularity[term], term)
        self._popularity[term] += 1
        position = bisect_left(self._board, old_key)
        # A key that is off the board is larger than every key on it, so position is then len(board).
        if position < len(self._board):
            del self._board[position]
        insort(self._board, (-self._popularity[term], term))
        if len(self._board) > self._k:
            self._board.pop()

    def top(self) -> list[str]:
        """Return the k most popular terms so far, best first."""
        return [term for _, term in self._board]


class RecentSearchTerms:
    """Rank terms by the users who searched them during the last `window` seconds.

    A search made at time s counts at time now while now - s < window.
    Times are integers, and they never decrease from one call to the next.
    """

    def __init__(self, window: int) -> None:
        """Fix the window. Raise ValueError when it is not an integer of at least 1."""
        _check_positive(window, "window")
        self._window = window
        self._now: int | None = None
        # (user, term) -> time of the latest search, from the oldest time to the newest.
        self._latest: OrderedDict[Search, int] = OrderedDict()
        self._popularity: Counter[str] = Counter()

    def _advance(self, now: int) -> None:
        """Move the clock and drop every pair whose latest search is too old."""
        if not isinstance(now, int) or isinstance(now, bool):
            raise ValueError(f"a time must be an integer, got {now!r}")
        if self._now is not None and now < self._now:
            raise ValueError(f"time {now} comes before {self._now}")
        self._now = now
        while self._latest:
            pair, time = next(iter(self._latest.items()))
            if now - time < self._window:
                break
            del self._latest[pair]
            term = pair[1]
            self._popularity[term] -= 1
            if self._popularity[term] == 0:
                del self._popularity[term]

    def record(self, time: int, user: Hashable, term: str) -> None:
        """Add one search. Raise ValueError when time is not an integer or goes backward."""
        self._advance(time)
        pair = (user, term)
        if pair not in self._latest:
            self._popularity[term] += 1
        self._latest[pair] = time
        self._latest.move_to_end(pair)

    def top(self, k: int, now: int) -> list[str]:
        """Return the k most popular terms at time now, best first.

        Raise ValueError when k is not an integer of at least 1, or when now is not an
        integer or goes backward.
        """
        _check_positive(k, "k")
        self._advance(now)
        return [term for term, _ in _best(self._popularity, k)]


class ConcurrentSearchTerms:
    """Accept searches from many threads at once and rank all the terms on request."""

    def __init__(self) -> None:
        """Start with no searches."""
        self._locks = [threading.Lock() for _ in range(_SHARD_COUNT)]
        self._seen: list[set[Search]] = [set() for _ in range(_SHARD_COUNT)]
        self._popularity: list[Counter[str]] = [Counter() for _ in range(_SHARD_COUNT)]

    def record(self, user: Hashable, term: str) -> None:
        """Add one search. Any thread may call this at any time."""
        # One term lives in one shard, so its popularity is never split.
        shard = crc32(term.encode("utf-8", "surrogatepass")) % _SHARD_COUNT
        with self._locks[shard]:
            # The check and the update must sit under one lock.
            if (user, term) not in self._seen[shard]:
                self._seen[shard].add((user, term))
                self._popularity[shard][term] += 1

    def top(self, k: int) -> list[str]:
        """Return the k most popular terms, best first. Any thread may call this at any time.

        Raise ValueError when k is not an integer of at least 1.
        """
        _check_positive(k, "k")
        candidates: dict[str, int] = {}
        for lock, popularity in zip(self._locks, self._popularity):
            with lock:
                candidates.update(_best(popularity, k))
        return [term for term, _ in _best(candidates, k)]


def top_search_terms_sql(connection: sqlite3.Connection, k: int) -> list[str]:
    """Return the k most popular terms of the table searches(user_id, term), best first.

    Rows with a NULL user_id or a NULL term are ignored.
    Raise ValueError when k is not an integer of at least 1.
    """
    _check_positive(k, "k")  # SQLite reads a negative LIMIT as "no limit".
    rows = connection.execute(
        """
        SELECT term
        FROM searches
        WHERE term IS NOT NULL AND user_id IS NOT NULL
        GROUP BY term
        ORDER BY COUNT(DISTINCT user_id) DESC, term ASC
        LIMIT ?
        """,
        (min(k, _SQLITE_MAX_INT),),  # sqlite3 cannot bind a larger integer.
    )
    return [term for (term,) in rows]
