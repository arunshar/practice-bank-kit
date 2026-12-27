# f065: Perfect binary tree check with a minimum-edit follow-up

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Last reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Snowflake interview (Oct 2026). Only the title and two keywords were available: binary tree, and a follow-up on minimum edits. Two related bare titles name the same task: the fewest operations that make a perfect binary tree, and a perfect tree check with the fewest node edits. The signatures, the edit rules, the examples and the variants below are mine.

## Problem

You get the root of a binary tree. A tree is **perfect** when every node that is not a leaf has two children and all leaves have the same depth. A perfect tree with $h$ levels therefore has $2^h - 1$ nodes.

**Part 1:** Return whether the tree is perfect.

**Part 2:** One edit adds one new leaf in an empty child position, or removes one leaf. Return the smallest number of edits that makes the tree perfect. Nodes that stay in the tree keep their positions, and node values do not matter.

Write these functions:

```python
is_perfect(root) -> bool
min_edits(root) -> int
best_edit_plan(root) -> EditPlan   # (levels, additions, removals)
```

`EditPlan` describes the final tree and the work. `levels` is the number of levels in the final tree. When two final trees need the same number of edits, return the plan with fewer levels.

`TreeNode(val, left=None, right=None)` is one node, and `None` is the empty tree.

## Examples

The source shows no examples. All of these are mine. A tree is written level by level from left to right, and `.` marks a missing child of a listed node.

| Tree | Perfect | `min_edits` | `best_edit_plan` |
|---|---|---|---|
| empty | True | 0 | (0, 0, 0) |
| 1 | True | 0 | (1, 0, 0) |
| 1, 2 3, 4 5 6 7 | True | 0 | (3, 0, 0) |
| 1, 2 . | False | 1 | (1, 0, 1) |
| 1, 2 3, 4 5 6 . | False | 1 | (3, 1, 0) |
| 1, 2 3, 4 . . ., 8 . | False | 2 | (2, 0, 2) |
| 1, 2 3, 4 5 6 ., 7 . . . . . | False | 2 | (3, 1, 1) |

The last tree looks like this. One edit adds the missing right child of 3, and one edit removes 7.

```text
          1
        /   \
       2     3
      / \   /
     4   5 6
    /
   7
```

## Constraints

- The source gives no size limits. The tests use up to 200,000 nodes, and one test tree is a single chain of that length.
- The input tree must not be changed.

## Variants

All of these are mine. They cover other rules that an interviewer could mean by an edit.

1. **Only additions:** `min_additions(root)` returns the fewest added nodes when nothing may be removed.
2. **Only removals:** `min_removals(root)` returns the fewest removed nodes when nothing may be added.
3. **Different prices:** `min_cost(root, add_cost, remove_cost)` returns the lowest total price when an addition and a removal cost different amounts.
4. **Nodes may move:** `min_edits_with_free_moves(root)` returns the fewest added or removed nodes when moving a node to another position is free.
5. **Build the result:** `make_perfect(root, fill_value=0)` returns a new perfect tree that follows `best_edit_plan`. Kept nodes keep their values, and added nodes get `fill_value`.

## Follow-ups

The source names one follow-up, which is Part 2 above. These are likely next questions, and they are mine.

1. Can you check for a perfect tree with less memory than one whole level?
2. The tree changes all the time, one leaf at a time. How do you answer both questions quickly after each change?
3. The tree is too large for one machine or one thread. How do you split the work?
4. What changes if a removal may take out the root, so that any subtree can become the final tree?
5. What changes if one edit removes a whole subtree?

## Assumptions

- **Allowed edits:** One edit adds or removes exactly one node. The source does not say this, so ask first.
- **Empty tree:** It is perfect with zero levels, so it needs zero edits. If the interviewer says that it is not perfect, its answer is 1 and no other answer changes.
- **Positions:** A left child stays a left child. Edits never move a node or swap two children.
- **Leaf edits only:** The tree stays connected after every edit. To remove an inner node, first remove everything below it.
- **Ties:** `best_edit_plan` returns the plan with fewer levels. A single node with one child ties between removing the child and adding its sibling, so the answer is `(1, 0, 1)`.
- **Values:** They are never compared. Two nodes may hold the same value.
- **Prices:** `add_cost` and `remove_cost` are integers of at least 1. Other values, including `True`, raise `ValueError`.
- **Valid input:** The input is a real tree, with no cycle and no node that has two parents. The functions do not check this.
