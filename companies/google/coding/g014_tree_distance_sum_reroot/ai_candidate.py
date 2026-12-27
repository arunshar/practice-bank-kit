"""Sum of distances in a tree (unit and weighted), using two-pass re-rooting DP.

The tree is rooted at node 0. A BFS order drives both passes, so there is no
recursion and a long chain cannot overflow the call stack. Total time is O(n).
"""

from __future__ import annotations

from typing import List, Sequence, Tuple


def _bfs_order(n: int, adj: List[List[Tuple[int, int]]]) -> Tuple[List[int], List[int], List[int]]:
    """Root the tree at node 0 and return (order, parent, parent_weight).

    Parents always appear before their children in the returned order.
    """
    parent = [-1] * n
    pw = [0] * n
    seen = [False] * n
    seen[0] = True
    order: List[int] = []
    queue = [0]
    while queue:
        u = queue.pop(0)
        order.append(u)
        for v, w in adj[u]:
            if not seen[v]:
                seen[v] = True
                parent[v] = u
                pw[v] = w
                queue.append(v)
    return order, parent, pw


def sum_of_distances_weighted(n: int, edges: Sequence[Sequence[int]]) -> List[int]:
    """Return ans where ans[u] is the sum of weighted distances from u to every node.

    edges holds triples (u, v, w) with positive weights.
    """
    if n == 1:
        return [0]

    adj: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    order, parent, pw = _bfs_order(n, adj)

    size = [1] * n
    down = [0] * n
    for u in reversed(order):
        p = parent[u]
        if p >= 0:
            size[p] += size[u]
            down[p] += down[u] + pw[u] * size[u]

    ans = [0] * n
    ans[0] = down[0]
    for c in order[1:]:
        p = parent[c]
        ans[c] = ans[p] + n - 2 * size[c]
    return ans


def sum_of_distances(n: int, edges: Sequence[Sequence[int]]) -> List[int]:
    """Unit-weight version (LC 834). edges holds pairs (u, v)."""
    return sum_of_distances_weighted(n, [(u, v, 1) for u, v in edges])


def solve_text(data: str) -> str:
    """Parse "n" then n - 1 lines "u v w" and return the n answers on one line."""
    tokens = data.split()
    if not tokens:
        return ""
    n = int(tokens[0])
    vals = list(map(int, tokens[1:1 + 3 * max(n - 1, 0)]))
    edges = [(vals[i], vals[i + 1], vals[i + 2]) for i in range(0, len(vals), 3)]
    return " ".join(map(str, sum_of_distances_weighted(n, edges)))


if __name__ == "__main__":
    import sys

    out = solve_text(sys.stdin.read())
    if out:
        print(out)
