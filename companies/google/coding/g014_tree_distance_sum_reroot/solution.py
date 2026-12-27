"""g014: Sum of distances in a tree, solved with two-pass re-rooting DP.

Both functions are iterative, so a chain of 200000 nodes does not hit
Python's recursion limit. Python integers do not overflow, which covers
weighted sums that exceed 64 bits in the worst case.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple


def _bfs_order(n: int, adj: List[List[Tuple[int, int]]]) -> Tuple[List[int], List[int], List[int]]:
    """Root the tree at node 0 and return (order, parent, parent_weight).

    The order is a BFS order, so every parent appears before its children.
    """
    parent = [-1] * n
    pw = [0] * n
    order = [0]
    seen = [False] * n
    seen[0] = True
    i = 0
    while i < len(order):
        u = order[i]
        i += 1
        for v, w in adj[u]:
            if not seen[v]:
                seen[v] = True
                parent[v] = u
                pw[v] = w
                order.append(v)
    return order, parent, pw


def sum_of_distances_weighted(n: int, edges: Sequence[Sequence[int]]) -> List[int]:
    """Return ans where ans[u] is the sum of weighted distances from u.

    edges holds triples (u, v, w). The run time is O(n) and the space is O(n).
    """
    if n <= 0:
        return []
    adj: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    order, parent, pw = _bfs_order(n, adj)

    # Pass 1 (bottom-up): size[u] counts the nodes in u's subtree, and
    # down[u] sums the distances from u to every node in its subtree.
    size = [1] * n
    down = [0] * n
    for u in reversed(order):
        p = parent[u]
        if p >= 0:
            size[p] += size[u]
            down[p] += down[u] + pw[u] * size[u]

    # Pass 2 (top-down): moving the root from p to child c across weight w
    # brings size[c] nodes closer by w and pushes n - size[c] nodes away by w.
    ans = [0] * n
    ans[0] = down[0]
    for c in order[1:]:
        p = parent[c]
        ans[c] = ans[p] + pw[c] * (n - 2 * size[c])
    return ans


def sum_of_distances(n: int, edges: Sequence[Sequence[int]]) -> List[int]:
    """Unit-weight version (LC 834). edges holds pairs (u, v)."""
    return sum_of_distances_weighted(n, [(u, v, 1) for u, v in edges])


def solve_text(data: str) -> str:
    """Parse the weighted text format and return the answers on one line.

    Input is n, then n - 1 triples "u v w". Output is n space-separated integers.
    """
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
