# l042: Collect the leaves of a binary tree layer by layer

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). Only a title and keywords were available. The title gives the number LeetCode 366 and says that a graph follow-up was asked, and the keywords are "tree" and "graph follow-up". The statement below is the standard form of that problem from general knowledge, so the interviewer's exact wording is not known.

## Problem

You receive the root of a binary tree. A leaf is a node with no children.

Take the tree apart in rounds. In each round, find every node that is a leaf at the start of the round, write down the values of those nodes, and remove them all at the same moment. Removing them can turn their parents into leaves, and those parents then go in the next round. Stop when no node is left.

Write `find_leaves(root)`. It returns one list of values per round, in the order of the rounds. Inside a round, list the values from left to right as they appear in the tree.

A node is a `TreeNode` with the fields `val`, `left` and `right`. A missing child is `None`.

## Examples

The source shows no examples. The first one is the usual example for this public problem, and the others are mine. Trees are written level by level, and `null` marks a missing child.

```text
[1, 2, 3, 4, 5]        -> [[4, 5, 3], [2], [1]]
[1]                    -> [[1]]
[]                     -> []
[1, 2, null, 3]        -> [[3], [2], [1]]          (a chain)
[1, 2, 3, null, 4]     -> [[4, 3], [2], [1]]       (3 leaves in round 1, although it is higher up than 4)
[7, 7, 7]              -> [[7, 7], [7]]            (equal values are separate nodes)
```

## Constraints

The source gives no limits. I use these:

- The tree has between 0 and $10^5$ nodes.
- The tree can be one long chain, so its height can also be $10^5$.
- Values are integers, and they may repeat.
- In the graph variants, there are up to $10^5$ nodes and $2 \cdot 10^5$ edges.

## Variants

The source says only that the follow-up was about a graph. Both forms below are my reading of it. In both, nodes are the integers `0` to `node_count - 1`, and the function returns a pair `(rounds, stuck)`. `rounds` holds one ascending list of nodes per round. `stuck` is the ascending list of nodes that never get removed.

1. **Directed graph:** Implement `peel_directed(node_count, edges)`. An edge `(u, v)` points from `u` to `v`. A node can go in a round when it has no outgoing edge to a node that is still present. For 4 nodes and the edges `(0, 1), (0, 2), (1, 3), (2, 3)`, the answer is `([[3], [1, 2], [0]], [])`. For 4 nodes and the edges `(0, 1), (1, 2), (2, 1), (2, 3)`, the answer is `([[3]], [0, 1, 2])`.
2. **Undirected graph:** Implement `peel_undirected(node_count, edges)`. A node can go in a round when it has at most one neighbor that is still present. For the path `(0, 1), (1, 2)` on 3 nodes, the answer is `([[0, 2], [1]], [])`. For a triangle `0, 1, 2` with an extra edge `(2, 3)`, the answer is `([[3]], [0, 1, 2])`.

## Follow-ups

The source gives no wording beyond the graph follow-up. These are mine.

1. What goes wrong if two parents share a child, so that the "tree" is really a directed graph?
2. How do you detect a cycle in the directed version, and what do you return?
3. The tree has $10^5$ nodes in one chain. Does your code still work?
4. The interviewer wants the nodes really detached from the tree. What changes?
5. Each node is a build task, and an edge points to a task that must finish first. What do the rounds mean, and how few rounds are possible?
6. A new leaf is added below an existing node. How do you update the round numbers without starting again?
7. Does the undirected version give the same rounds as the rooted version when the graph is a tree?

## Assumptions

- An empty tree gives an empty list of rounds.
- Removal is simultaneous. A node that becomes a leaf during a round waits for the next round.
- The order inside a round is left to right in the tree. The public problem accepts any order, and I fix one so that tests are exact.
- `find_leaves` returns values, and it does not change the tree.
- Each node object appears once in the tree. If a node can be reached in two ways, `find_leaves` raises `ValueError`. This also covers a loop back to an ancestor.
- In the graph variants, `node_count` is an integer of at least 0. Each edge is a pair of integers from 0 to `node_count - 1`. A negative label, a label that is too large, a `bool`, or an edge that is not a pair raises `ValueError`.
- An edge that is listed twice counts once. In the undirected graph, `(u, v)` and `(v, u)` are the same edge.
- In the directed graph, an edge from a node to itself is a cycle, so that node is stuck. In the undirected graph, such an edge raises `ValueError`.
- In the directed graph, a node that can reach a cycle is stuck too, because the nodes it points to never all go away.
- A node with no edges goes in the first round. In the undirected graph, two last nodes joined by one edge go in the same round.
