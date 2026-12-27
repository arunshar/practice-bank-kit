"""r007: Article voting tracker with vote flips and top-K.

ArticleVotingSystem solves the base problem and the remove_vote follow-up. The other
classes keep the same rules and change one storage choice each.
"""
from __future__ import annotations

import heapq
import threading
from bisect import bisect_left, insort
from collections import defaultdict, deque
from itertools import islice

_UP = 1
_DOWN = -1
_NO_VOTE = 0


def _check_k(k: int) -> None:
    if k < 0:
        raise ValueError("k must be at least 0")


class ArticleVotingSystem:
    """Base problem: article votes, flip history and ranking by current score."""

    # A vote costs O(1). Each top-K read scans all articles with a heap of size k.

    def __init__(self) -> None:
        self._names: dict[int, str] = {}
        self._scores: dict[int, int] = {}
        # (user_id, article_id) -> _UP or _DOWN. A missing key means "no vote".
        self._votes: dict[tuple[int, int], int] = {}
        # user_id -> article ids in flip order, oldest first.
        self._flips: defaultdict[int, list[int]] = defaultdict(list)

    def add_article(self, article_name: str) -> int:
        """Return a new unique article id."""
        article_id = len(self._names) + 1
        self._names[article_id] = article_name
        self._scores[article_id] = 0
        return article_id

    def up_vote_article(self, article_id: int, user_id: int) -> None:
        """Return nothing. Set the vote of this user to up."""
        self._set_vote(article_id, user_id, _UP)

    def down_vote_article(self, article_id: int, user_id: int) -> None:
        """Return nothing. Set the vote of this user to down."""
        self._set_vote(article_id, user_id, _DOWN)

    def remove_vote(self, article_id: int, user_id: int) -> None:
        """Return nothing. Clear the vote of this user, if there is one."""
        self._set_vote(article_id, user_id, _NO_VOTE)

    def get_most_recent_k_flips(self, user_id: int, k: int) -> list[int]:
        """Return up to k article ids that the user flipped, newest first."""
        _check_k(k)
        # .get does not create an empty list for a user who never flipped.
        flips = self._flips.get(user_id, [])
        return flips[-1:-k - 1:-1]  # touches only the last k entries

    def get_top_k(self, k: int) -> list[int]:
        """Return up to k article ids, highest score first, smaller id first on a tie."""
        _check_k(k)
        ranked = ((-score, article_id) for article_id, score in self._scores.items())
        return [article_id for _, article_id in heapq.nsmallest(k, ranked)]

    # Every vote change goes through this one transition.
    def _set_vote(self, article_id: int, user_id: int, new: int) -> None:
        if article_id not in self._scores:
            raise ValueError(f"unknown article id: {article_id}")
        key = (user_id, article_id)
        old = self._votes.get(key, _NO_VOTE)
        if new == old:
            return
        if new == _NO_VOTE:
            del self._votes[key]
        else:
            self._votes[key] = new
        self._change_score(article_id, new - old)  # +1, -1, +2 or -2
        if old != _NO_VOTE and new != _NO_VOTE:
            self._record_flip(user_id, article_id)

    def _change_score(self, article_id: int, delta: int) -> None:
        self._scores[article_id] += delta

    def _record_flip(self, user_id: int, article_id: int) -> None:
        self._flips[user_id].append(article_id)


class LastThreeFlipsVotingSystem(ArticleVotingSystem):
    """Variant 1: The same rules, but only the last three flips of a user are available."""

    # A bounded deque per user gives O(1) reads and fixed memory per user.

    def __init__(self) -> None:
        super().__init__()
        # user_id -> newest flip first. A fourth flip pushes out the oldest one.
        self._last_three: defaultdict[int, deque[int]] = defaultdict(lambda: deque(maxlen=3))

    def get_most_recent_3_flip_article(self, user_id: int) -> list[int]:
        """Return up to three article ids that the user flipped, newest first."""
        return list(self._last_three.get(user_id, ()))

    def get_most_recent_k_flips(self, user_id: int, k: int) -> list[int]:
        """Return up to k article ids, newest first, and raise ValueError when k is above 3."""
        _check_k(k)
        if k > 3:
            raise ValueError("this version keeps only the last three flips")
        return list(islice(self._last_three.get(user_id, ()), k))

    def _record_flip(self, user_id: int, article_id: int) -> None:
        self._last_three[user_id].appendleft(article_id)


