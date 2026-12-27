# m013: Lowest common ancestor in binary, search and N-ary trees

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE, MLE, Infra Eng | **Level:** not stated | **Round:** phone screen, onsite coding (about 40 minutes) | **Reported month:** Aug 2026 | **Mentions:** 4

**Source:** a reported Meta interview (Aug 2026). Only a short summary was available. It names the LeetCode problems 235, 236 and 1644 and lists the variants, but it gives no full statement and no examples. The wording, the limits and the examples below are mine.

## Problem

You are given the root of a binary tree and two of its nodes, `p` and `q`. The values follow no order and they can repeat.

A node's ancestors are the node itself, its parent, its parent's parent, and so on up to the root. A common ancestor of `p` and `q` is a node that is an ancestor of both. Return the common ancestor that is farthest from the root. This node is the lowest common ancestor (LCA).

Both targets are guaranteed to be in the tree in this base form (LeetCode 236).

**API to implement:**

```python
class TreeNode:            # given: val, left, right
def lowest_common_ancestor(root, p, q) -> TreeNode
```

The arguments and the result are node objects. They are not values.

## Examples

No example came from the source. All of the examples below are mine.

This tree is written level by level, and `null` marks a missing child: `[10,4,15,2,7,null,20,null,null,6,9]`.

```text
          10
        /    \
       4      15
      / \       \
     2   7       20
        / \
       6   9
```

| p | q | Answer | Reason |
| --- | --- | --- | --- |
| 6 | 9 | 7 | They are the two children of 7. |
| 2 | 9 | 4 | They lie on different sides of 4. |
| 7 | 9 | 7 | A node is an ancestor of itself. |
| 6 | 20 | 10 | They lie on different sides of the root. |
| 4 | 4 | 4 | Both targets are the same node. |

## Constraints

- The number of nodes $n$ satisfies $1 \le n \le 10^5$. This limit is mine.
- The tree can be one long chain, so its height $h$ can equal $n$.
- Values are integers, and they can be negative.

## Variants

1. **Search tree (LeetCode 235, from the source):** The tree is a binary search tree with distinct values, and both targets are in it. Use the order of the values. Implement `lca_search_tree(root, p, q)`. The example tree above is also a search tree, so its five answers stay the same.
2. **A target may be missing (LeetCode 1644, from the source):** The tree is a general binary tree again. Return the LCA only when both targets are in the tree, and return `None` in every other case. Implement `lca_or_none(root, p, q)`. In the example tree, node 7 and a node that is not in the tree give `None`.
3. **N-ary tree (from the source, which calls it Meta's preferred follow-up):** Each node has a list of any number of children. Implement `lca_nary(root, p, q)`, which returns `None` when a target is missing. My example is the tree in which 1 has children 2, 3, 4, node 2 has children 5, 6, node 4 has child 7, and node 7 has children 8, 9, 10. The answer for 5 and 6 is 2. The answer for 8 and 10 is 7. The answer for 6 and 9 is 1. The answer for 4 and 8 is 4.
4. **Parent links (from the source):** Each node has a link to its parent, and you do not receive the root. Implement `lca_with_parents(p, q)`, which returns `None` when the nodes are in different trees.

## Follow-ups

1. Write the N-ary version (from the source). This is variant 3.
2. Write the parent-link version (from the source). This is variant 4.
3. Give a recursive solution for the plain tree as well as an iterative solution with parent links (from the source). Implement the recursive one as `lowest_common_ancestor_shallow(root, p, q)`, which only has to support trees of at most 500 levels.
4. What does your recursive solution return when one target is missing, and why is that a problem? This question is mine.
5. What happens on a chain of $10^5$ nodes? This question is mine.
6. How would you answer many LCA queries on one tree that does not change? This question is mine.

## Assumptions

1. **Missing targets:** The source says to ask about this early, because it changes what the function returns. The base problem and variant 1 guarantee both targets. `lowest_common_ancestor` and `lca_search_tree` raise `ValueError` when that guarantee is broken. Variants 2, 3 and 4 return `None`.
2. **Self ancestor:** A node is an ancestor of itself, so the answer can be `p` or `q`.
3. **Equal targets:** When `p` and `q` are the same node and it is in the tree, the answer is that node.
4. **Identity:** A target is a specific node object. Another node with the same value does not count as the target.
5. **Empty tree:** The two functions with a guarantee raise `ValueError`. Variants 2 and 3 return `None`.
6. **Target given as `None`:** Every function raises `ValueError`, because `None` is not a node.
7. **Search-tree values:** All values are distinct, smaller values are on the left, and larger values are on the right. The function does not check the order.
8. **N-ary children:** The list can be empty. An entry that is `None` is skipped.
9. **Well-formed links:** Every node has at most one parent and there are no cycles. The functions do not check this.
10. **Limits of the shallow version:** The caller guarantees at most 500 levels and two present targets. The function does not check either rule.
11. **No changes to the input:** The functions do not modify the tree.
