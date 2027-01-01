# w071: Shortest distance from one source to a set of target nodes

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** May 2026 (last asked 1 May 2026) | **Mentions:** 1 (frequency label: single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (May 2026). The source gives the task, two forms of the output and solving notes, and it points to LeetCode 743 (Network Delay Time) as a close relative. It gives no example with data and no limits.

## Problem

A graph is given by its edges. You also get one start node and several target nodes. An edge `(u, v, w)` leads from `u` to `v` and has the length `w`. No length is negative. The length of a route is the sum of its edges.

Return the length of the shortest route from the start to each target. Depending on the interviewer, the question can also ask for the smallest of these lengths, which is variant 1.

Write `distances_to_targets(source, targets, edges)`. It returns a list with one distance per target, in the order of `targets`. A target that cannot be reached gives `None`.

## Examples

The source shows no examples. All of these are mine. They use these edges:

```text
S -> A  4        B -> A  2        B -> C  7
S -> B  1        A -> C  1        D -> S  1
```

| Call | Result | Reason |
|---|---|---|
| `distances_to_targets("S", ["A", "C", "D"], edges)` | `[3, 4, None]` | The route `S, B, A` has length 3. No edge leads to `D`. |
| `distances_to_targets("S", ["C", "S", "C"], edges)` | `[4, 0, 4]` | The start is at distance 0, and a repeated target is answered twice. |
| `nearest_target_distance("S", ["C", "A"], edges)` | `3` | `A` is closer than `C`. |
| `route_to_nearest_target("S", ["C"], edges)` | `["S", "B", "A", "C"]` | This is the only route of length 4. |

## Constraints

The source says only that no weight is negative. The other limits are mine.

- There are at most 200000 edges.
- A node is any hashable value, such as a number or a name.
- A weight is a finite integer or a finite float.

## Variants

The source names variants 1, 3 and 4. Variant 2 is mine. The signatures are mine, except that variant 3 follows the LeetCode task.

1. **Nearest target:** Write `nearest_target_distance(source, targets, edges)`. It returns the smallest distance to any target, or `None` when no target can be reached. It should not look at more of the graph than it needs.
2. **Show the route:** Write `route_to_nearest_target(source, targets, edges)`. It returns the nodes of a shortest route to a nearest target, or `None`.
3. **Signal to all nodes:** The nodes are `1` to `n`, and a signal starts at node `k`. Each triple in `times` holds the travel time of one edge. Write `network_delay_time(times, n, k)`. It returns the time at which the last node gets the signal, or `-1` when some node never gets it. In the known example of that task, `times = [(2, 1, 1), (2, 3, 1), (3, 4, 1)]`, `n = 4` and `k = 2` give `2`.
4. **Negative weights:** Some weights may be negative. Write `distances_with_negative_weights(source, targets, edges)`. When a route can become shorter without limit, the distance of its target is `-math.inf`.

## Follow-ups

The source mentions the topics of the first three. The others are likely ones that I chose.

1. When may you stop early, and why is the distance final at that moment?
2. Which method do you choose when all weights are equal, when none is negative, when some are negative, and when you need the distances between all pairs of nodes?
3. What exactly breaks when a weight is negative?
4. The roads work in both directions. What changes?
5. There are many cars and a few charging stations. How do you find the nearest station for every car?
6. The map has millions of nodes, and queries arrive all the time. What do you do?
7. Travel times change during the day. Does your method still work?

## Assumptions

- **Direction:** The source does not say whether edges have a direction. I read them as one-way, as in the LeetCode task.
- **Repeated edges and loops:** Several edges may join the same two nodes, and an edge may return to its own node.
- **Start as a target:** Its distance is 0, unless a cycle with a negative length can lower it in variant 4.
- **Unknown target:** A target that appears in no edge cannot be reached, unless it is the start.
- **No targets:** The base function returns `[]`, and variants 1 and 2 return `None`.
- **Invalid weights:** A weight that is not a number, a boolean, NaN or an infinite weight raises `ValueError`. Except in variant 4, a negative weight raises it too. This also holds when the edge cannot be reached.
- **Invalid nodes in variant 3:** A node that is not an integer from 1 to `n` raises `ValueError`.
- **Floats:** Sums of floats are rounded as usual in Python. In variant 4, a cycle whose exact length is 0 can look slightly negative with floats, so that variant is meant for integers.
