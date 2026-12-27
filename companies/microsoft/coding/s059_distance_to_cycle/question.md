# s059: Distance from each node to the single cycle of a graph

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles Software Engineer (SWE), level untagged, round coding (45 minutes, stage not named), reported month untagged, mentions 1, difficulty hard. Source: a reported Microsoft interview (month untagged). The problem corresponds to LeetCode 2204, and that match is mine because the source does not give a number.

**What the source shows:** Only a title and a short summary were available. The summary gives the task and the rule that cycle nodes return 0. The signature, the limits, the examples, the variants and the follow-ups below are mine.

## Problem

You receive an undirected graph that contains exactly one cycle. For every node, find the smallest number of edges on a path from that node to any node of the cycle. A node that lies on the cycle has distance 0.

Write `distances_to_cycle(n, edges)`. The nodes are the integers `0` to `n - 1`, and each item of `edges` is a pair `(a, b)`. Return a list of `n` integers in which position `i` holds the distance of node `i`.

## Examples

The source shows no examples, so all of these are mine.

| n | edges | Output | Reason |
|---|---|---|---|
| 7 | `[(0,1),(1,2),(2,0),(2,3),(3,4),(3,5),(1,6)]` | `[0,0,0,1,2,2,1]` | The cycle is 0, 1, 2. Node 3 hangs from node 2, nodes 4 and 5 hang from node 3, and node 6 hangs from node 1. |
| 4 | `[(0,1),(1,2),(2,3),(3,0)]` | `[0,0,0,0]` | The whole graph is the cycle. |
| 6 | `[(5,2),(2,4),(4,0),(0,5),(3,0),(1,3)]` | `[0,2,0,1,0,0]` | The cycle is 5, 2, 4, 0. Node 3 touches node 0, and node 1 touches node 3. |

## Constraints

The source states no limits. I use these:

- `3 <= n <= 100000`. A simple graph needs at least 3 nodes to hold a cycle.
- The graph is connected, so it has exactly `n` edges.
- No edge joins a node to itself, and no edge appears twice in either direction.

## Variants

All three variants are my additions.

1. **Separate parts:** The graph still has exactly one cycle, but it may be disconnected. Return `-1` for a node that cannot reach the cycle. This is `distances_or_unreachable(n, edges)`.
2. **Cycle node reached:** The graph is the one of the base problem. For each node, return the label of the closest cycle node. This is `closest_cycle_nodes(n, edges)`.
3. **Any number of cycles:** The graph may have zero, one or many cycles, and it may be disconnected. Return the distance to the closest node that lies on at least one cycle, or `-1` when none is reachable. This is `distances_to_any_cycle(n, edges)`.

## Follow-ups

The source shows no follow-ups. These questions are mine.

1. How would you list the cycle nodes in the order in which the cycle visits them?
2. What changes when each edge has a positive length?
3. What changes when the edges are directed and every node has exactly one outgoing edge?
4. How would you answer many queries for the distance between two arbitrary nodes?
5. Can you avoid storing neighbor lists?
6. What happens to the answers when one new leaf node is attached, or when an edge between two existing nodes is added?

## Assumptions

- **Input form:** The source does not give one. I take a node count and a list of edges with labels from 0.
- **Connected:** The source summary does not say that the graph is connected. The base function requires it and raises `ValueError` otherwise. Variant 1 covers the other reading.
- **Exactly one cycle:** The base function, variant 1 and variant 2 raise `ValueError` when the graph has no cycle or more than one.
- **Cycle:** A cycle is a closed path with at least 3 distinct nodes and no repeated node. Two joined cycles, such as a square with a diagonal, count as more than one cycle.
- **Self loops and repeated edges:** Both raise `ValueError`. The pairs `(a, b)` and `(b, a)` are the same edge.
- **Labels:** A label outside `0` to `n - 1` raises `ValueError`, and this includes negative labels. A label that is not an integer also raises it, and `True` and `False` do not count as integers.
- **Node count:** `n` must be an integer of at least 1. Variant 3 accepts graphs with 1 or 2 nodes and returns `-1` for them.
- **Touching:** A node that is joined to the cycle by one edge is not on the cycle, so its distance is 1.
- **Ties in variant 2:** No tie can occur, because each node outside a single cycle reaches it first at one fixed node. A cycle node returns its own label.
- **Paths between cycles in variant 3:** A node on a path that joins two cycles is not on a cycle, unless a cycle passes through that node.
- **Depth:** A graph may be one small cycle with a tail of almost 100000 nodes, so the code must handle that depth.
- **Read only:** No function changes the edge list.
