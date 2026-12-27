# f063: Count nodes equal to the average of their subtree

**Metadata:** kind coding. Topic trees, tries and linked lists. Roles: untagged. Level: untagged. Round: untagged. Reported month: May 2026. Mentions: 1 in the November 2026 guide. Difficulty: untagged.

**Source:** a reported Snowflake interview (May 2026). Only the title and two keywords were available. The problem below follows the standard public form of this question (LC 2265), so the interviewer's exact wording may differ.

## Problem

You receive the root node of a binary tree with an integer in every node. The subtree of a node holds the node itself and everything below it. The average of a subtree is the sum of its values divided by the number of its nodes, rounded down to an integer.

Return how many nodes have a value equal to the average of their own subtree.

Implement `count_average_nodes(root)`. Each node has the fields `val`, `left` and `right`.

## Examples

Trees are written level by level. A `null` marks a missing child, and a missing child gets no entries for its own children. The source showed no examples.

This example comes from the standard public form of the problem:

| Tree | Result | Reason |
|---|---|---|
| `[4,8,5,0,1,null,6]` | 5 | Every node matches except 8, whose subtree has the sum 9 over 3 nodes. |

These examples are mine:

| Tree | Result | Reason |
|---|---|---|
| `[1]` | 1 | The average of one value is that value. |
| `[2,1]` | 1 | The root has the average 1.5, which rounds down to 1. |
| `[1,1,2]` | 3 | The root has the sum 4 over 3 nodes, which rounds down to 1. |
| `[0,0,0]` | 3 | Zero equals the average of zeros. |

## Constraints

The source shows no limits. These are the limits of the standard form:

- The tree has between 1 and 1000 nodes.
- Each value is an integer between 0 and 1000.
- Values may repeat.

## Variants

The source shows no variants. I added these two for practice:

1. **Exact average:** Drop the rounding. A node counts only when its value equals the true average as a fraction. Implement `count_exact_average_nodes(root)`. The tree `[4,8,5,0,1,null,6]` now gives 4, because the average at node 5 is 5.5.
2. **Parent array:** The input is two lists instead of node objects. Node `i` has the value `values[i]` and the parent `parents[i]`, and a parent of `-1` marks a root. A node may have any number of children, and there may be several roots. The average rounds down again. Implement `count_average_nodes_from_parents(parents, values)`. With `parents = [-1,0,0,1,1,2]` and `values = [4,8,5,0,1,6]` the result is 5. With `parents = [-1,-1,1]` and `values = [7,3,4]` the result is 3.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added:

1. What happens on a tree that is one long chain?
2. What changes when values can be negative?
3. How would you leave the node itself out of its own average?
4. How would you keep the count correct while single values change?
5. How would you handle a tree that is too large for one thread?

## Assumptions

- **Rounding:** The average rounds down, toward negative infinity. The source does not confirm this rule, so ask about it first.
- **Negative values:** The standard limits exclude them, but the functions accept them. An average of -1.5 becomes -2, so `[-2,-1]` gives 2 and `[-1,-2]` gives 1.
- **Subtree:** It includes the node itself. A leaf is therefore equal to its own average and counts.
- **Exact tie:** A node counts only on equality after the rounding rule. The exact variant allows no tolerance.
- **Empty input:** An empty tree gives 0, and two empty lists give 0.
- **Input shape:** The node objects form a real tree, with no cycles and no shared children. The code does not check this.
- **Parent array checks:** The two lists must have equal length. Each parent must be `-1` or a valid index from 0 to $n-1$. The links must not form a cycle, and a node that is its own parent is a cycle. Any violation raises `ValueError`.
- **Depth:** The tree may be one chain, so the code must not depend on Python's recursion limit.
