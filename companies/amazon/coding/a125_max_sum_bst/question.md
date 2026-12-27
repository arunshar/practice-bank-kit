# a125: Maximum Sum BST in a Binary Tree

**Metadata:** kind coding | topic trees, tries and linked lists | roles not stated | level not stated | round not stated | reported month not stated | mentions 1 (a default count) | difficulty not stated

**Source:** a reported Amazon interview (undated). Only the title was available. The title appeared in a long list of coding problems, with no statement, example or report attached. The problem below is the standard form that the title names, which is LeetCode 1373. All examples, limits, variants and follow-ups are mine.

## Problem

You are given the root of a binary tree. Each node holds an integer, and the integer may be negative.

A subtree is one node together with all of its descendants. A subtree is a binary search tree (BST) when every node in it follows two rules:

- Every value in the node's left subtree is smaller than the node's value.
- Every value in the node's right subtree is larger than the node's value.

Add up the values in each subtree that is a BST. Return the largest of these sums. Return 0 when every such sum is negative, or when the tree is empty.

Implement `max_sum_bst(root)`. A node is a `TreeNode` with the fields `value`, `left` and `right`.

## Examples

The source shows no examples. All of these are mine.

```text
A:        5            B:       10          C:   -3
        /   \                  /  \             /
       9     3                5    15         -8
      / \   / \              / \
     2  12 1   4            2   7

D:        2            E:       10          F:    5
        /   \                  /  \              /
      -9     6                5    15           5
            / \              / \
           5   8            2   12
```

| tree | answer | reason |
|---|---|---|
| A | 23 | The subtree at 9 is a BST with sum 2 + 9 + 12. The subtree at 3 gives 8. The whole tree is not a BST. |
| B | 39 | The whole tree is a BST. |
| C | 0 | Both subtrees are BSTs, but their sums are -8 and -11. |
| D | 19 | The whole tree is a BST with sum 12. The subtree at 6 does better with 5 + 6 + 8. |
| E | 19 | The 12 sits on the left side of 10, so the whole tree is not a BST. The subtree at 5 gives 2 + 5 + 12. |
| F | 5 | Equal values break the rule, so only the lower node counts. |
| empty | 0 | There is no node to add. |

## Constraints

- The source gives no limits.
- My working target follows the usual form of the problem: up to 40,000 nodes, with values from -40,000 to 40,000.
- The tree may be one long chain, so its depth can equal the number of nodes.

## Variants

All of these are mine.

1. **At least one node:** The answer must come from a real subtree, so it may be negative. Implement `max_sum_nonempty_bst(root)`. Example C then returns -8.
2. **Most nodes:** Return the number of nodes in the largest BST subtree, which is LeetCode 333. Implement `largest_bst_size(root)`. The answers for A to F are 3, 5, 2, 5, 3 and 1.
3. **Return the subtree:** Return the root node of the winning subtree. Implement `max_sum_bst_subtree(root)`. Example D returns the node that holds 6.

## Follow-ups

All of these are mine.

1. **Repeated values:** What changes if a value equal to the parent is allowed on the right side?
2. **Very deep trees:** What happens to your code on a chain of 40,000 nodes?
3. **Changing values:** Node values change one at a time, and you must report the new answer after each change. What would you store?
4. **Connected pieces:** Suppose you may cut off any branches below the chosen top node, so the piece only has to be connected. How does the problem change?

## Assumptions

- **Subtree:** A subtree includes every descendant of its top node. You may not drop a branch.
- **Equal values:** The comparison is strict on both sides. A repeated value inside a subtree means that the subtree is not a BST.
- **Single node:** One node alone is a BST.
- **Negative or zero sums:** `max_sum_bst` returns 0 when the best sum is negative or zero, and also for an empty tree.
- **Empty tree in the variants:** `max_sum_nonempty_bst` raises `ValueError` because no subtree exists. `largest_bst_size` returns 0, and `max_sum_bst_subtree` returns `None`.
- **No positive sum:** `max_sum_bst_subtree` returns `None` when no BST subtree has a sum above 0. An answer of 0 therefore maps to no node.
- **Ties between subtrees:** `max_sum_bst_subtree` prefers the inner subtree when one tied subtree contains the other. Otherwise it prefers the one further to the left.
- **Values:** Every value must be an `int`. Any other type raises `ValueError`, and `bool` is rejected too.
- **Shape:** A node that can be reached twice, through a shared child or a cycle, raises `ValueError`.
- **Input safety:** The functions do not change the tree.
