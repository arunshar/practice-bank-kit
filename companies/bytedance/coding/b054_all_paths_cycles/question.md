# b054: List all simple paths and all simple cycles in a directed graph

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE (AI agent) | **Level:** intern | **Round:** technical phone screen | **Reported month:** Sep 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Sep 2026). The report itself gives only the two tasks, the adjacency list and the rule that a cycle starts at its smallest node. The input format, the output format, the sorting rule and the limits come from an expanded practice version, so the interviewer did not confirm them. The source was partial, because its hints and test cases were not available.

## Problem

You get a directed graph with `n` nodes, numbered 0 to `n - 1`. You also get a start node `s` and a target node `t`. Produce two lists.

1. **Paths:** List every simple path from `s` to `t`. A path is simple when no node appears in it twice. This rule keeps the list finite even when the graph has cycles.
2. **Cycles:** List every simple directed cycle, and list each one only once. Two rotations of the same loop are the same cycle, so write each cycle from its smallest node.

**Input:** The first line has `n m s t`. Each of the next `m` lines has `u v`, which is an edge from `u` to `v`.

**Output:** Print `PATHS k`, followed by the `k` paths with one path per line. Then print `CYCLES c`, followed by the `c` cycles with one cycle per line. Separate node numbers with spaces, and repeat the first node at the end of each cycle. Both lists are in lexicographic order.

This bank uses these functions.

- `solve(text) -> str` handles the text form.
- `simple_paths(n, edges, s, t) -> list[list[int]]` returns the paths.
- `simple_cycles(n, edges, include_self_loops=False) -> list[list[int]]` returns the cycles, with the first node repeated at the end.
- `iter_simple_paths` and `iter_simple_cycles` take the same arguments and return iterators.
- `simple_paths_plain` and `simple_cycles_plain` take the same arguments and return the same lists. They are for your first working version.

## Examples

The source shows no full example. It shows only `0 1 2 0` as the printed form of one cycle. All four examples below are mine.

**Example 1:** There are two cycles through node 0.

```text
Input:
4 6 0 3
0 1
0 2
1 2
1 3
2 0
2 3

Output:
PATHS 3
0 1 2 3
0 1 3
0 2 3
CYCLES 2
0 1 2 0
0 2 0
```

**Example 2:** Every pair of nodes is joined in both directions. The cycles `0 1 2 0` and `0 2 1 0` go opposite ways, so they are different.

```text
Input:
3 6 0 2
0 1
1 0
1 2
2 1
0 2
2 0

Output:
PATHS 2
0 1 2
0 2
CYCLES 5
0 1 0
0 1 2 0
0 2 0
0 2 1 0
1 2 1
```

**Example 3:** The start and the target are the same node.

```text
Input:
2 2 0 0
0 1
1 0

Output:
PATHS 1
0
CYCLES 1
0 1 0
```

**Example 4:** The graph has no edges.

```text
Input:
3 0 0 2

Output:
PATHS 0
CYCLES 0
```

## Constraints

The practice version gives these limits, and the report does not confirm them.

- $1 \le n \le 12$
- $0 \le m \le n(n-1)$
- $0 \le s, t < n$
- The number of paths and cycles can grow exponentially with $n$.

## Variants

1. **Paths between any two nodes:** The report does not say whether a path runs from a start to a target or anywhere in the graph. The practice version fixes `s` and `t`. The other reading is `all_simple_paths(n, edges) -> list[list[int]]`, which lists every simple path with at least one edge, for every start and every end.

## Follow-ups

1. How do you detect whether a cycle exists at all? This bank uses `has_cycle(n, edges, include_self_loops=False) -> bool`.
2. How do you remove duplicate rotations of a cycle? This bank uses `canonical_cycle(nodes) -> list[int]`. It takes each node of the cycle once and returns the printed form.
3. A large part of the graph may never lead to `t`. How do you avoid searching it again and again?
4. The full list may not fit in memory, or the caller may want only the first few results. What do you change?
5. How would you count the paths without listing them?

Follow-ups 1 and 2 come from the source. Follow-ups 3 to 5 are mine.

## Assumptions

1. **Which paths:** The base problem lists paths from `s` to `t` only, as the practice version does. Variant 1 covers the other reading.
2. **Equal start and target:** When `s == t`, the only path is the single node `[s]`, which has no edges. A longer route would repeat `s`, so it belongs to the cycles.
3. **End of a path:** A path ends the first time it reaches `t`.
4. **Self-loops:** The limit on `m` suggests that self-loops do not occur. An edge `u u` is accepted and ignored by default. With `include_self_loops=True`, it counts as the one-node cycle `u u`. It never affects a path.
5. **Repeated edges:** Two copies of an edge count as one, because a path or a cycle is identified by its nodes.
6. **Two-node cycles:** The edges `0 1` and `1 0` form the cycle `0 1 0`.
7. **Direction:** A cycle and its reverse are two different cycles when the edges for both exist.
8. **Order:** Lists are compared node by node as numbers, so 2 comes before 10. In Variant 1, a path comes before its own extensions.
9. **Limits:** The code requires `n >= 1` and does not enforce the upper limits on `n` and `m`.
10. **Bad input:** A label that is outside the range or is not a plain integer raises `ValueError`. An edge without exactly two labels does too. In the text form, numbers use only the digits 0 to 9, and the number of edge lines must equal `m`. Blank lines are skipped. `canonical_cycle` rejects an empty list and a list with a repeated node.
