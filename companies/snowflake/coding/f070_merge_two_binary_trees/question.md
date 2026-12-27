# f070: Merge two binary trees

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty untagged | roles not stated | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Snowflake interview (month not stated). Only the title was available. The problem below follows the standard public form of this question (LC 617), so the interviewer's exact wording may differ.

## Problem

You receive the roots of two binary trees with an integer in every node. Place one tree on top of the other so that the two roots line up. A position is the series of left and right steps that leads to it from the root.

Build the merged tree by these rules:

- When both trees have a node at a position, the merged tree has a node there with the sum of the two values.
- When only one tree has a node at a position, the merged tree has a node there with that value.
- When neither tree has a node at a position, the merged tree has none there either.

Return the root of the merged tree. Do not change the two input trees.

Implement `merge_trees(first, second)`. Each node has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

Trees are written level by level. A `null` marks a missing child, and a missing child gets no entries for its own children. The source showed no examples.

This example comes from the standard public form of the problem:

| First | Second | Merged |
|---|---|---|
| `[1,3,2,5]` | `[2,1,3,null,4,null,7]` | `[3,4,5,5,4,null,7]` |

These examples are mine:

| First | Second | Merged | Reason |
|---|---|---|---|
| `[1]` | `[1]` | `[2]` | The two roots line up. |
| `[1,2]` | `[1,null,3]` | `[2,2,3]` | The children sit at different positions, so both stay. |
| `[1,null,2,null,3]` | `[4,5]` | `[5,5,2,null,null,null,3]` | The lower right part exists only in the first tree. |
| `[5]` | `[-5]` | `[0]` | A sum of zero still gives a node. |
| `[]` | `[1,2]` | `[1,2]` | An empty tree adds nothing. |
| `[]` | `[]` | `[]` | Neither tree has any node. |

## Constraints

The source states no limits. I chose these:

- Each tree has 0 to $10^5$ nodes.
- A tree may be one long chain, so its height can reach $10^5$.
- Values are integers of any sign, and they may repeat.

## Variants

The source shows no variants. I added these two for practice:

1. **Inputs may be changed:** The caller no longer needs the two input trees. Create no new nodes, and return the root of the merged tree. Implement `merge_trees_in_place(first, second)`.
2. **Many trees:** The input is a list of roots, and some of them may be empty. Add up all values that share a position. Do not change the inputs. Implement `merge_many_trees(roots)`. The trees `[1,2]`, `[]`, `[10,null,3]` and `[100,20]` give `[111,22,3]`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added:

1. What happens to your code on a chain of $10^5$ nodes?
2. The inputs must stay unchanged, but the result may share nodes with them. What do you gain, and what is the risk?
3. How would you merge with a different rule, such as the maximum or the value of the second tree?
4. How would you merge many trees, and does the order of merging matter?
5. Each tree is stored as a table with one row per node. How would you merge two of them in SQL?

## Assumptions

- **Changing the inputs:** The source does not say whether this is allowed, so ask first. The base function leaves both inputs unchanged, and variant 1 covers the other answer.
- **Sharing nodes:** The result of `merge_trees` and `merge_many_trees` shares no node object with any input. A later change to an input therefore does not affect the result.
- **Alignment:** Nodes match by position only. Equal values at different positions are not matched.
- **Zero values:** A node with the value 0 is a real node. A sum of 0 does not remove a node.
- **Empty input:** An empty tree is `None`. Merging only empty trees, or an empty list of roots, gives `None`.
- **Same tree twice:** `merge_trees(t, t)` is allowed and doubles every value.
- **In-place result:** When both roots exist, the result is the `first` root object. When only one root exists, the result is that root object. The caller must not use `second` afterwards, because its nodes may now belong to the result.
- **In-place inputs:** The two trees given to `merge_trees_in_place` share no nodes with each other. The code does not check this.
- **Input shape:** The nodes form real trees, with no cycles and no node that has two parents. The code does not check this.
- **Depth:** A tree may be one chain, so the code must not depend on Python's recursion limit.
