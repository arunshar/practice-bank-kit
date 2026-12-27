# m030: Longest path between two nodes of a tree

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE, MLE, Infra Eng | level not stated | round not stated, listed as 40 minutes | reported month not stated | mentions 2

**Source:** a reported Meta interview (month not stated). Only a short summary was available. It names the task and points to two standard forms, LeetCode 543 (binary tree) and LeetCode 1245 (tree given as edges). It gives no examples, limits or follow-ups, so everything beyond the task itself is mine.

## Problem

You receive the root of a binary tree. Choose two nodes, and walk from one to the other along parent and child links without visiting any node twice. The length of this walk is the number of links it uses. Return the largest length over all choices of two nodes.

The best walk may or may not pass through the root.

Write `longest_path_binary(root)`. A node has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

All of these examples are mine. Trees are written level by level, and `null` marks a missing child.

| Tree | Result | Reason |
|---|---|---|
| `[1, 2, 3, 4, null, null, 5, 6]` | 5 | The walk 6, 4, 2, 1, 3, 5 uses five links. |
| `[1, 2, null, 3, 6, 4, null, null, 7, 5, null, null, 8]` | 6 | The walk 5, 4, 3, 2, 6, 7, 8 does not pass through the root. |
| `[1, 2]` | 1 | The two nodes share one link. |
| `[1]` | 0 | A single node has no links to use. |
| `[]` | 0 | The empty tree is defined to give 0. |

## Constraints

The source states no limits. I chose these:

- The tree has 0 to $10^5$ nodes.
- The tree may be one long chain, so its height can reach $10^5$.
- Node values may repeat, and they do not affect the answer.

## Variants

1. **Tree given as edges (named by the source, contract mine):** The tree has `n` nodes labeled `0` to `n - 1`, and a node may have any number of neighbors. You receive a list of `n - 1` undirected pairs. Return the largest number of edges on a path between two nodes. Write `longest_path_edges(edges)`.
   - `[(0, 1), (1, 2), (2, 3), (1, 4), (4, 5)]` gives 4, from the path 3, 2, 1, 4, 5.
   - `[(0, 1), (0, 2), (0, 3)]` gives 2.
   - `[]` gives 0, because the tree is the single node 0.
2. **Return the path itself (mine):** The input is the same as in variant 1. Return the labels along one longest path, in order. Write `longest_path_nodes(edges)`. The first example above can give `[3, 2, 1, 4, 5]` or its reverse.
3. **Weighted edges (mine):** Each edge is `(u, v, weight)`, and the length of a path is the sum of its weights. A weight may be negative. Return the largest length. Write `longest_weighted_path(edges)`.
   - `[(0, 1, 4), (1, 2, -3), (1, 3, 2), (3, 4, 5)]` gives 11, from the path 0, 1, 3, 4.
   - `[(0, 1, -5), (1, 2, 3)]` gives 3, from the path 1, 2.
   - `[(0, 1, -2)]` gives 0, because a path may stay at one node.

## Follow-ups

These are all mine:

1. What changes if the length must count nodes instead of edges?
2. What happens to your code on a chain of $10^5$ nodes?
3. For every node, how would you find the distance to the node farthest from it?
4. The tree grows by one leaf at a time. How would you report the longest path after each addition?
5. What changes if the input can contain cycles?

## Assumptions

- **Length unit:** The length counts edges. The source does not say, so confirm this first.
- **Zero-length path:** The two chosen nodes may be the same node. A single node gives 0, and so does the empty binary tree.
- **Ties:** Several paths can share the largest length. The length functions are not affected. `longest_path_nodes` may return any one of them, in either direction.
- **Node count:** In the edge forms, `n` is `len(edges) + 1`. An empty list therefore means one node with the label 0.
- **Bad edge lists:** A label that is not an integer from `0` to `n - 1` raises `ValueError`. So does a list that does not form one tree, for example because of a self-loop, a repeated edge, a cycle or a disconnected part.
- **Booleans:** `True` and `False` are not accepted as labels or weights, and they raise `ValueError`.
- **Weights:** Weights are integers of any sign. Any other type raises `ValueError`. When every weight is negative, the answer is 0.
- **Binary tree input:** `longest_path_binary` trusts that the nodes form a real tree, so no node is shared and there is no cycle.
- **Input safety:** No function changes its input.
