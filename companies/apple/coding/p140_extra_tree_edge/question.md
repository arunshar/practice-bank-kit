# p140: Find the one extra edge that stops a graph from being a tree

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Feb 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). The question page gives a full statement with two examples. It shows no variant and no follow-up.

## Problem

An undirected graph is a tree when it is connected and holds no cycle.

Someone took a tree with `n` nodes, labeled 1 to `n`, and put in exactly one more edge. The new edge joins two different nodes that had no edge between them before.

You receive the resulting graph as a list `edges`. Each item `[a, b]` is one undirected edge, and the list can be in any order.

Return an edge whose removal turns the graph back into a tree. Several edges can have this property. In that case, return the one that stands last in the list.

Write `find_extra_edge(edges) -> list[int]`.

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

| # | `edges` | Result | Reason |
|---|---|---|---|
| 1 | `[[1,2],[1,3],[2,3]]` | `[2,3]` | Any of the three edges works, and `[2,3]` is last. |
| 2 | `[[1,2],[2,3],[3,4],[1,4],[1,5]]` | `[1,4]` | Removing `[1,5]` would cut off node 5, so it does not qualify. |
| 3 | `[[2,3],[1,2],[1,3],[3,4],[4,5]]` | `[1,3]` | The last two edges do not qualify. |
| 4 | `[[1,2],[3,4],[1,3],[2,4]]` | `[2,4]` | All four edges qualify. |

## Constraints

These come from the source.

- The number of nodes equals the number of edges, so `n == len(edges)`.
- `3 <= n <= 1000`.
- Every edge has exactly two labels, with `1 <= a < b <= n`.

## Variants

The source shows none. These three are my own practice extensions.

- **A, every answer:** Write `find_removable_edges(edges)`. It returns every edge whose removal alone leaves a tree, in input order. For example 2 the result is `[[1,2],[2,3],[3,4],[1,4]]`.
- **B, links over time:** Write a class `LinkMonitor`. Links between named machines arrive one at a time. `add(first, second)` returns `True` when the two machines had no route between them before the call, and `False` otherwise. `extra_links()` returns the links for which `add` returned `False`, oldest first. For the links `a-b`, `c-d`, `b-a`, `b-c`, `d-a` the results are `True, True, False, True, False`.
- **C, directed edges:** An edge `[a, b]` now points from `a` to `b`. The original graph was a tree in which every edge points away from one root, and one more directed edge was put in. Write `find_extra_directed_edge(edges)`. It returns the last edge in the list whose removal leaves such a tree. For `[[2,1],[3,1],[4,2],[1,4]]` the result is `[2,1]`.

## Follow-ups

The source shows none. These are my own practice questions.

1. The rule asks for the last valid edge. How do you prove that your method returns that one?
2. Give a second method that uses a different idea. How do the costs compare?
3. What changes when the graph is a tree plus `k` extra edges, and you must return `k` edges to remove?
4. Every edge has a price. How do you remove one edge so that the remaining tree is as cheap as possible?
5. The edge list is too large for memory, but the nodes fit. Does your method still work?
6. Edges can now also be deleted while the program runs. What breaks?

## Assumptions

- **Returned edge:** The result is a new list with the two labels in the order of the input. The input stays unchanged.
- **Order inside an edge:** The source promises `a < b`. The code also accepts `b < a`, because it does not change the task.
- **Broken promises:** `ValueError` is raised for an empty list and for an edge that does not hold exactly two integer labels from 1 to `n`. It is also raised for an edge from a node to itself and for a pair that appears twice. A graph that is not a tree plus one edge, such as two separate triangles, raises it too.
- **Size:** The code does not enforce the upper limit of 1000.
- **Variant A:** It follows the same rules for bad input.
- **Variant B:** A machine name can be any hashable value, and a new name starts as a separate machine. A link from a machine to itself returns `False`, and so does a repeated link.
- **Variant C:** `n` may be 2. The edges `[a, b]` and `[b, a]` may both appear, but the same directed edge may not appear twice. `ValueError` is raised when no single edge qualifies.
