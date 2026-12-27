"""g039: Highest-rated similar movie.

Movies are ids 0..k-1 with ratings[i]. Similarity edges are undirected and
transitive, so a movie's similar set is its connected component minus itself.
Ties on rating go to the smaller movie id. A query with no similar movie
returns None.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Edge = Tuple[int, int]


def _key(ratings: Sequence[float], m: int) -> Tuple[float, int]:
    """Sort key where smaller means better: higher rating, then smaller id."""
    return (-ratings[m], m)


def _build_adjacency(k: int, edges: Iterable[Edge]) -> List[List[int]]:
    adj: List[List[int]] = [[] for _ in range(k)]
    for a, b in edges:
        if a == b:
            continue  # a self-loop adds no similarity
        adj[a].append(b)
        adj[b].append(a)
    return adj


def highest_rated_similar(
    ratings: Sequence[float], edges: Iterable[Edge], query: int
) -> Optional[int]:
    """Base problem with one query: BFS from the query, O(V + E) time.

    BFS is iterative so a long chain of similar movies cannot overflow the stack.
    """
    adj = _build_adjacency(len(ratings), edges)
    seen = {query}
    queue = deque([query])
    best: Optional[int] = None
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v in seen:
                continue
            seen.add(v)
            queue.append(v)
            if best is None or _key(ratings, v) < _key(ratings, best):
                best = v
    return best


def top_k_similar(
    ratings: Sequence[float], edges: Iterable[Edge], query: int, k_top: int
) -> List[int]:
    """Variant: the top k_top similar movies, best first.

    One BFS plus a size-k_top heap gives O(V + E + V log k_top) time.
    The heap holds the current best k_top and evicts the worst on overflow.
    """
    if k_top <= 0:
        return []
    adj = _build_adjacency(len(ratings), edges)
    seen = {query}
    queue = deque([query])
    # Store (rating, -id) so the heap root is the worst kept movie.
    heap: List[Tuple[float, int]] = []
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v in seen:
                continue
            seen.add(v)
            queue.append(v)
            item = (ratings[v], -v)
            if len(heap) < k_top:
                heapq.heappush(heap, item)
            elif item > heap[0]:
                heapq.heapreplace(heap, item)
    return [-neg_id for _, neg_id in sorted(heap, reverse=True)]


def highest_rated_direct_neighbor(
    ratings: Sequence[float], edges: Iterable[Edge], query: int
) -> Optional[int]:
    """Variant: similarity is NOT transitive, so only direct neighbors count."""
    best: Optional[int] = None
    for a, b in edges:
        if a == b:
            continue
        other = b if a == query else a if b == query else None
        if other is None:
            continue
        if best is None or _key(ratings, other) < _key(ratings, best):
            best = other
    return best


class SimilarMovieIndex:
    """Many queries and online edge additions, using union-find.

    Each root keeps the best two movies of its component. The answer for a query
    is the best movie unless that movie is the query, in which case it is the
    second best. Union by size plus path compression gives near O(1) amortized
    cost per union and per query.
    """

    def __init__(self, ratings: Sequence[float], edges: Iterable[Edge] = ()) -> None:
        self.ratings = list(ratings)
        n = len(self.ratings)
        self.parent = list(range(n))
        self.size = [1] * n
        # top2[root] holds up to two movie ids, best first.
        self.top2: List[List[int]] = [[i] for i in range(n)]
        for a, b in edges:
            self.add_similarity(a, b)

    def _find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:  # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def _merge_top2(self, a: List[int], b: List[int]) -> List[int]:
        merged = sorted(set(a) | set(b), key=lambda m: _key(self.ratings, m))
        return merged[:2]

    def add_similarity(self, a: int, b: int) -> None:
        ra, rb = self._find(a), self._find(b)
        if ra == rb:
            return
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.top2[ra] = self._merge_top2(self.top2[ra], self.top2[rb])
        self.top2[rb] = []

    def query(self, movie: int) -> Optional[int]:
        top = self.top2[self._find(movie)]
        for m in top:
            if m != movie:
                return m
        return None


class StaticComponentIndex:
    """Many queries on a fixed graph: label components once, then answer in O(1).

    This is the "DP over components" answer. Every movie in one component shares
    the same subproblem, so the component's best two are computed once and
    reused for every query in it.
    """

    def __init__(self, ratings: Sequence[float], edges: Iterable[Edge]) -> None:
        self.ratings = list(ratings)
        n = len(self.ratings)
        adj = _build_adjacency(n, edges)
        self.comp = [-1] * n
        self.top2: List[List[int]] = []
        for start in range(n):
            if self.comp[start] != -1:
                continue
            cid = len(self.top2)
            members: List[int] = []
            self.comp[start] = cid
            stack = [start]
            while stack:
                u = stack.pop()
                members.append(u)
                for v in adj[u]:
                    if self.comp[v] == -1:
                        self.comp[v] = cid
                        stack.append(v)
            members.sort(key=lambda m: _key(self.ratings, m))
            self.top2.append(members[:2])

    def query(self, movie: int) -> Optional[int]:
        for m in self.top2[self.comp[movie]]:
            if m != movie:
                return m
        return None


def best_per_movie(ratings: Sequence[float], edges: Iterable[Edge]) -> Dict[int, Optional[int]]:
    """Convenience: the answer for every movie at once, O(V + E + V log V) worst case."""
    idx = StaticComponentIndex(ratings, edges)
    return {m: idx.query(m) for m in range(len(ratings))}


if __name__ == "__main__":
    r = [2.0, 3.5, 4.0, 1.0, 5.0]
    e = [(0, 1), (1, 2), (3, 4)]
    print(highest_rated_similar(r, e, 0))  # 2
    print(top_k_similar(r, e, 0, 2))  # [2, 1]
    print(SimilarMovieIndex(r, e).query(4))  # 3
