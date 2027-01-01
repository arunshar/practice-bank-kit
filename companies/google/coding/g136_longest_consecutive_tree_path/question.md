# g136: Longest path of consecutive values in a binary tree

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level not stated, round phone screen (45 minutes), last asked July 2026 (2 Jul 2026), mentions 1, difficulty medium, frequency single report.

**Source:** a reported Google interview (Jul 2026). The page lists the round as a phone screen, while its one linked report describes an onsite loop. The page gives the base task and one follow-up. It gives no worked example and no limits. It names three cases to trace by hand: a single node, equal values, and a path that uses both branches of a node.

## Problem

You get the root of a binary tree in which every node holds an integer.

**Base task:** Find the longest path that only goes down, from a parent to one of its children at each step, where each value is exactly the parent's value plus 1. Return its length. The path may start at any node.

**Follow-up from the source:** The path may now run through the tree in any direction. It can climb from one branch to a node and go down into the other branch. Read from one of its two ends, each value must still be the previous value plus 1.

Length means the number of nodes here. The source says that you should ask about nodes or edges, and that candidates usually count nodes.

Write `longest_rising_path(root)` for the base task and `longest_path_any_direction(root)` for the follow-up. A node is a `TreeNode` with the fields `val`, `left` and `right`, and a missing child is `None`. The function names are mine.

## Examples

These are all mine. Rows 2 to 4 are the three cases that the source names. Trees are written level by level, and `null` marks a missing child.

| # | Tree | Base task | Any direction | Reason |
|---|---|---|---|---|
| 1 | `[1, null, 3, 2, 4, null, null, null, 5]` | 3 | 4 | Going down gives 3, 4, 5. Any direction also adds the 2 on the other side of the 3. |
| 2 | `[4]` | 1 | 1 | One node is a path of length 1. |
| 3 | `[7, 7, 7]` | 1 | 1 | Equal values never follow each other. |
| 4 | `[2, 1, 3]` | 2 | 3 | The path 1, 2, 3 passes through the root. |
| 5 | `[5, 4, 4, 3, null, null, 6]` | 1 | 3 | The path 3, 4, 5 only climbs. |
| 6 | `[4, 5, 5]` | 2 | 2 | The walk 5, 4, 5 is not allowed, because it falls and then rises. |
| 7 | `[]` | 0 | 0 | The empty tree gives 0. |

## Constraints

The source states no limits. I use these:

- The tree has 0 to $10^5$ nodes.
- The tree may be one long chain, so its height can reach $10^5$.
- Values are integers of any sign, and they may repeat.

## Variants

These are mine, for practice.

1. **Return the path:** Write `longest_path_nodes(root)`, which returns the nodes of one longest path in any direction, with the smallest value first. The empty tree gives `[]`.
2. **Any graph:** The nodes are labeled 0 to `n - 1`, `values[i]` is the value of node `i`, and `edges` is a list of undirected pairs. The edges may form cycles. Write `longest_path_in_graph(values, edges)`, which returns the number of nodes on the longest path whose values rise by 1.
   - `values = [3, 2, 4, 4, 5]` and `edges = [(0, 1), (0, 2), (0, 3), (3, 4)]` give 4.
   - `values = [1, 2, 3, 2]` and `edges = [(0, 1), (1, 2), (2, 3), (3, 0)]` give 3.

## Follow-ups

The any-direction version above is the only follow-up in the source. These are mine.

1. What changes if the length counts edges?
2. What happens to your code on a chain of $10^5$ nodes?
3. Neighbors on the path may now differ by 1 in either direction, so 5, 4, 5 is allowed. What changes?
4. The value of one node changes. How do you update the answer without reading the whole tree?
5. How would you test your code?

## Assumptions

- **Direction of the base task:** Values rise on the way down. A chain that falls on the way down does not count in the base task.
- **One direction of change:** In the follow-up, the values rise along the whole path when it is read from its low end. They cannot rise first and fall later.
- **Ties:** Several longest paths can exist. `longest_path_nodes` may return any one of them.
- **Tree input:** The functions trust that the nodes form a tree, so no node is shared and there is no cycle.
- **Graph input:** Repeated edges and self-loops are allowed and change nothing. An edge that is not a pair, or a label that is not an integer from 0 to `n - 1`, raises `ValueError`. `True` and `False` are not labels. With no nodes, the answer is 0.