class ReadHeavyVotingSystem(ArticleVotingSystem):
    """Variant 2: The same results, for many more get_top_k calls than votes."""

    # All articles stay in rank order, so a top-K read is one O(k) slice.
    # The standard library has no balanced tree. A sorted list finds a position in
    # O(log N) and then shifts up to N entries. A tree would make the write O(log N).

    def __init__(self) -> None:
        super().__init__()
        self._ranking: list[tuple[int, int]] = []  # sorted (-score, article_id)

    def add_article(self, article_name: str) -> int:
        """Return a new unique article id."""
        article_id = super().add_article(article_name)
        insort(self._ranking, (0, article_id))
        return article_id

    def get_top_k(self, k: int) -> list[int]:
        """Return up to k article ids, highest score first, smaller id first on a tie."""
        _check_k(k)
        return [article_id for _, article_id in self._ranking[:k]]

    def _change_score(self, article_id: int, delta: int) -> None:
        old_key = (-self._scores[article_id], article_id)
        del self._ranking[bisect_left(self._ranking, old_key)]
        super()._change_score(article_id, delta)
        insort(self._ranking, (-self._scores[article_id], article_id))


class StreamingVotingSystem(ArticleVotingSystem):
    """Variant 3: The same results, for votes and get_top_k calls that alternate."""

    # Each score change pushes a new heap entry, and old entries are dropped lazily.
    # Invariant: the heap holds at least one entry with the current score of every
    # article. It may also hold stale entries and repeated copies.

    def __init__(self) -> None:
        super().__init__()
        self._heap: list[tuple[int, int]] = []  # (-score, article_id)

    def add_article(self, article_name: str) -> int:
        """Return a new unique article id."""
        article_id = super().add_article(article_name)
        heapq.heappush(self._heap, (0, article_id))
        return article_id

    def get_top_k(self, k: int) -> list[int]:
        """Return up to k article ids, highest score first, smaller id first on a tie."""
        _check_k(k)
        best: list[tuple[int, int]] = []
        while self._heap and len(best) < k:
            entry = heapq.heappop(self._heap)
            negative_score, article_id = entry
            if self._scores[article_id] != -negative_score:
                continue  # stale
            # A score that left and came back has two valid copies. Equal entries
            # leave the heap next to each other, so one comparison finds the copy.
            if best and best[-1] == entry:
                continue
            best.append(entry)
        for entry in best:  # the winners are still current, so they go back
            heapq.heappush(self._heap, entry)
        return [article_id for _, article_id in best]

    def _change_score(self, article_id: int, delta: int) -> None:
        super()._change_score(article_id, delta)
        heapq.heappush(self._heap, (-self._scores[article_id], article_id))
        if len(self._heap) > 2 * len(self._scores):
            # Rebuild from the score table. This happens after at least N pushes.
            self._heap = [(-score, a) for a, score in self._scores.items()]
            heapq.heapify(self._heap)


class ThreadSafeVotingSystem(ArticleVotingSystem):
    """Follow-up 2: The same rules, for calls from several threads."""

    # One lock makes each public call a single step for the other threads.

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.Lock()

    def add_article(self, article_name: str) -> int:
        """Return a new unique article id."""
        with self._lock:
            return super().add_article(article_name)

    def up_vote_article(self, article_id: int, user_id: int) -> None:
        """Return nothing. Set the vote of this user to up."""
        with self._lock:
            super().up_vote_article(article_id, user_id)

    def down_vote_article(self, article_id: int, user_id: int) -> None:
        """Return nothing. Set the vote of this user to down."""
        with self._lock:
            super().down_vote_article(article_id, user_id)

    def remove_vote(self, article_id: int, user_id: int) -> None:
        """Return nothing. Clear the vote of this user, if there is one."""
        with self._lock:
            super().remove_vote(article_id, user_id)

    def get_most_recent_k_flips(self, user_id: int, k: int) -> list[int]:
        """Return up to k article ids that the user flipped, newest first."""
        with self._lock:
            return super().get_most_recent_k_flips(user_id, k)

    def get_top_k(self, k: int) -> list[int]:
        """Return up to k article ids, highest score first, smaller id first on a tie."""
        with self._lock:
            return super().get_top_k(k)
