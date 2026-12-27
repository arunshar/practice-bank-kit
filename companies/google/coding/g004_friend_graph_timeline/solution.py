"""g004: Friend graph with a timeline of friend and unfriend events.

Conventions used by every function in this file:

* An event is a tuple (timestamp, person_a, person_b, action).
  The action is "friend" or "unfriend". Timestamps are non-negative integers.
* People are any hashable labels. The caller says there are n people in total.
  People who never appear in the log are isolated, and they still count.
* All events that share a timestamp apply together. A query at time t sees
  every event whose timestamp is at most t.
* Friendship is a set of unordered pairs. A repeated "friend" is a no-op, and
  an "unfriend" for a pair that is not friends is a no-op. Self-pairs are ignored.
* The log does not have to arrive sorted. Ties at one timestamp keep input order.
"""

from __future__ import annotations

from bisect import bisect_right
from collections import deque
from typing import Dict, Hashable, Iterable, List, Optional, Sequence, Set, Tuple

Person = Hashable
Event = Tuple[int, Person, Person, str]
FRIEND = "friend"
UNFRIEND = "unfriend"


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _index_people(n: int, events: Iterable[Event], extra: Iterable[Person] = ()) -> Dict[Person, int]:
    """Map every person label to an integer id in [0, n)."""
    ids: Dict[Person, int] = {}
    for _, a, b, _ in events:
        for p in (a, b):
            if p not in ids:
                ids[p] = len(ids)
    for p in extra:
        if p not in ids:
            ids[p] = len(ids)
    if len(ids) > n:
        raise ValueError(f"log names {len(ids)} people but n={n}")
    return ids


def _sorted_events(events: Sequence[Event]) -> List[Event]:
    for e in events:
        if e[3] not in (FRIEND, UNFRIEND):
            raise ValueError(f"unknown action {e[3]!r}")
    # sorted() is stable, so ties keep their input order.
    return sorted(events, key=lambda e: e[0])


