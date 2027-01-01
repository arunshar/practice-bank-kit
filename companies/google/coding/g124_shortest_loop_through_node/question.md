# g124: Length of the shortest directed cycle through a given node

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level new grad | round onsite coding, round 4 of 4 (40 minutes) | reported Mar 2026 (the page gives no last-asked date) | mentions 1 | difficulty medium

**Source note:** This is a reported Google interview (Mar 2026). The page labels the frequency as a single report.

## Problem

You are given the edges of a directed graph and one node `v`. Each edge `(a, b)` can be followed only from `a` to `b`.

Among all cycles that pass through `v`, find one with the fewest edges and return that number of edges. Return `-1` when `v` is on no cycle.

Write `shortest_cycle_through(edges, v) -> int`.

## Examples

Examples 1 and 2 come from the source. The others are mine.

| # | edges | v | result | reason |
|---|---|---|---|---|
| 1 | `[(0,1),(1,2),(2,0)]` | 0 | 3 | The trip 0, 1, 2, 0 uses three edges |
| 2 | `[(0,1),(1,2)]` | 0 | -1 | No edge leads back to 0 |
| 3 | `[(0,1),(1,2),(2,1),(2,3),(3,0)]` | 0 | 4 | The shorter cycle 1, 2, 1 does not contain 0 |
| 4 | `[(0,1),(1,0),(0,0)]` | 0 | 1 | The edge from 0 to itself is a cycle |
| 5 | `[(0,1)]` | 0 | -1 | The edge cannot be followed backward |

## Constraints

The source states no limits. These are practice limits.

- There are up to $2 \times 10^5$ edges.
- The graph may have several separate parts, and some nodes may not be reachable from `v`.

## Variants

1. **Infinity for a missing cycle:** The source accepts either `-1` or infinity when no cycle contains `v`. Agree on one of them before you write code. This bank uses `-1`.

## Follow-ups

The source shows no follow-ups. These are mine, for practice.

1. Return the cycle itself. Write `shortest_cycle_nodes(edges, v)`, which returns the nodes in travel order and starts with `v`. It returns `[]` when there is no cycle.
2. Each edge now has a weight, and you want the smallest total weight. Write `lightest_cycle_through(edges, v)`, where an edge is `(a, b, weight)`.
3. Suppose the edges could be followed both ways. The source warns that the real task is strictly directed, so this is a different problem. Write `shortest_undirected_cycle_through(edges, v)`. What breaks if you run the directed code on both directions of each edge?
4. You need the answer for every node. Can you quickly rule out the nodes that are on no cycle?
5. The graph is far too large to explore in full. How can you explore less of it?

## Assumptions

- **Edge to itself:** An edge `(v, v)` is a cycle of length 1 in the directed problems. The source does not cover this case.
- **Two nodes:** The edges `(a, b)` and `(b, a)` form a directed cycle of length 2.
- **Repeated edges:** They are allowed and do not change any answer, except that the lightest copy counts in the weighted version.
- **Unknown node:** A node `v` that appears in no edge is on no cycle, so the answer is `-1`.
- **Labels:** A node label can be any hashable value, such as an integer or a string. The code does not check the labels or the shape of an edge.
- **Several shortest cycles:** `shortest_cycle_nodes` may return any one of them.
- **Weights:** A weight is an integer of at least 0. Anything else raises `ValueError`, and this includes booleans.
- **Undirected version:** A cycle has at least three different nodes. Repeated edges count once, and an edge from a node to itself is ignored.
- **Limits:** The code does not enforce the practice limits.
