# b055: Is there a path between two nodes in an undirected graph

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles MLE (USDS), level senior, round first interview (about 25 minutes of coding), reported Sep 2026, difficulty untagged, mentions 1.

**Source:** a reported ByteDance interview (Sep 2026). Only part of the source was available. The report says that the interview used a variation of LeetCode 1971, but it does not say what changed. The problem below is the standard version that the source shows.

## Problem

You are given an undirected graph with $n$ nodes, labeled $0$ to $n - 1$, and a list of $m$ edges. Each edge joins two nodes and can be walked in both directions.

You also get two nodes, `source` and `destination`. Decide whether you can walk from `source` to `destination` along the edges. A node can reach itself without using any edge, so the answer is true when the two nodes are the same.

**Input:** The first line holds `n m`. Each of the next $m$ lines holds the two endpoints of one edge. The last line holds `source destination`.

**Output:** Print `true` or `false`.

Write `has_path(n, edges, source, destination)`, which returns a boolean, and `solve(text)`, which reads the text format and returns the word to print.

## Examples

The first two examples come from the source. The other four are our own.

| From | n | Edges | source | destination | Output | Reason |
|---|---|---|---|---|---|---|
| Source | 3 | (0,1), (1,2), (2,0) | 0 | 2 | `true` | The edge (2,0) joins the two nodes directly. |
| Source | 6 | (0,1), (0,2), (3,5) | 0 | 5 | `false` | Node 0 reaches only 0, 1 and 2. |
| Ours | 1 | none | 0 | 0 | `true` | The two nodes are the same. |
| Ours | 2 | none | 0 | 1 | `false` | The graph has no edges. |
| Ours | 4 | (3,2), (2,1), (1,0) | 0 | 3 | `true` | Every edge must be walked against its written order. |
| Ours | 3 | (0,1), (0,1), (1,1) | 0 | 2 | `false` | A repeated edge and a self-loop add nothing new. |

The first example as input text is:

```
3 3
0 1
1 2
2 0
0 2
```

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $0 \le m \le 2 \cdot 10^5$
- Every node label lies in $0$ to $n - 1$.
- An edge can appear more than once, and some nodes can have no edges.

## Variants

The source confirms that a variation was used, but it gives no rules for it. The four variants below are our own practice guesses. None of them is a reported version.

1. **Return the route:** Return one path with the fewest edges, as a list of nodes, or `None` when there is no path. The function is `find_path(n, edges, source, destination)`.
   - Example: with n = 5 and edges (0,1), (1,2), (2,3), (0,4), (4,3), the path from 0 to 3 is `[0, 4, 3]`.
2. **Edges arrive over time:** Edges and queries are mixed, and each query must be answered at once. The class is `ConnectivityStream(n)`, with `add_edge(u, v)`, `connected(u, v)` and `component_count`. The call `add_edge` returns `True` when the edge joins two groups that were separate before, and `False` otherwise. The attribute `component_count` holds the current number of separate groups.
   - Example: with n = 4, add (0,1) and (2,3). The query (0,3) gives false. Add (1,2), and the same query gives true.
3. **First moment of connection:** Edges arrive in a known order. Return how many edges must arrive before the two nodes are connected, or `None` if that never happens. The function is `edges_until_connected(n, edges, source, destination)`.
   - Example: with n = 4 and edges (0,1), (2,3), (1,2), (0,3), nodes 0 and 3 are connected after 3 edges.
4. **Directed edges:** An edge (u, v) can be walked only from u to v. The function is `has_path_directed(n, edges, source, destination)`.
   - Example: with n = 3 and edges (0,1), (1,2), node 0 reaches node 2, but node 2 does not reach node 0.

## Follow-ups

The source shows no follow-up. It says only that the candidate used union-find, that the interviewer also accepted BFS or DFS, and that the optimal solution was not required. These questions are our own.

1. Would you choose BFS, DFS or union-find here, and why?
2. What changes if there are many queries on the same graph?
3. What changes if edges can also be removed?
4. What do you do when the edge list does not fit in memory?
5. How do you search a huge graph when you can only ask for the neighbors of one node at a time?
6. Why does union-find not answer the directed version?

## Assumptions

- **The unknown twist:** We solve the standard version as the base problem. In a real interview, ask the interviewer to state every rule that differs from it.
- **Same node:** The answer is true when `source` equals `destination`, even if the node has no edges. The source states this rule.
- **Self-loops:** The source does not mention them. We accept an edge (u, u), and it has no effect on the answer.
- **Repeated edges:** They are allowed. The pairs (u, v) and (v, u) mean the same undirected edge.
- **Bad labels:** Each label must be an integer from 0 to n - 1. A negative label, a label of n or more, a boolean, a float or a string raises `ValueError`. The check covers all edges, even when `source` equals `destination`. Variant 3 is the one exception, and it is described below.
- **Bad n:** A value of n below 1 raises `ValueError`.
- **Size limits:** The code does not enforce the upper limits on n and m.
- **Input text:** Numbers are split on any whitespace, so line breaks are not checked. Each number must use only the ASCII digits 0 to 9. A missing or extra number raises `ValueError`.
- **Equal shortest paths:** Any path with the fewest edges is accepted. The path from a node to itself is the list with that one node.
- **Counting arrivals:** The count in variant 3 is 0 when the two nodes are the same. The function stops reading at the edge that connects them, so later edges are not checked.
- **Input is unchanged:** No function changes the caller's edge list.
