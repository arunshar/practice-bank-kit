"""g017: Active communication top users and the most-active-user API.

Base problem:
    rank_users(pairs) counts how many accepted pairs touch each user and
    returns (user, count) tuples ordered by count descending, then user id
    ascending.

Variant and follow-ups:
    ActivityTracker keeps an undirected graph of distinct contacts.
    register(a, b) costs expected O(1), most_active_user() costs O(1),
    and top_k(k) reads the K most active users for any K that the caller
    chooses at query time.

Tie rule used everywhere: a higher count wins, and on equal counts the
smaller user id wins. This was the stated assumption in question.md.
"""

from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Optional, Set, Tuple, Union

User = str
PairInput = Union[str, Tuple[User, User]]


def parse_pair(item: PairInput) -> Tuple[User, User]:
    """Turn "A-B" or ("A", "B") into a stripped (a, b) tuple."""
    if isinstance(item, str):
        parts = item.split("-")
        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            raise ValueError(f"malformed pair: {item!r}")
        return parts[0].strip(), parts[1].strip()
    a, b = item
    return a.strip(), b.strip()


def normalize(a: User, b: User) -> Tuple[User, User]:
    """Undirected edge key, so A-B and B-A map to the same tuple."""
    return (a, b) if a <= b else (b, a)


def rank_users(
    pairs: Iterable[PairInput],
    *,
    dedupe: bool = False,
    allow_self: bool = False,
) -> List[Tuple[User, int]]:
    """Base problem: count active communications and sort users by count.

    dedupe=False counts every pair. dedupe=True counts each undirected pair once.
    allow_self=False ignores A-A. allow_self=True adds one to A for A-A.
    A user who appears only in ignored pairs is not listed.
    Time O(P + U log U), space O(U), plus O(E) for the edge set when dedupe=True.
    """
    counts = rank_users_unsorted(pairs, dedupe=dedupe, allow_self=allow_self)
    return sorted(counts, key=lambda kv: (-kv[1], kv[0]))


def top_k_users(
    pairs: Iterable[PairInput],
    k: int,
    *,
    dedupe: bool = False,
    allow_self: bool = False,
) -> List[Tuple[User, int]]:
    """Follow-up: offline top K with a size-K heap, O(P + U log K)."""
    if k <= 0:
        return []
    counts = rank_users_unsorted(pairs, dedupe=dedupe, allow_self=allow_self)
    # nsmallest on (-count, user) keeps only K items in its heap.
    return heapq.nsmallest(k, counts, key=lambda kv: (-kv[1], kv[0]))


def rank_users_unsorted(
    pairs: Iterable[PairInput], *, dedupe: bool, allow_self: bool
) -> List[Tuple[User, int]]:
    """Counting pass shared by rank_users and top_k_users, without the sort."""
    counts: Dict[User, int] = {}
    seen: Set[Tuple[User, User]] = set()
    for item in pairs:
        a, b = parse_pair(item)
        if a == b and not allow_self:
            continue
        if dedupe:
            key = normalize(a, b)
            if key in seen:
                continue
            seen.add(key)
        counts[a] = counts.get(a, 0) + 1
        if b != a:
            counts[b] = counts.get(b, 0) + 1
    return list(counts.items())


class ActivityTracker:
    """Most-active-user API over distinct undirected contacts.

    Data kept in sync:
      edges   set of normalized edges, so repeats change nothing
      count   user -> number of distinct contacts
      order   all users sorted by count descending (ties inside a count
              block are in arbitrary order)
      pos     user -> index in order
      head    count -> first index of that count's block in order
      size    count -> number of users with that count
      best    cached most active user (higher count, then smaller id)

    Counts only rise by exactly 1, so one swap moves a user from the front
    of block c into the back of block c + 1. That makes every update O(1).
    """

    def __init__(self, allow_self: bool = False) -> None:
        self.allow_self = allow_self
        self.edges: Set[Tuple[User, User]] = set()
        self.count: Dict[User, int] = {}
        self.order: List[User] = []
        self.pos: Dict[User, int] = {}
        self.head: Dict[int, int] = {}
        self.size: Dict[int, int] = {}
        self.best: Optional[User] = None

    # ----- internal helpers -------------------------------------------------
    def _add_user(self, u: User) -> None:
        """Append a new user with count 0 at the tail (0 is the lowest block)."""
        self.count[u] = 0
        self.pos[u] = len(self.order)
        self.order.append(u)
        if self.size.get(0, 0) == 0:
            self.head[0] = len(self.order) - 1
        self.size[0] = self.size.get(0, 0) + 1

    def _increment(self, u: User) -> None:
        """Raise u's count by 1 in O(1) and keep order, head, size and best valid."""
        if u not in self.count:
            self._add_user(u)
        c = self.count[u]
        p = self.pos[u]
        q = self.head[c]  # front of block c, the boundary with block c + 1
        other = self.order[q]
        self.order[p], self.order[q] = other, u
        self.pos[other], self.pos[u] = p, q
        # u leaves block c from its front.
        self.size[c] -= 1
        if self.size[c] == 0:
            del self.size[c]
            del self.head[c]
        else:
            self.head[c] = q + 1
        # u joins block c + 1 at its back (index q).
        if self.size.get(c + 1, 0) == 0:
            self.head[c + 1] = q
            self.size[c + 1] = 1
        else:
            self.size[c + 1] += 1
        self.count[u] = c + 1
        self._update_best(u)

    def _update_best(self, u: User) -> None:
        """Only an endpoint whose count just rose can replace the cached winner."""
        if self.best is None:
            self.best = u
            return
        cu, cb = self.count[u], self.count[self.best]
        if cu > cb or (cu == cb and u < self.best):
            self.best = u

    # ----- public API -------------------------------------------------------
    def register(self, a: User, b: User) -> bool:
        """Record a message between a and b. Returns True when a new contact formed."""
        if a == b and not self.allow_self:
            return False
        key = normalize(a, b)
        if key in self.edges:
            return False
        self.edges.add(key)
        self._increment(a)
        if b != a:
            self._increment(b)
        return True

    def most_active_user(self) -> Optional[User]:
        """O(1). Returns None before any accepted registration."""
        return self.best

    def contacts(self, u: User) -> int:
        """Distinct contact count for u (0 for an unknown user)."""
        return self.count.get(u, 0)

    def top_k(self, k: int) -> List[Tuple[User, int]]:
        """Top K users for any K, ordered by count desc then user id asc.

        Walks count blocks from the front of order. Full blocks are sorted
        and the last, partial block uses a size-limited heap.
        Cost O(K log K + B log K), where B is the size of the boundary block.
        """
        if k <= 0:
            return []
        out: List[Tuple[User, int]] = []
        i = 0
        n = len(self.order)
        while i < n and len(out) < k:
            c = self.count[self.order[i]]
            block = self.order[self.head[c] : self.head[c] + self.size[c]]
            need = k - len(out)
            chosen = sorted(block) if len(block) <= need else heapq.nsmallest(need, block)
            out.extend((u, c) for u in chosen)
            i = self.head[c] + self.size[c]
        return out

    def top_k_any_order(self, k: int) -> List[User]:
        """O(K) read when ties may come back in any order."""
        return self.order[: max(0, k)]


__all__ = [
    "parse_pair",
    "normalize",
    "rank_users",
    "top_k_users",
    "ActivityTracker",
]
