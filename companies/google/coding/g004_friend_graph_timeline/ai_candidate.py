"""Friend graph over a timeline of friend and unfriend events.

Events are tuples (timestamp, person_a, person_b, action), where action is
"friend" or "unfriend". The caller gives the total number of people n. All
events at one timestamp apply together, and a query at time t sees every event
with timestamp <= t. Friendships are unordered pairs, so repeats are no-ops.

Contents:
    earliest_all_connected       base problem, union-find over a sorted log
    TimelineConnectivity         offline dynamic connectivity (segment tree on time
                                 plus a rollback union-find)
    max_friend_hops              BFS eccentricity or largest finite distance
    earliest_connected_within_k  connected with diameter at most k
"""

from __future__ import annotations

from bisect import bisect_left
from collections import deque
from typing import Dict, Hashable, Iterable, List, Optional, Sequence, Set, Tuple

Person = Hashable
Event = Tuple[int, Person, Person, str]
FRIEND = "friend"
UNFRIEND = "unfriend"


def _index_people(n: int, events: Iterable[Event], extra: Iterable[Person] = ()) -> Dict[Person, int]:
    """Assign each person label a dense integer id in [0, n)."""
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
    return sorted(events, key=lambda e: e[0])


class DSU:
    """Union-find with union by size and path compression."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.components = n

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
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
    """Union-find with union by size and undo support.

    No path compression, so every union changes a constant number of fields
    and rollback can restore the previous state. find runs in O(log n).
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
            _, rb = rec
            self.parent[rb] = rb
            self.components += 1


def earliest_all_connected(n: int, events: Sequence[Event]) -> Optional[int]:
    """Earliest timestamp at which all n people are in one group.

    Accepts friend events only. Returns None if that never happens, and 0 when
    n <= 1. Time O(E log E + E * alpha(n)), space O(n).
    """
    if n <= 1:
        return 0
    ordered = _sorted_events(events)
    if any(e[3] != FRIEND for e in ordered):
        raise ValueError("base problem accepts friend events only, use TimelineConnectivity")
    ids = _index_people(n, ordered)
    dsu = DSU(len(ids))
    for t, a, b, _ in ordered:
        if a == b:
            continue
        dsu.union(ids[a], ids[b])
        if dsu.components == 1:
            return t
    return None


class TimelineConnectivity:
    """Offline dynamic connectivity over a friend/unfriend log.

    Snapshot i is the graph after all events at times[i]. Every friendship is
    alive on a half-open range [l, r) of snapshot indices. The ranges live on a
    segment tree over snapshots, and a DFS with a rollback union-find visits
    each leaf with exactly the edges alive there.

    Time O((E log m + m + Q) log n) for the build plus one sweep.
    """

    def __init__(self, n: int, events: Sequence[Event]) -> None:
        self.n = n
        ordered = _sorted_events(events)
        self.ids = _index_people(n, ordered)
        self.times: List[int] = sorted({e[0] for e in ordered})
        self.m = len(self.times)
        snap_of = {t: i for i, t in enumerate(self.times)}

        open_since: Dict[Tuple[int, int], int] = {}
        self.intervals: List[Tuple[int, int, int, int]] = []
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
                if l < s:
                    self.intervals.append((l, s, key[0], key[1]))
        for key, l in open_since.items():
            self.intervals.append((l, self.m, key[0], key[1]))

        self._tree: List[List[Tuple[int, int]]] = [[] for _ in range(4 * max(self.m, 1))]
        for l, r, u, v in self.intervals:
            self._insert(1, 0, self.m, l, r, (u, v))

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
        """Iterative DFS over the segment tree. Returns the group count per snapshot."""
        counts = [self.n] * self.m
        if self.m == 0:
            return counts
        dsu = RollbackDSU(self.n)
        stack: List[Tuple[int, int, int, int]] = [(1, 0, self.m, -1)]
        while stack:
            node, lo, hi, mark = stack.pop()
            if mark >= 0:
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
        """Index of the snapshot a query at time t sees, or -1 before any event."""
        return bisect_left(self.times, t) - 1

    def are_connected_at(self, queries: Sequence[Tuple[int, Person, Person]]) -> List[bool]:
        """For each (t, x, y), report whether x and y share a group at time t."""
        out = [False] * len(queries)
        leaf_queries: Dict[int, List[Tuple[int, int, int]]] = {}
        known = dict(self.ids)
        for qi, (t, x, y) in enumerate(queries):
            for p in (x, y):
                if p not in known:
                    known[p] = len(known)
                    if len(known) > self.n:
                        raise ValueError("query names more than n people")
            if x == y:
                out[qi] = True
                continue
            s = self.snapshot_index(t)
            if s < 0:
                continue
            if known[x] >= len(self.ids) or known[y] >= len(self.ids):
                continue
            leaf_queries.setdefault(s, []).append((qi, known[x], known[y]))
        self._sweep(leaf_queries, out)
        return out

    def components_timeline(self) -> List[Tuple[int, int]]:
        """(timestamp, number of groups) after each distinct timestamp."""
        return list(zip(self.times, self._sweep({}, [])))

    def earliest_all_connected(self, stable: bool = False) -> Optional[int]:
        """First timestamp with one group, or with stable=True the start of the
        final stretch in which everyone stays in one group. None if no such time."""
        if self.n <= 1:
            return 0
        timeline = self.components_timeline()
        if not stable:
            return next((t for t, c in timeline if c == 1), None)
        answer: Optional[int] = None
        for t, c in reversed(timeline):
            if c != 1:
                break
            answer = t
        return answer


def snapshot_graph(n: int, events: Sequence[Event], at_time: Optional[int] = None) -> Tuple[List[Set[int]], Dict[Person, int]]:
    """Adjacency sets after every event with timestamp <= at_time (None means all)."""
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
    """Largest number of hops to reach a friend.

    With a source: the source's eccentricity inside its own group. Without one:
    the largest finite distance over all pairs. Unreachable pairs are ignored.
    """
    adj, ids = snapshot_graph(n, events, at_time)
    if source is not None:
        if source not in ids:
            return 0
        return max(_bfs(adj, ids[source]))
    return max((max(_bfs(adj, s)) for s in range(n)), default=0)


def _diameter_if_connected(adj: List[Set[int]]) -> Optional[int]:
    best = 0
    for s in range(len(adj)):
        d = _bfs(adj, s)
        if min(d) < 0:
            return None
        best = max(best, max(d))
    return best


def earliest_connected_within_k(n: int, events: Sequence[Event], k: int) -> Optional[int]:
    """Earliest timestamp after which everyone is connected and every pair is
    at most k hops apart.

    Friend-only logs are monotone, so binary search over snapshots works. With
    unfriend events the answer is the start of the final run of good snapshots.
    """
    if n <= 1:
        return 0
    ordered = _sorted_events(events)
    ids = _index_people(n, ordered)
    times = sorted({e[0] for e in ordered})
    if not times:
        return None

    def good_at(idx: int) -> bool:
        d = _diameter_if_connected(snapshot_graph(n, ordered, times[idx])[0])
        return d is not None and d <= k

    if all(e[3] == FRIEND for e in ordered):
        lo, hi = 0, len(times)
        while lo < hi:
            mid = (lo + hi) // 2
            if good_at(mid):
                hi = mid
            else:
                lo = mid + 1
        return times[lo] if lo < len(times) else None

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
