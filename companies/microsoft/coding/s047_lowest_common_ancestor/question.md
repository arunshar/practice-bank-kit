# s047: Lowest common ancestor in a search tree, then in any binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** MLE | **Level:** not stated | **Round:** onsite coding, round 2 | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (Aug 2026). The source gives the full statement of both parts, one example for each part, and the limits. It names LeetCode 235 for the first part and LeetCode 236 for the second. The answer is reused and adapted from the amazon bank (a024).

## Problem

**Part 1:** You receive the root of a binary search tree and two different nodes of that tree, `p` and `q`. Every value in a node's left subtree is smaller than the node's value, and every value in its right subtree is larger.

A node is a common ancestor of `p` and `q` when its subtree contains both of them. A node belongs to its own subtree, so the answer may be `p` or `q` itself. Return the deepest common ancestor.

Implement `lowest_common_ancestor(root, p, q)`.

**Part 2:** The interviewer then removes the ordering. The input is now an ordinary binary tree, and the values say nothing about where a node is. The task is the same.

Implement `lowest_common_ancestor_any_tree(root, p, q)`.

Each `TreeNode` has the fields `val`, `left` and `right`. The arguments and the result are nodes. They are not values.

## Examples

Examples A and B come from the source. Examples 1 to 4 are mine.

**Example A (part 1):** For `p` = 2 and `q` = 8, the answer is 6.

```text
        6
      /   \
     2     8
    / \   / \
   0   4 7   9
      / \
     3   5
```

**Example B (part 2):** For `p` = 5 and `q` = 1, the answer is 3.

```text
        3
      /   \
     5     1
    / \   / \
   6   2 0   8
      / \
     7   4
```

Examples 1 to 3 use this search tree:

```text
            50
          /    \
        30      70
       /  \    /  \
     20   40  60   80
         /
       35
```

| Example | `p` | `q` | Answer | Reason |
| --- | --- | --- | --- | --- |
| 1 | 20 | 60 | 50 | The targets are on opposite sides of the root. |
| 2 | 30 | 35 | 30 | One target is above the other. |
| 3 | 20 | 35 | 30 | Both targets are deep in the left subtree. |

**Example 4:** The tree is the chain 1, 2, 3, 4, where each node is the right child of the one before it. For `p` = 3 and `q` = 4 the answer is 3.

## Constraints

These limits come from the source and hold for both parts.

- The tree has between 2 and $10^5$ nodes.
- Each value is between $-10^9$ and $10^9$.
- All values are unique.
- `p` and `q` are different nodes, and both are in the tree.

The source gives no limit on the height, so the tree may be a single long chain.

## Variants

The first variant comes from the preparation notes in the source. The other three are mine.

1. **Loop and recursion:** Write the search tree version both with a loop and with recursion, and write the ordinary tree version right after it. The recursive forms are `lowest_common_ancestor_shallow(root, p, q)` and `lowest_common_ancestor_any_tree_shallow(root, p, q)`. They may assume a tree of at most 500 levels. **Example 5:** the root 1 has children 2 and 5, and node 2 has children 4 and 6. This is not a search tree. For the nodes 4 and 6 the answer is node 2.
2. **Values that may be absent:** The input is a search tree and two values. Implement `lowest_common_ancestor_value(root, a, b)`, which returns the value of the answer, or `None` when either value is not in the tree. **Example 6:** in the tree of Example 1, 35 and 20 give 30, while 20 and 65 give `None`.
3. **Many targets:** Implement `lowest_common_ancestor_of_many(root, targets)` for a search tree and a list of nodes. **Example 7:** in the tree of Example 1, 35, 20 and 40 give 30.
4. **Repeated values:** In a search tree, a value equal to a node may appear only in its right subtree. Implement `lowest_common_ancestor_with_duplicates(root, p, q)`. **Example 8:** in the chain 2, 2, 3 to the right, the second 2 and the 3 give the second 2.

## Follow-ups

The first follow-up was asked in the reported round. The next two come from the preparation notes in the source. The last four are mine.

1. What changes when the tree is an ordinary binary tree with no ordering?
2. Why is the node that you return in part 1 the lowest common ancestor?
3. Trace both versions on a case where one target is an ancestor of the other. Why is the result right?
4. What does your code do when a target is missing from the tree?
5. The tree has $10^5$ nodes in one chain. Which of your versions still work?
6. What changes when each node has a pointer to its parent and you do not get the root?
7. How would you answer a very large number of queries on a tree that does not change?

## Assumptions

1. **Interface:** The functions take nodes and return a node, as in the source.
2. **Own ancestor:** A node is an ancestor of itself.
3. **Same node twice:** The source promises two different nodes. If both targets are the same node, the functions return that node.
4. **Target order:** Swapping `p` and `q` does not change the answer.
5. **Missing input:** A root or target that is `None` raises `ValueError`. The one exception is `lowest_common_ancestor_value`, which returns `None` for an empty tree.
6. **Missing target:** `lowest_common_ancestor_any_tree` raises `ValueError` when a target is not in the tree, and `lowest_common_ancestor_value` returns `None`. The other functions trust the caller, so their result is not defined for a target outside the tree.
7. **Valid tree:** The functions do not check that a search tree follows the search order.
8. **Ties:** In part 1, no two values are equal. In part 2, the code compares nodes and not values, so it also works when values repeat. In variant 4, an equal value goes right and never left.
9. **Many targets:** The list may repeat a node. One target gives that target back. An empty list raises `ValueError`.
10. **Depth:** The two `shallow` functions are defined for at most 500 levels. All other functions work on a chain of $10^5$ nodes.
11. **Input changes:** The functions do not modify the tree.
