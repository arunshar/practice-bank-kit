# u117: Lowest common ancestor of two nodes in a binary tree

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: untagged | round: phone screen | reported month: Feb 2026 (last asked 26 Feb 2026) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Feb 2026). A full question page was available, and it lists no related reports. Parts of the answer are reused from the meta bank (m013).

## Problem

The input is a binary tree, given by its root, together with two nodes of that tree, `p` and `q`. The tree is not a search tree, so its values follow no order.

A node's ancestors are the node itself, its parent, its parent's parent, and so on up to the root. A common ancestor of `p` and `q` is a node that is an ancestor of both. Return the common ancestor that is farthest from the root. This node is the lowest common ancestor (LCA).

**API to implement:**

```python
class TreeNode:            # given: val, left, right
def lowest_common_ancestor(root, p, q) -> TreeNode
```

The arguments and the result are node objects. The examples name each node by its value, which is safe because the values are unique.

## Examples

The source uses this tree. It is written level by level, and `null` marks a missing child: `[3,5,1,6,2,0,8,null,null,7,4]`.

```text
           3
        /     \
       5       1
      / \     / \
     6   2   0   8
        / \
       7   4
```

Only the first row comes from the source. The others are mine.

| p | q | Answer | Reason |
| --- | --- | --- | --- |
| 5 | 1 | 3 | They are the two children of the root. |
| 5 | 4 | 5 | A node is an ancestor of itself. |
| 7 | 4 | 2 | They are the two children of 2. |
| 6 | 7 | 5 | They lie on different sides of 5. |
| 7 | 8 | 3 | They lie on different sides of the root. |
| 0 | 0 | 0 | Both targets are the same node. |

## Constraints

These come from the source.

- The tree has 2 to $10^5$ nodes.
- No two nodes have the same value.
- Both targets are present in the tree.

The source also warns that the tree can be one long chain, so its height can equal the number of nodes.

## Variants

1. **Recursive version (from the source):** The source asks you to practice a recursive version and a version without recursion. Write the recursive one as `lowest_common_ancestor_shallow(root, p, q)`. It only has to support trees of at most 500 levels, which is a limit that I chose.
2. **A target may be missing (from the source):** Return the LCA only when both targets are in the tree, and return `None` in every other case. Write `lca_or_none(root, p, q)`. In the source's tree, node 5 and a node that is not in the tree give `None`.
3. **Search tree (mine):** The tree is a binary search tree with distinct values, and both targets are in it. Use the order of the values. Write `lca_search_tree(root, p, q)`. In the tree `[10,4,15,2,7,null,20,null,null,6,9]`, the answer for 6 and 9 is 7, for 2 and 9 it is 4, and for 6 and 20 it is 10.
4. **Any number of children (mine):** Each node has a list of children. Write `lca_nary(root, p, q)`, which returns `None` when a target is missing. In my example, node 1 has children 2, 3, 4, node 2 has children 5, 6, node 4 has child 7, and node 7 has children 8, 9, 10. The answer for 5 and 6 is 2, for 8 and 10 it is 7, for 6 and 9 it is 1, and for 4 and 8 it is 4.
5. **Parent links (mine):** Each node has a link to its parent, and you do not receive the root. Write `lca_with_parents(p, q)`, which returns `None` when the nodes are in different trees.

## Follow-ups

The first one comes from the source's notes. The others are mine.

1. What happens to your code on a chain of $10^5$ nodes?
2. What does your recursive version return when one target is missing, and why is that a problem?
3. Can you answer the question with less memory than one entry per node, without recursion?
4. How would you answer many queries on one tree that does not change?
5. How would you find the LCA of a whole set of nodes?

## Assumptions

1. **Missing targets:** Three functions are promised that both targets are in the tree: `lowest_common_ancestor`, `lowest_common_ancestor_shallow` and `lca_search_tree`. When that promise is broken, `lowest_common_ancestor` and `lca_search_tree` raise `ValueError`. The result of the shallow version is then not specified. The other functions return `None`, as stated above.
2. **Equal targets:** The source does not say that `p` and `q` differ. When they are the same node, the answer is that node.
3. **Identity:** A target is a specific node object. Another node with the same value does not count as the target. The code therefore also works when values repeat, except in `lca_search_tree`, which needs distinct values.
4. **Small trees:** The code also accepts a tree of one node. An empty tree holds no target, so `lowest_common_ancestor` and `lca_search_tree` raise `ValueError`, and `lca_or_none` and `lca_nary` return `None`.
5. **Target given as `None`:** Every function raises `ValueError`, because `None` is not a node.
6. **Search-tree values:** Smaller values are on the left and larger values are on the right. The function does not check this.
7. **Children list:** It can be empty. An entry that is `None` is skipped.
8. **Well-formed links:** Every node has at most one parent and there are no cycles. The functions do not check this.
9. **Limits of the shallow version:** The caller guarantees at most 500 levels and two present targets. The function checks neither rule.
10. **No changes to the input:** The functions do not modify the tree.
11. **Size:** The code does not enforce the limit of $10^5$ nodes.
