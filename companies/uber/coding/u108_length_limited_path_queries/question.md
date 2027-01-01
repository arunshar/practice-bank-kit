# u108: Path queries that allow only edges below a length limit

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Mar 2026 (last asked 2026-03-22) | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Uber interview (Mar 2026).

## Problem

You receive an undirected graph with `n` nodes, numbered `0` to `n - 1`. Each entry of `edge_list` is `[u, v, length]` and describes one edge. Two nodes may share several edges with different lengths.

You also receive a list `queries`. Each query is `[p, q, limit]`. It asks whether you can go from `p` to `q` along edges that are all strictly shorter than `limit`. The number of edges on the way does not matter, and neither does the sum of their lengths.

Return a list of booleans with one answer per query, in the order of the input.

```python
def limited_paths_exist(n, edge_list, queries) -> list[bool]: ...
```

The source shows the three inputs and no function name, so this name is mine.

## Examples

Examples 1 and 2 come from the source. The other examples are mine.

| # | `n` | `edge_list` | `queries` | Result |
|---|---|---|---|---|
| 1 | 3 | `[[0,1,2],[1,2,4],[2,0,8],[1,0,16]]` | `[[0,1,2],[0,2,5]]` | `[False, True]` |
| 2 | 5 | `[[0,1,10],[1,2,5],[2,3,9],[3,4,13]]` | `[[0,4,14],[1,4,13]]` | `[True, False]` |
| 3 | 4 | `[[0,1,3],[2,3,3]]` | `[[0,1,4],[0,3,100],[0,1,3]]` | `[True, False, False]` |

- **Example 1:** The shorter edge between 0 and 1 has length 2, and 2 is not below the limit 2. The second query uses the path 0, 1, 2 with the lengths 2 and 4, which are both below 5.
- **Example 2:** The path from 0 to 4 uses the lengths 10, 5, 9 and 13, and all of them are below 14. The last edge has length 13, so a limit of 13 blocks it.
- **Example 3:** Nodes 0 and 3 lie in separate parts of the graph, so no limit helps. The last query shows the strict limit again.

## Constraints

- $2 \le n \le 10^5$
- There are from 1 to $10^5$ edges and from 1 to $10^5$ queries.
- Every edge and every query has exactly three entries.
- All node numbers are from 0 to $n - 1$.
- The two ends of an edge differ, and the two nodes of a query differ.
- $1 \le length, limit \le 10^9$

## Variants

The first variant comes from the source's notes. The others are mine.

1. **Queries arrive one at a time:** You know the graph, but you must answer each query before you see the next one. Write a class `LimitedPathService(n, edge_list)` with the method `path_exists(p, q, limit) -> bool`.
2. **How long must an edge be:** Add the method `longest_edge_needed(p, q) -> int | None` to that class. Every path from `p` to `q` has a longest edge. Return the smallest value that this longest edge can have, or `None` if no path exists. In example 2, the result for nodes 1 and 4 is 13.
3. **Count the reachable nodes:** Each query is `(p, limit)`. Return how many nodes you can reach from `p`, counting `p` itself, along edges strictly shorter than `limit`. Write `reachable_counts(n, edge_list, queries) -> list[int]`. In example 2, the query `(1, 10)` gives 3.

## Follow-ups

The source lists no follow-ups apart from variant 1. These are mine.

1. What changes if an edge whose length equals the limit is allowed?
2. New edges arrive between the queries. What do you do?
3. Each node is a cell of a grid, and the limit applies to cell heights. How does the problem change?
4. The limit applies to the total length of the path. Does your method still work?
5. The edge list does not fit in memory. What can you still do?

## Assumptions

- **Strict limit:** An edge can be used only if its length is below the limit. The source states this.
- **Same node twice:** The source rules out `p == q`. The code accepts it. `limited_paths_exist` and `path_exists` then return `True`, because the path has no edges. `longest_edge_needed` returns 0 in that case.
- **Edge from a node to itself:** The source rules it out. The code accepts it, and it changes nothing.
- **Bad input:** An entry of the wrong size, an unknown node number, a length or limit below 1, or `n` below 1 raises `ValueError`. So does any value that is not an integer, and a boolean does not count as an integer.
- **Upper limits:** The code does not enforce the upper limits. It also accepts `n = 1`, no edges and no queries.
- **Input safety:** No function changes its input.
