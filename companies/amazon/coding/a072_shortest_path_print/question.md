# a072: Print the shortest path in a graph

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: Software Engineer (a returning employee) | level: L5 | round: onsite round 1 | reported month: Aug 2026 | difficulty: easy in the candidate's view | mentions: 1

**Source:** a reported Amazon interview (Aug 2026). Only two or three sentences of a report were available. The report says that a graph was given and that the task was to print the shortest path. The function interface, the examples, the limits, the variants and the follow-ups below are mine.

## Problem

You get a graph and two of its nodes, a source and a target. Find a path from the source to the target that uses as few edges as possible, and print the nodes on it in order.

The nodes are labeled `0` to `n - 1`, and `edges` is a list of pairs `(a, b)`. An edge works in both directions unless `directed` is true. In that case, it goes only from `a` to `b`.

Write three functions:

- `shortest_path(n, edges, source, target, directed=False)` returns the list of nodes on the path, with both endpoints included. It returns an empty list when the target cannot be reached.
- `format_path(path)` returns the text to print. The nodes are joined by ` -> `, and an empty path gives `No path`.
- `print_shortest_path(n, edges, source, target, directed=False)` prints that text on one line.

**How the round went:** The round had about 20 minutes of behavioral questions and 30 minutes of coding, and the coding time was shared with a second problem. The candidate got no written description and had to guess the requirements. The editor also held unrelated leftover code, which cost the first few minutes. Practice this entry the same way: say your requirements out loud before you write any code.

## Examples

The source shows no examples. All of these are mine. The first four rows use `E1 = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 3), (3, 5)]` and `n = 6`.

| edges | source | target | directed | printed line |
|---|---|---|---|---|
| `E1` | 0 | 5 | no | `0 -> 4 -> 3 -> 5` |
| `E1` | 5 | 0 | no | `5 -> 3 -> 4 -> 0` |
| `E1` | 5 | 0 | yes | `No path` |
| `E1` | 2 | 2 | no | `2` |
| `[(0, 1), (2, 3)]` with `n = 4` | 0 | 3 | no | `No path` |

## Constraints

The source gives no limits. These are my working limits.

- `1 <= n <= 200,000`
- `0 <= len(edges) <= 200,000`
- Every label is an integer from `0` to `n - 1`.
- The graph can have cycles, self-loops, repeated edges and unconnected parts.
- The graph can be one long chain that contains every node.

## Variants

The report names no variants. It also does not say whether the edges had weights, so prepare variant 1 as carefully as the base problem.

1. **Weighted edges:** Each edge is `(a, b, w)` with an integer weight `w >= 0`. `cheapest_path(n, weighted_edges, source, target, directed=False)` returns `(cost, path)` with the smallest total weight, or `None` when there is no path. With `n = 5` and `[(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 5), (2, 3, 8), (3, 4, 3)]`, going from 0 to 4 gives `(11, [0, 2, 1, 3, 4])`.
2. **Negative weights:** Edges are directed and weights can be negative. `cheapest_path_signed(n, weighted_edges, source, target)` returns the same kind of answer. It raises `ValueError` when a cycle of negative total weight lies on some route from the source to the target, because no smallest cost exists then. With `n = 4` and `[(0, 1, 4), (0, 2, 5), (2, 1, -3), (1, 3, 2)]`, going from 0 to 3 gives `(4, [0, 2, 1, 3])`.
3. **One fixed answer among ties:** `smallest_shortest_path(n, edges, source, target, directed=False)` returns the shortest path whose node list comes first in list order. With `n = 4` and `[(0, 2), (2, 3), (0, 1), (1, 3)]`, going from 0 to 3 gives `[0, 1, 3]`.
4. **Every shortest path:** `all_shortest_paths(n, edges, source, target, directed=False)` returns all of them in list order. The same graph gives `[[0, 1, 3], [0, 2, 3]]`.

## Follow-ups

The report names no follow-ups. These are likely ones.

1. How would you answer many queries that share one source?
2. The graph is very large and the two nodes are close together. How would you avoid exploring most of it?
3. The nodes have map coordinates and the weights are road lengths. Can you use that?
4. What changes when the path may use at most `k` edges and you want the lowest cost?
5. What changes when nodes are strings, or when the graph is a grid with walls?
6. How would you test the function when several answers are correct?

## Assumptions

1. **Meaning of shortest:** The base problem counts edges, because the report mentions no weights. Variant 1 covers weights.
2. **Endpoints:** The source and the target are inputs. The report does not say this.
3. **Direction:** Edges are undirected unless `directed` is true.
4. **Input form:** The graph arrives as a node count and an edge list. In a real round, ask about this first, because an adjacency list or a matrix is just as likely.
5. **Ties:** In the base problem and in variants 1 and 2, any path with the smallest length or cost is correct. Variants 3 and 4 fix the order.
6. **Same source and target:** The path is that single node, with cost 0. Variant 2 still raises `ValueError` when the node lies on a route that contains a negative cycle.
7. **No path:** Path functions return an empty list, cost functions return `None`, and the printed text is `No path`.
8. **Self-loops and repeated edges:** Both are allowed. Repeated edges never create repeated entries in variant 4. Among repeated weighted edges, the cheapest one matters. A self-loop with negative weight is a negative cycle in variant 2.
9. **Zero weights:** They are allowed. The returned path never visits a node twice, even when a zero-weight cycle exists.
10. **Bad input:** A label outside `0` to `n - 1`, a label or weight that is not an integer, and a negative weight in variant 1 all raise `ValueError`. Python's `True` and `False` do not count as integers here.
11. **Output size in variant 4:** The number of shortest paths can grow exponentially with `n`, so the caller must use it on small answers.
