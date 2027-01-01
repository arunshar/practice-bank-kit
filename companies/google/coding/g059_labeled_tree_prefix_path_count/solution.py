"""g059: count label-matching paths in a character-labeled tree for every prefix of s.

Base problem: an undirected tree with n nodes, node i labeled labels[i].
For each k in 1..len(s), count the directed simple paths whose label
sequence equals s[:k]. Reversed node orders count as separate paths.

The module also covers the variants listed in question.md:
  * an edge-state DP for the same tree problem (cross-check and the
    form that generalizes to walks),
  * undirected counting, where a path and its reverse count once,
  * walks in a general graph (nodes may repeat),
  * simple paths in a general graph (backtracking, exponential),
  * a parser for the practice-page input format.
"""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

Edge = Tuple[int, int]


def _adjacency(n: int, edges: Iterable[Edge]) -> List[List[int]]:
    """Build an adjacency list and check that every endpoint is in range."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) has an endpoint outside 0..{n - 1}")
        adj[u].append(v)
        adj[v].append(u)
    return adj


def count_prefix_paths(n: int, labels: str, edges: Sequence[Edge], s: str) -> List[int]:
    """Optimal tree solution: a pruned DFS from every start node.

    In a tree, a walk that never steps straight back to its parent is a
    simple path, so the DFS only needs to remember the parent. The DFS
    extends a path only while the next label equals the next character
    of s, so it visits exactly the matching paths.

    Time: O(sum over matching (start, end) pairs of deg(end)), which is at
    most O(n^2) because each start reaches each end node at most once.
    Space: O(n + len(s)) for the adjacency list, the answer and the stack.
    """
    if len(labels) != n:
        raise ValueError("labels must have length n")
    m = len(s)
    ans = [0] * m
    if m == 0 or n == 0:
        return ans
    adj = _adjacency(n, edges)
    for start in range(n):
        if labels[start] != s[0]:
            continue
        # Stack entries are (node, parent, depth), depth = number of nodes on the path.
        stack: List[Tuple[int, int, int]] = [(start, -1, 1)]
        while stack:
            node, parent, depth = stack.pop()
            ans[depth - 1] += 1
            if depth == m:
                continue
            want = s[depth]
            for nxt in adj[node]:
                if nxt != parent and labels[nxt] == want:
                    stack.append((nxt, node, depth + 1))
    return ans


def count_prefix_paths_edge_dp(n: int, labels: str, edges: Sequence[Edge], s: str) -> List[int]:
    """Same answer as count_prefix_paths, computed layer by layer over directed edges.

    f[(u, v)] is the number of matching paths of length k that end with the
    step u -> v. The next layer extends each state to every neighbor w != u.
    A layer holds at most 2(n-1) + n states, and state (u, v) scans deg(v)
    neighbors, so one layer costs O(sum of deg(v)^2). On bounded-degree
    trees the total is O(len(s) * n). It is an alternative and a cross-check.
    """
    if len(labels) != n:
        raise ValueError("labels must have length n")
    m = len(s)
    ans = [0] * m
    if m == 0 or n == 0:
        return ans
    adj = _adjacency(n, edges)
    # Layer 1: single nodes. Use parent -1 as the "previous" marker.
    layer = {(-1, v): 1 for v in range(n) if labels[v] == s[0]}
    ans[0] = sum(layer.values())
    for k in range(1, m):
        want = s[k]
        nxt_layer: dict = {}
        for (prev, v), cnt in layer.items():
            for w in adj[v]:
                if w != prev and labels[w] == want:
                    key = (v, w)
                    nxt_layer[key] = nxt_layer.get(key, 0) + cnt
        layer = nxt_layer
        ans[k] = sum(layer.values())
        if not layer:
            break
    return ans


def count_prefix_paths_undirected(n: int, labels: str, edges: Sequence[Edge], s: str) -> List[int]:
    """Variant: a path and its reverse count once.

    For k = 1 a single node is its own reverse, so nothing changes. For k >= 2
    the reverse of a matching path reads the reversed prefix. It also matches
    exactly when s[:k] is a palindrome, and then every match is counted twice.
    """
    directed = count_prefix_paths(n, labels, edges, s)
    out: List[int] = []
    for k, c in enumerate(directed, start=1):
        prefix = s[:k]
        if k >= 2 and prefix == prefix[::-1]:
            out.append(c // 2)
        else:
            out.append(c)
    return out


def count_prefix_walks(n: int, labels: str, edges: Sequence[Edge], s: str) -> List[int]:
    """Variant: general undirected graph, walks may revisit nodes and edges.

    ways[v] is the number of walks matching s[:k] that end at v.
    Time O(len(s) * (n + E)), space O(n + E + len(s)).
    """
    if len(labels) != n:
        raise ValueError("labels must have length n")
    m = len(s)
    ans = [0] * m
    if m == 0 or n == 0:
        return ans
    adj = _adjacency(n, edges)
    ways = [1 if labels[v] == s[0] else 0 for v in range(n)]
    ans[0] = sum(ways)
    for k in range(1, m):
        want = s[k]
        new = [0] * n
        for v in range(n):
            if ways[v]:
                for w in adj[v]:
                    if labels[w] == want:
                        new[w] += ways[v]
        ways = new
        ans[k] = sum(ways)
    return ans


def count_prefix_paths_general_graph(n: int, labels: str, edges: Sequence[Edge], s: str) -> List[int]:
    """Variant: general undirected graph, simple paths only.

    Counting simple paths in a general graph is #P-hard, so this is a
    backtracking search with a visited set. It is exponential in the worst
    case and is meant for small graphs or highly selective labels.
    Parallel edges are collapsed so a path is a sequence of distinct nodes.
    """
    if len(labels) != n:
        raise ValueError("labels must have length n")
    m = len(s)
    ans = [0] * m
    if m == 0 or n == 0:
        return ans
    adj_sets = [set(nb) for nb in _adjacency(n, edges)]
    adj = [sorted(x for x in nb if x != i) for i, nb in enumerate(adj_sets)]
    visited = [False] * n

    def dfs(node: int, depth: int) -> None:
        ans[depth - 1] += 1
        if depth == m:
            return
        want = s[depth]
        visited[node] = True
        for nxt in adj[node]:
            if not visited[nxt] and labels[nxt] == want:
                dfs(nxt, depth + 1)
        visited[node] = False

    for start in range(n):
        if labels[start] == s[0]:
            dfs(start, 1)
    return ans


def solve_text(text: str) -> str:
    """Parse the practice-page format and return the answers joined by spaces.

    Format: n, then the label string, then n-1 lines "u v", then s.
    """
    tokens = text.split()
    if not tokens:
        return ""
    n = int(tokens[0])
    labels = tokens[1]
    pos = 2
    edges: List[Edge] = []
    for _ in range(n - 1):
        edges.append((int(tokens[pos]), int(tokens[pos + 1])))
        pos += 2
    s = tokens[pos] if pos < len(tokens) else ""
    return " ".join(map(str, count_prefix_paths(n, labels, edges, s)))


if __name__ == "__main__":  # pragma: no cover
    import sys

    print(solve_text(sys.stdin.read()))
