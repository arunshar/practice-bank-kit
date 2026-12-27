# f061: Step-by-step directions between two binary tree nodes

**Metadata:** kind coding. Topic trees, tries and linked lists. Roles: SWE. Level: not stated. Round: not stated. Reported month: not stated. Mentions: 1 (single report). Difficulty: medium.

**Source:** a reported Snowflake interview (month not stated). Only the title and a one-sentence summary were available. The summary says that a binary tree has $n$ nodes and that each node has its own value from 1 to $n$. The rest of this page follows the standard published form of this well-known problem, and I chose the details that the source does not show.

## Problem

You receive the root of a binary tree with $n$ nodes. The values are the integers from 1 to $n$, and each value appears exactly once. You also receive two of these values, `start` and `dest`.

Give the shortest walk through the tree from the node `start` to the node `dest`. Each step moves along one edge, and you write one letter for it:

- `L` moves from a node to its left child.
- `R` moves from a node to its right child.
- `U` moves from a node to its parent.

Return the letters as one string, in the order of the steps.

Implement `directions(root, start, dest)`. Each node has the fields `val`, `left` and `right`. It has no link to its parent.

## Examples

The source shows no examples. The first example is the one in the record of this question, and it comes from the standard form of the problem. The other examples are mine.

Trees are written level by level. A `null` marks a missing child, and a missing child gets no entries for its own children.

```text
[5,1,2,3,null,6,4]

        5
       / \
      1   2
     /   / \
    3   6   4
```

| Tree | start | dest | Result | Walk |
|---|---|---|---|---|
| `[5,1,2,3,null,6,4]` | 3 | 6 | `UURL` | 3, 1, 5, 2, 6 |
| `[5,1,2,3,null,6,4]` | 6 | 3 | `UULL` | 6, 2, 5, 1, 3 |
| `[5,1,2,3,null,6,4]` | 5 | 4 | `RR` | 5, 2, 4 |
| `[5,1,2,3,null,6,4]` | 4 | 5 | `UU` | 4, 2, 5 |
| `[5,1,2,3,null,6,4]` | 6 | 4 | `UR` | 6, 2, 4 |
| `[2,1]` | 2 | 1 | `L` | 2, 1 |

## Constraints

- The values are exactly the integers 1 to $n$, with no repeats. This rule comes from the source.
- The number of nodes satisfies $1 \le n \le 10^5$. This limit is mine.
- The tree can be one long chain. This condition is mine.
- `start` and `dest` are both values in the tree.

## Variants

The source shows no variants. I added these two for practice.

1. **Parent links:** Each node also has a field `parent`, which is `None` at the root. You receive the two node objects and you do not receive the root. The values may repeat here. Implement `directions_with_parents(start, dest)`.
2. **Many questions about one tree:** The tree does not change, and you must answer many pairs. Implement a class `DirectionIndex(root)` with the method `directions(start, dest)`. In the example tree, the pairs (6, 4) and (3, 6) give `UR` and `UURL`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added:

1. Why is there only one shortest walk?
2. What happens on a chain of $10^5$ nodes?
3. How do you reduce the extra memory when the tree is large but not deep?
4. What changes when many pairs are asked and only the number of steps is needed?
5. How would you extend the answer to nodes with any number of children?
6. What changes when the tree is a binary search tree?

## Assumptions

- **Output form:** The answer is a string of `L`, `R` and `U`. The source summary does not show the output, so this comes from the standard form.
- **Same node:** When `start` equals `dest`, the walk has no steps and the result is the empty string. The standard form rules this case out.
- **Missing target:** A `start` or `dest` that is not in the tree raises `ValueError`. This covers 0, negative numbers, numbers above $n$ and values that are not integers. An empty tree has no nodes, so every query on it raises `ValueError`.
- **Bad values:** A tree whose values are not exactly 1 to $n$ raises `ValueError`. A repeated value is one such case.
- **Input shape:** In the base problem and in variant 2, a node that is reached twice shows up as a repeated value, so it also raises `ValueError`.
- **Parent links:** Nodes are compared by identity, so repeated values are safe. Two nodes in different trees raise `ValueError`. A parent on the walk that does not list the node as its child also raises `ValueError`. The code does not check for a cycle of parent links.
- **Unchanged tree:** `DirectionIndex` answers for the tree as it was when the index was built.
