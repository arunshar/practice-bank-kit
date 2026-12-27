# f030: Delete a node from a forest stored as a parent array

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level untagged | round phone screen, 60 min | reported Jun 2026 | mentions 1 | difficulty medium

**Source:** a reported Snowflake interview (Jun 2026). The full question page was available. It showed no worked example and no function signature, so the signatures and all examples here are ours.

## Problem

A forest with $n$ nodes is stored in one integer array called `parent`. The nodes are numbered 0 to $n - 1$. The value `parent[i]` is the number of the parent of node `i`. A root is its own parent, so `parent[i] == i` holds exactly for the roots.

You receive `parent` and the number `node` of one node to delete. Return the parent array of the forest that remains.

The result must follow the same rules as the input. It has $n - 1$ entries, and its nodes are numbered 0 to $n - 2$ with no gap. The surviving nodes keep their relative order, so every node that had a number above `node` moves down by one.

The prompt does not say what happens to the direct children of the deleted node. You are expected to ask about this before you code. The base version uses the rule that the report calls common, in which each direct child becomes a root and keeps its own subtree.

Write `delete_node(parent, node)`, and leave the input array unchanged.

## Examples

The source gave no examples. These five are ours, and they cover the edge cases that the source lists in words.

**Example 1 (a middle node):** `parent = [0, 0, 0, 1, 1]`, `node = 1`, result `[0, 0, 2, 3]`. Old nodes 3 and 4 were children of node 1, and they are now roots 2 and 3.

**Example 2 (a root with two children):** `parent = [0, 0, 0, 1, 2]`, `node = 0`, result `[0, 1, 0, 1]`. Old nodes 1 and 2 are now roots 0 and 1, and each keeps its own child.

**Example 3 (parents with a higher number than the deleted node):** `parent = [3, 0, 2, 3, 0]`, `node = 1`, result `[2, 1, 2, 0]`. Old node 3 is now node 2, so the entry of node 0 changes from 3 to 2.

**Example 4 (a leaf, with several roots):** `parent = [0, 1, 1, 0]`, `node = 2`, result `[0, 1, 0]`.

**Example 5 (the only node):** `parent = [0]`, `node = 0`, result `[]`.

## Constraints

- The source says that the input is a valid forest and holds no null entries. It gives no size limit.
- We use $1 \le n \le 10^5$ for practice. A tree may be a single chain of $n$ nodes.
- `node` is a number from 0 to $n - 1$.
- A parent may have a higher or a lower number than its child.

## Variants

The source says only that the child rule must be agreed with the interviewer. Variant A is the other natural answer to that question. Variants B to D are ours.

**Variant A (attach the children to the grandparent):** Each direct child of the deleted node becomes a child of the deleted node's parent. If the deleted node was a root, each child becomes a root. Write `delete_node_keep_ancestry(parent, node)`. Example 1 then gives `[0, 0, 0, 0]`.

**Variant B (delete the whole subtree):** The deleted node and all of its descendants disappear. Write `delete_subtree(parent, node)`. Example 1 then gives `[0, 0]`.

**Variant C (delete several nodes at once):** You receive a collection of node numbers, and all of them refer to the original numbering. Write `delete_nodes(parent, nodes)` for the base rule, where a survivor whose parent was deleted becomes a root. Write `delete_nodes_keep_ancestry(parent, nodes)` for the rule of Variant A, where such a survivor attaches to its nearest surviving ancestor, or becomes a root if it has none. For `parent = [0, 0, 1, 2, 3]` and `nodes = {1, 2}`, the results are `[0, 1, 1]` and `[0, 0, 1]`.

**Variant D (change the given list):** Do the base deletion inside the given list with constant extra memory. Write `delete_node_in_place(parent, node)`, which returns nothing.

## Follow-ups

The source lists no follow-ups. These are ours, and they are likely next questions.

1. Which one sentence would you use to settle the child rule before you code?
2. The input is guaranteed valid. How would you check that claim if it were not? Write `is_valid_forest(parent)`.
3. Deletions now arrive one at a time, and there are many of them. How do you avoid paying for the whole array on each one?
4. The caller holds node numbers from before the deletion. How can the caller still use them afterwards?
5. The survivors may now be numbered in any order. Does that make one deletion cheaper?
6. Which tests would you write first?

## Assumptions

1. **Child rule:** The base function turns each direct child of the deleted node into a root. Grandchildren keep their parents.
2. **Numbering:** Survivors keep their relative order. The source describes this by lowering the numbers above the deleted one by one.
3. **Deleted root under Variant A:** No grandparent exists, so each child becomes a separate root. No child is chosen to lead its siblings.
4. **Input array:** Every function except `delete_node_in_place` leaves the input unchanged and returns a new list.
5. **Bad node numbers:** A `node` that is negative, too large, or not an integer raises `ValueError`. A Boolean counts as not an integer. Deleting from an empty forest raises `ValueError`, because no valid node number exists.
6. **Bad parent arrays:** The source promises valid input. The functions that return a list still raise `ValueError` for an entry out of range or a cycle of two or more nodes. `delete_node_in_place` checks the range of each entry but does not look for cycles. It leaves the list unchanged when it raises.
7. **Several deletions:** Repeated numbers in `nodes` count once. An empty collection returns a copy of the input.
8. **Empty forest:** `is_valid_forest([])` is true, because the result of deleting the only node must be valid.
