# u105: Longest path of consecutive values in a binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** Jan 2026 (last asked 2026-01-11) | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Uber interview (Jan 2026). The test tools are adapted from a related tree question in the meta bank (m030).

## Problem

You receive the root of a binary tree, and every node holds an integer. A path moves along parent and child links and never visits a node twice. A path is consecutive when its values go up by exactly 1 at every step, or go down by exactly 1 at every step.

Return the number of nodes on the longest consecutive path in the tree.

- The direction must stay the same along the whole path. The values 1, 2, 3, 4 are fine, and so are 4, 3, 2, 1. The values 1, 2, 4, 3 are not.
- The path may climb from a child to its parent and then go down to the other child. It does not have to run only downward.

Write `longest_consecutive(root)`. A node has the fields `val`, `left` and `right`, and a missing child is `None`. The source shows no function name, so this name is mine.

## Examples

The first two rows come from the source. The other rows are mine. Trees are written level by level, and `null` marks a missing child.

| Tree | Result | Reason |
|---|---|---|
| `[1, 2, 3]` | 2 | The path 1, 2 is the longest. The values 2, 1, 3 do not work. |
| `[2, 1, 3]` | 3 | The path 1, 2, 3 passes through the root. |
| `[5]` | 1 | A single node is a path. |
| `[2, 3, 3]` | 2 | The path 3, 2, 3 changes direction, so it does not count. |
| `[4, 4, 4]` | 1 | Equal neighbors are not consecutive. |
| `[9, 3, null, 2, 4, 1, null, null, 5]` | 5 | The path 1, 2, 3, 4, 5 does not touch the root. |

## Constraints

- The tree has 1 to $3 \cdot 10^4$ nodes.
- Every value is an integer from $-3 \cdot 10^4$ to $3 \cdot 10^4$.

## Variants

The source lists no variants. These three are mine.

1. **Downward only:** The path must start at a node and go only from parent to child, and its values must go up by 1 at every step. Return the number of nodes. Write `longest_downward_increasing(root)`. For `[2, 1, 3]` the result is 2, and for `[3, 2, 1]` it is 1.
2. **Return the path itself:** Return the nodes of one longest consecutive path, with values in increasing order. Write `longest_consecutive_nodes(root)`.
3. **Any undirected graph:** Node `i` holds `values[i]`, and `edges` is a list of pairs of node numbers. The graph may have cycles and separate parts. Return the number of nodes on the longest consecutive path. Write `longest_consecutive_in_graph(values, edges)`. For `values = [1, 2, 3, 2]` and the cycle `[(0,1),(1,2),(2,3),(3,0)]` the result is 3.

## Follow-ups

The source lists no follow-ups. These are mine.

1. What happens to your code when the tree is one chain of $3 \cdot 10^4$ nodes?
2. What changes if a node can have many children?
3. What changes if neighbors may differ by 1 in either direction, so that 3, 2, 3 counts?
4. The value of one node changes, and you need the new answer. What would you store?
5. The tree is too large for one machine. How do you split the work?

## Assumptions

- **Length unit:** The result counts nodes, as in the source's examples.
- **Empty tree:** `None` gives 0, and variant 2 gives an empty list. The source's limits start at one node.
- **Repeated values:** Values may repeat, and two nodes with equal values are different nodes.
- **Ties in variant 2:** Any longest path is accepted.
- **Real tree:** The tree functions trust that the input is a tree, so no node is shared and there is no cycle.
- **Values:** The tree functions do not check the values. The graph function raises `ValueError` for a value or a node number that is not an integer. A boolean is not accepted.
- **Graph input:** Node numbers run from 0 to `len(values) - 1`. Any other number raises `ValueError`, and so does an entry that is not a pair. Repeated edges and edges from a node to itself are allowed, and they change nothing. An empty `values` list with no edges gives 0.
- **Input safety:** No function changes its input.
