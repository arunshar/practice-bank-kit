# m066: Root-to-leaf path with the smallest sum

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium (bank estimate, the source gives none) | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Aug 2026). Only a short summary was available. The input format, the limits and any examples were missing from the source. The report calls the question a variant of LeetCode 112 (Path Sum), and the source also lists Binary Tree Paths (LeetCode 257) as related.

## Problem

You are given the root of a binary tree whose nodes hold integers. A leaf is a node that has no left child and no right child. A root-to-leaf path starts at the root, moves from parent to child, and ends at a leaf. Its sum is the total of the node values on it, and both ends count.

Find a root-to-leaf path whose sum is as small as possible. Return the values on that path in order from the root to the leaf. When several paths share the smallest sum, you may return any one of them.

**API to implement:** The source shows no signature, so this one is mine.

```python
class TreeNode:            # given: val, left, right
def min_sum_path(root: TreeNode | None) -> list[int]
```

## Examples

The source shows no examples, so all of these are mine. Each tree is written level by level, and `null` marks a missing child. A missing node has no entries for its own children.

| Tree | Output | Reason |
| --- | --- | --- |
| `[5,3,8,4,1,null,2]` | `[5,3,1]` | The three path sums are 12, 9 and 15. |
| `[10,1,5,null,null,-20]` | `[10,5,-20]` | The two path sums are 11 and -5. |
| `[1,2]` | `[1,2]` | The root has one child, so the root is not a leaf. |
| `[1,4,2,null,null,2]` | `[1,4]` or `[1,2,2]` | Both paths have the sum 5. |
| `[-7]` | `[-7]` | A single node is both the root and a leaf. |
| `[]` | `[]` | An empty tree has no path. |

## Constraints

The source limits were not visible, so these are mine.

- The number of nodes $n$ satisfies $0 \le n \le 10^5$.
- Values are integers. They can be negative, zero or repeated.
- The tree can be one long chain, so its height can equal $n$.

## Variants

The source reports no variants. The first one below is mine. The second is LeetCode 112, which the source names as a related problem.

1. **All tied paths:** Return every root-to-leaf path that has the smallest sum, ordered by leaf from left to right. Implement `all_min_sum_paths(root)`. For `[1,4,2,null,null,2]`, the answer is `[[1,4],[1,2,2]]`.
2. **Exact target:** Say whether some root-to-leaf path has a sum equal to `target`. Implement `has_path_with_sum(root, target)`. For `[5,3,8,4,1,null,2]`, target 9 gives `True`. Target 8 gives `False`, because $5 + 3$ stops at a node that is not a leaf.

## Follow-ups

The source reports no follow-ups. These are likely ones that I wrote.

1. Can you stop early on a branch whose running sum is already larger than the best complete sum?
2. How do you handle a tree that is one chain of $10^5$ nodes?
3. Can you keep the extra memory proportional to the height of the tree?
4. What changes if each node can have any number of children?
5. What changes if the path may start and end at any node?

## Assumptions

- **Input format:** The function receives the root node. The level-by-level lists above are only notation.
- **Empty tree:** `min_sum_path` returns `[]`, `all_min_sum_paths` returns `[]`, and `has_path_with_sum` returns `False` for every target, including 0.
- **Ties:** Any path with the smallest sum is correct for the base problem, and the tests accept each one. Two different leaves count as two paths in variant 1, even when their values are the same.
- **Path length:** Length does not matter. A shorter path does not win a tie.
- **Zero values:** A zero leaf stays in the returned path, even though it does not change the sum.
- **Values:** `TreeNode` raises `ValueError` for a value that is not an integer, and `True` and `False` do not count as integers.
- **Shape:** The input is a real tree, so no node is shared and there is no cycle. The code does not check this.
- **Input safety:** The functions do not change the tree.
