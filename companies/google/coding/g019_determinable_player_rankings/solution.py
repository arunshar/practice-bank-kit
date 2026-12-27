"""g019: players whose rankings can be determined from match results.

Players are nodes and a result (winner, loser) is a directed edge winner -> loser.
A player is determinable when the number of players it beats plus the number of
players that beat it, both under transitive closure, equals N - 1.

The closure uses Python integers as bitsets. Bit j of beats[v] is set when v is
inferred to beat player j. Processing nodes in reverse topological order lets
each node OR in the sets of its direct losers, so the closure takes O(N + M)
bitset operations, which is O(N * (N + M) / w) word operations.
"""

from __future__ import annotations

from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

Result = Tuple[int, int]


class ContradictionError(ValueError):
    """Raised when the results contain a cycle (some player beats itself)."""


def _adjacency(n: int, results: Iterable[Result]) -> List[List[int]]:
    """Build 0-indexed adjacency lists winner -> loser, dropping duplicates."""
    adj: List[set] = [set() for _ in range(n)]
    for winner, loser in results:
        if not (1 <= winner <= n and 1 <= loser <= n):
            raise ValueError(f"player id out of range: {(winner, loser)}")
        if winner == loser:
            raise ContradictionError(f"player {winner} cannot beat itself")
        adj[winner - 1].add(loser - 1)
    return [sorted(s) for s in adj]


def _topological_order(n: int, adj: List[List[int]]) -> Optional[List[int]]:
    """Kahn's algorithm. Returns None when the graph has a cycle."""
    indeg = [0] * n
    for u in range(n):
        for v in adj[u]:
            indeg[v] += 1
    queue = deque(u for u in range(n) if indeg[u] == 0)
    order: List[int] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return order if len(order) == n else None


def closure(n: int, results: Iterable[Result]) -> Tuple[List[int], List[int]]:
    """Return (beats, beaten_by) bitsets for 0-indexed players.

    beats[v] has bit j set when v is inferred to beat j.
    beaten_by[v] has bit j set when j is inferred to beat v.
    Raises ContradictionError when the results contain a cycle.
    """
    adj = _adjacency(n, results)
    order = _topological_order(n, adj)
    if order is None:
        raise ContradictionError("results contain a cycle")
    beats = [0] * n
    for u in reversed(order):  # losers are finished before their winners
        mask = 0
        for v in adj[u]:
            mask |= (1 << v) | beats[v]
        beats[u] = mask
    beaten_by = [0] * n
    for u in order:  # winners are finished before their losers
        for v in adj[u]:
            beaten_by[v] |= (1 << u) | beaten_by[u]
    return beats, beaten_by


def determinable_players(n: int, results: Iterable[Result]) -> List[int]:
    """Base problem: sorted 1-indexed IDs of players with a determinable rank."""
    beats, beaten_by = closure(n, results)
    return [
        v + 1
        for v in range(n)
        if bin(beats[v]).count("1") + bin(beaten_by[v]).count("1") == n - 1
    ]


def determinable_ranks(n: int, results: Iterable[Result]) -> List[Tuple[int, int]]:
    """Variant A: (player_id, rank) for each determinable player, rank 1 = strongest."""
    beats, beaten_by = closure(n, results)
    out: List[Tuple[int, int]] = []
    for v in range(n):
        above = bin(beaten_by[v]).count("1")
        if above + bin(beats[v]).count("1") == n - 1:
            out.append((v + 1, above + 1))
    return out


def full_ranking(n: int, results: Iterable[Result]) -> Optional[List[int]]:
    """Variant B: the complete order strongest first, or None if it is not fixed.

    The order is fixed exactly when the topological order is unique, which is
    the same as every player being determinable.
    """
    ranks = determinable_ranks(n, results)
    if len(ranks) != n:
        return None
    ordered = [0] * n
    for player, rank in ranks:
        ordered[rank - 1] = player
    return ordered


def has_contradiction(n: int, results: Iterable[Result]) -> bool:
    """Variant C: True when the results imply some player beats itself."""
    try:
        adj = _adjacency(n, results)
    except ContradictionError:
        return True
    return _topological_order(n, adj) is None


def determinable_floyd_bitset(n: int, results: Iterable[Result]) -> List[int]:
    """Alternative closure: Floyd-Warshall on bitsets, O(N^2) bitset operations.

    It does not need a topological order, so it is the simplest code to write
    on a whiteboard. Bit i of beaten_by is derived from the final beats rows.
    """
    beats = [0] * n
    for winner, loser in results:
        beats[winner - 1] |= 1 << (loser - 1)
    for k in range(n):
        bit_k = 1 << k
        row_k = beats[k]
        for i in range(n):
            if beats[i] & bit_k:
                beats[i] |= row_k
    beaten_by = [0] * n
    for i in range(n):
        row = beats[i]
        while row:
            low = row & -row
            beaten_by[low.bit_length() - 1] |= 1 << i
            row ^= low
    return [
        v + 1
        for v in range(n)
        if bin(beats[v]).count("1") + bin(beaten_by[v]).count("1") == n - 1
    ]


class IncrementalRanking:
    """Follow-up 3: add results one at a time and query the determinable count.

    Each add costs O(N) bitset operations. Adding (a, b) gives every player that
    is a or beats a the new losers {b} plus everything b beats.
    """

    def __init__(self, n: int) -> None:
        self.n = n
        self.beats = [0] * n
        self.beaten_by = [0] * n

    def add(self, winner: int, loser: int) -> None:
        a, b = winner - 1, loser - 1
        if a == b or (self.beats[b] >> a) & 1:
            raise ContradictionError(f"result {(winner, loser)} creates a cycle")
        new_losers = (1 << b) | self.beats[b]
        new_winners = (1 << a) | self.beaten_by[a]
        w = new_winners
        while w:
            low = w & -w
            self.beats[low.bit_length() - 1] |= new_losers
            w ^= low
        x = new_losers
        while x:
            low = x & -x
            self.beaten_by[low.bit_length() - 1] |= new_winners
            x ^= low

    def determinable(self) -> List[int]:
        n = self.n
        return [
            v + 1
            for v in range(n)
            if bin(self.beats[v]).count("1") + bin(self.beaten_by[v]).count("1")
            == n - 1
        ]


def solve(text: str) -> str:
    """Practice-page I/O: parse "N M" plus M result lines, return two output lines."""
    tokens = text.split()
    n, m = int(tokens[0]), int(tokens[1])
    nums: Sequence[int] = list(map(int, tokens[2 : 2 + 2 * m]))
    results = [(nums[2 * i], nums[2 * i + 1]) for i in range(m)]
    ids = determinable_players(n, results)
    return f"{len(ids)}\n{' '.join(map(str, ids))}"


if __name__ == "__main__":  # pragma: no cover
    import sys

    print(solve(sys.stdin.read()))
