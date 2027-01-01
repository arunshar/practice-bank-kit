# g066: Shortest path that minimizes the product of edge weights (Dijkstra variant)

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE (useful for Research Scientist / Engineer coding rounds) | level L4 loop, down-leveled to L3 by the hiring committee | round R1 coding, followed by one behavioral question | reported Apr to Jun 2026 (the trends report dates the report Oct 2026, which is probably the month it was written) | mentions 1

## Problem

You are given a directed graph whose vertices are numbered 0 to n-1. Each edge is a triple [u, v, w] that goes from u to v and carries a positive integer weight w.

The cost of a path is the product of the weights on its edges, so a path that uses weights 2 and 3 costs 6. You are also given a source s and a target t.

Return the smallest cost over all paths from s to t. If no path from s to t exists, return -1.

This question comes from a reported Google interview (Apr 2026). The report gave the core task, and a practice version later added the exact weight range, the edge direction and the input format.

## Input format (practice version)

The first line holds four integers n, m, s and t. Each of the next m lines holds one edge as "u v w". The output is a single integer, the smallest product or -1.

## Examples

Example 1:

```
n = 4, m = 4, s = 0, t = 3
edges = [[0, 1, 2], [1, 3, 3], [0, 2, 3], [2, 3, 3]]
answer = 6
```

The path 0, 1, 3 costs 2 * 3 = 6. The path 0, 2, 3 costs 3 * 3 = 9, so 6 is the minimum.

Example 2 (added for coverage, not from the source):

```
n = 3, edges = [[0, 1, 5]], s = 0, t = 2
answer = -1
```

Vertex 2 has no incoming edge, so it cannot be reached.

Example 3 (added for coverage, not from the source):

```
n = 1, edges = [], s = 0, t = 0
answer = 1
```

The empty path is allowed when s equals t, and the product of no numbers is 1.

## Constraints (practice version)

- 1 <= n <= 200 and 0 <= m <= 2000.
- 1 <= w <= 10, and weights are integers.
- Parallel edges and self-loops may appear.

## Variants

1. **Undirected graph:** Every edge can be used in both directions.
2. **Path output:** Return the vertex sequence of one optimal path as well as its cost.
3. **Real-valued weights of at least 1:** Weights are floats such as 1.5, and the answer may be approximate.
4. **Zero weights allowed:** Some edges have weight 0, so a path through one of them costs 0. In this variant a path may repeat vertices and edges.
5. **Answer modulo a prime:** The product is huge, so return the minimum product reduced modulo $10^9 + 7$. The minimum must be chosen on the true value, not on the reduced value.

## Follow-ups

1. Why does Dijkstra stay correct when the combine step is multiplication?
2. The product can reach $10^{199}$. How do you handle numbers that large in a language with fixed-width integers?
3. What breaks if some weights lie strictly between 0 and 1?
4. What breaks if weights can be negative?
5. Can you avoid big integers entirely, and what does that cost in exactness?
6. How would you answer many (s, t) queries on the same graph?

## Assumptions

- Edges are directed, as the practice version states. The undirected case is handled as Variant 1.
- Weights are integers from 1 to 10 in the base problem.
- When s equals t, the answer is 1 because the empty path is allowed, even if a self-loop exists.
- Parallel edges and self-loops are legal. A self-loop never helps because its weight is at least 1.
- The function returns an exact Python integer, so overflow never happens in the reference code.
- Vertex ids in every edge lie in the range 0 to n-1, and s and t also lie in that range.