class DSU:
    """Union-find with union by size and path compression (add-only use)."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.components = n

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:  # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.components -= 1
        return True


class RollbackDSU:
    """Union-find with union by size, no path compression, and undo.

    find is O(log n) because union by size keeps trees shallow.
    Each union pushes one record, so rollback restores the exact old state.
    """

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.components = n
        self.history: List[Optional[Tuple[int, int]]] = []

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            self.history.append(None)
            return
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.components -= 1
        self.history.append((ra, rb))

    def snapshot(self) -> int:
        return len(self.history)

    def rollback(self, mark: int) -> None:
        while len(self.history) > mark:
            rec = self.history.pop()
            if rec is None:
                continue
            ra, rb = rec
            self.parent[rb] = rb
            self.size[ra] -= self.size[rb]
            self.components += 1


# ---------------------------------------------------------------------------
# Base problem: earliest time everyone is in one group (friend events only)
# ---------------------------------------------------------------------------


def earliest_all_connected(n: int, events: Sequence[Event]) -> Optional[int]:
    """Return the earliest timestamp at which all n people form one group.

    Only "friend" events are allowed here. Returns None if the group never
    becomes connected. With n <= 1 the group is connected from the start, so
    the answer is 0. Time O(E log E + E * alpha(n)). Space O(n + E),
    because the log is copied to sort it.
    """
    if n <= 1:
        return 0
    ordered = _sorted_events(events)
    if any(e[3] != FRIEND for e in ordered):
        raise ValueError("base problem accepts friend events only, use TimelineConnectivity")
    ids = _index_people(n, ordered)
    dsu = DSU(n)
    for t, a, b, _ in ordered:
        if a != b:
            dsu.union(ids[a], ids[b])
            if dsu.components == 1:
                return t
    return None


# ---------------------------------------------------------------------------
# Follow-ups 1 and 2: offline connectivity with friend and unfriend events
# ---------------------------------------------------------------------------


class TimelineConnectivity:
    """Offline dynamic connectivity over a friend/unfriend log.

    Snapshot i is the graph after every event with timestamp times[i].
    Each friendship is alive on a half-open range of snapshots [l, r).
    A segment tree over snapshot indices stores each range on O(log m) nodes.
    A DFS over the tree unions edges on the way down and rolls them back on
    the way up, so each leaf sees exactly the edges alive at that snapshot.

    Build plus one sweep costs O((E log m + m + Q) log n) time.
    """

    def __init__(self, n: int, events: Sequence[Event]) -> None:
        self.n = n
        ordered = _sorted_events(events)
        self.ids = _index_people(n, ordered)
        self.times: List[int] = sorted({e[0] for e in ordered})
        m = len(self.times)
        self.m = m
        snap_of = {t: i for i, t in enumerate(self.times)}

        # Turn the log into alive intervals [l, r) in snapshot indices.
        open_since: Dict[Tuple[int, int], int] = {}
        self.intervals: List[Tuple[int, int, int, int]] = []  # (l, r, u, v)
        for t, a, b, action in ordered:
            if a == b:
                continue
            u, v = self.ids[a], self.ids[b]
            key = (min(u, v), max(u, v))
            s = snap_of[t]
            if action == FRIEND:
                open_since.setdefault(key, s)
            elif key in open_since:
                l = open_since.pop(key)
                if l < s:  # friend and unfriend at the same time cancel out
                    self.intervals.append((l, s, key[0], key[1]))
        for key, l in open_since.items():
            self.intervals.append((l, m, key[0], key[1]))

        self._tree: List[List[Tuple[int, int]]] = [[] for _ in range(4 * max(m, 1))]
        for l, r, u, v in self.intervals:
            self._insert(1, 0, m, l, r, (u, v))

    def _insert(self, node: int, lo: int, hi: int, l: int, r: int, edge: Tuple[int, int]) -> None:
        if r <= lo or hi <= l:
            return
        if l <= lo and hi <= r:
            self._tree[node].append(edge)
            return
        mid = (lo + hi) // 2
        self._insert(2 * node, lo, mid, l, r, edge)
        self._insert(2 * node + 1, mid, hi, l, r, edge)

    def _sweep(self, leaf_queries: Dict[int, List[Tuple[int, int, int]]], out: List[bool]) -> List[int]:
        """DFS the segment tree. Returns the component count at each snapshot."""
        counts = [self.n] * self.m
        if self.m == 0:
            return counts
        dsu = RollbackDSU(self.n)
        # Iterative DFS so deep timelines do not hit the recursion limit.
        stack: List[Tuple[int, int, int, int]] = [(1, 0, self.m, -1)]
        while stack:
            node, lo, hi, mark = stack.pop()
            if mark >= 0:  # post-visit: undo this node's unions
                dsu.rollback(mark)
                continue
            mark = dsu.snapshot()
            for u, v in self._tree[node]:
                dsu.union(u, v)
            stack.append((node, lo, hi, mark))
            if hi - lo == 1:
                counts[lo] = dsu.components
                for qi, x, y in leaf_queries.get(lo, ()):
                    out[qi] = dsu.find(x) == dsu.find(y)
            else:
                mid = (lo + hi) // 2
                stack.append((2 * node + 1, mid, hi, -1))
                stack.append((2 * node, lo, mid, -1))
        return counts

    def snapshot_index(self, t: int) -> int:
        """Snapshot that a query at time t sees, or -1 before any event."""
        return bisect_right(self.times, t) - 1

    def are_connected_at(self, queries: Sequence[Tuple[int, Person, Person]]) -> List[bool]:
        """Answer "are X and Y in the same group at time t?" for each query.

        Two people are friends through some chain when they share a component.
        A person always reaches themself. Unknown labels count as isolated
        people, as long as the total stays within n.
        """
        out = [False] * len(queries)
        leaf_queries: Dict[int, List[Tuple[int, int, int]]] = {}
        extra_ids = dict(self.ids)
        for qi, (t, x, y) in enumerate(queries):
            for p in (x, y):
                if p not in extra_ids:
                    extra_ids[p] = len(extra_ids)
                    if len(extra_ids) > self.n:
                        raise ValueError("query names more than n people")
            if x == y:
                out[qi] = True
                continue
            s = self.snapshot_index(t)
            if s < 0:
                continue  # empty graph, distinct people are not connected
            if extra_ids[x] >= len(self.ids) or extra_ids[y] >= len(self.ids):
                continue  # someone with no events is isolated
            leaf_queries.setdefault(s, []).append((qi, extra_ids[x], extra_ids[y]))
        self._sweep(leaf_queries, out)
        return out

    def components_timeline(self) -> List[Tuple[int, int]]:
        """Return (timestamp, number of groups) after each distinct timestamp."""
        counts = self._sweep({}, [])
        return list(zip(self.times, counts))

    def earliest_all_connected(self, stable: bool = False) -> Optional[int]:
        """Earliest timestamp with one group.

        stable=False returns the first moment everyone is connected.
        stable=True returns the earliest moment after which everyone stays
        connected until the end of the log. Returns None if neither exists.
        """
        if self.n <= 1:
            return 0
        timeline = self.components_timeline()
        if not stable:
            for t, c in timeline:
                if c == 1:
                    return t
            return None
        answer: Optional[int] = None
        for t, c in reversed(timeline):
            if c != 1:
                break
            answer = t
        return answer


# ---------------------------------------------------------------------------
# Graph snapshots for follow-ups 3 and 4
# ---------------------------------------------------------------------------


def snapshot_graph(n: int, events: Sequence[Event], at_time: Optional[int] = None) -> Tuple[List[Set[int]], Dict[Person, int]]:
    """Adjacency sets of the graph after all events with timestamp <= at_time.

    at_time=None means the end of the log.
    """
    ordered = _sorted_events(events)
    ids = _index_people(n, ordered)
    adj: List[Set[int]] = [set() for _ in range(n)]
    for t, a, b, action in ordered:
        if at_time is not None and t > at_time:
            break
        if a == b:
            continue
        u, v = ids[a], ids[b]
        if action == FRIEND:
            adj[u].add(v)
            adj[v].add(u)
        else:
            adj[u].discard(v)
            adj[v].discard(u)
    return adj, ids


def _bfs(adj: List[Set[int]], src: int) -> List[int]:
    dist = [-1] * len(adj)
    dist[src] = 0
    q = deque([src])
    while q:
        u = q.popleft()
        for w in adj[u]:
            if dist[w] < 0:
                dist[w] = dist[u] + 1
                q.append(w)
    return dist


def max_friend_hops(n: int, events: Sequence[Event], source: Optional[Person] = None,
                    at_time: Optional[int] = None) -> int:
    """Follow-up 3: the largest number of hops needed to reach a friend.

    With a source, return its eccentricity inside its own group: the largest
    BFS distance to anyone it can reach. Without a source, return the largest
    such distance over all reachable pairs (the max diameter over the groups).
    Unreachable pairs are ignored. Time O(V + E) with a source, O(V(V + E)) without.
    """
    adj, ids = snapshot_graph(n, events, at_time)
    if source is not None:
        if source not in ids:
            return 0  # an isolated person reaches no one
        return max(_bfs(adj, ids[source]))
    best = 0
    for s in range(n):
        best = max(best, max(_bfs(adj, s)))
    return best


def _diameter_if_connected(adj: List[Set[int]]) -> Optional[int]:
    """Diameter of the graph, or None when it is disconnected."""
    best = 0
    for s in range(len(adj)):
        d = _bfs(adj, s)
        if min(d) < 0:
            return None
        best = max(best, max(d))
    return best


def earliest_connected_within_k(n: int, events: Sequence[Event], k: int) -> Optional[int]:
    """Follow-up 4: earliest timestamp after which everyone is connected and
    every pair is at most k hops apart.

    Friend-only log: adding an edge never disconnects the graph and never
    makes a distance longer, so the condition is monotone over snapshots.
    Binary search over snapshots, with an all-pairs BFS check per probe.
    Time O(log m * n(n + E)).

    Log with unfriends: the condition is no longer monotone, so the answer is
    the start of the final run of good snapshots. A backward scan checks each
    snapshot. Time O(m * n(n + E)).
    """
    if n <= 1:
        return 0
    ordered = _sorted_events(events)
    ids = _index_people(n, ordered)
    times = sorted({e[0] for e in ordered})
    if not times:
        return None

    # Build every snapshot's adjacency lazily by replaying the log in order.
    def adjacency_at(idx: int) -> List[Set[int]]:
        return snapshot_graph(n, ordered, times[idx])[0]

    def good(idx: int) -> bool:
        d = _diameter_if_connected(adjacency_at(idx))
        return d is not None and d <= k

    if all(e[3] == FRIEND for e in ordered):
        lo, hi = 0, len(times)  # first good index in [lo, hi)
        while lo < hi:
            mid = (lo + hi) // 2
            if good(mid):
                hi = mid
            else:
                lo = mid + 1
        return times[lo] if lo < len(times) else None

    # Non-monotone case: replay forward once and record which snapshots are good.
    adj: List[Set[int]] = [set() for _ in range(n)]
    flags: List[bool] = []
    i = 0
    for t in times:
        while i < len(ordered) and ordered[i][0] == t:
            _, a, b, action = ordered[i]
            i += 1
            if a == b:
                continue
            u, v = ids[a], ids[b]
            if action == FRIEND:
                adj[u].add(v)
                adj[v].add(u)
            else:
                adj[u].discard(v)
                adj[v].discard(u)
        d = _diameter_if_connected(adj)
        flags.append(d is not None and d <= k)
    answer: Optional[int] = None
    for idx in range(len(times) - 1, -1, -1):
        if not flags[idx]:
            break
        answer = times[idx]
    return answer
