# a024: Lowest common ancestor in a binary search tree

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: untagged | round: phone screen and onsite coding (fourth virtual-loop round) | reported month: Sep 2026 | mentions: 2 | difficulty: untagged | listed frequency: low, marked new

**Source:** a reported Amazon interview (Sep 2026). A listing summary and a full question page were available. The page gives the usual practice version of the problem. It says that Amazon's exact interface and follow-ups are not known. The public version is LeetCode 235.

## Problem

You get the root of a binary search tree. All values in the tree are different. You also get two different nodes `p` and `q`, and both are in the tree.

A common ancestor of `p` and `q` is a node whose subtree contains both of them. A node counts as part of its own subtree, so the answer may be `p` or `q` itself.

Return the deepest common ancestor.

Implement `lowest_common_ancestor(root, p, q)`. Each `TreeNode` has the fields `value`, `left` and `right`. Return the node, not its value.

## Examples

The source shows no worked examples, so all of these are mine. The first three cover the cases that the page tells you to check. Examples 1 to 3 use this tree:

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

- The values are unique.
- `p` and `q` are different nodes, and both are in the tree.
- The source gives no limit on the size or the height. The tree may be a single long chain.

## Variants

The source describes one variant of the round. The four code variants are mine. The source only says to ask before you change the uniqueness or existence rules, and to explain what differs in an arbitrary binary tree.

**Round variant (from the source):** The problem also came up in an SDE coding round that lasted an hour, for a role that leaned toward frontend. The other question was a subset problem with a 0/1 capacity limit, which is entry a060. In that phone screen, this problem came first. The interviewer wanted a brute-force explanation first and an improved version second, with the time and space of each.

1. **Any binary tree:** The values have no order and may repeat. Implement `lowest_common_ancestor_any_tree(root, p, q)`. It raises `ValueError` when a target is not in the tree. **Example 5:** the root 1 has children 2 and 5, and node 2 has children 4 and 6. For the nodes 4 and 6 the answer is node 2.
2. **Values that may be absent:** The input is two values. Implement `lowest_common_ancestor_value(root, a, b)`, which returns the value of the answer, or `None` when either value is not in the tree. **Example 6:** in the first tree, 35 and 20 give 30, while 20 and 65 give `None`.
3. **Many targets:** Implement `lowest_common_ancestor_of_many(root, targets)` for a list of nodes. **Example 7:** in the first tree, 35, 20 and 40 give 30.
4. **Repeated values:** A value equal to a node may appear only in its right subtree. Implement `lowest_common_ancestor_with_duplicates(root, p, q)`. **Example 8:** in the chain 2, 2, 3 to the right, the second 2 and the 3 give the second 2.

## Follow-ups

The first three come from the preparation notes on the source page. They are not confirmed interview follow-ups. The last three are mine.

1. Why is the node that you return the lowest common ancestor?
2. Why does your argument fail on an arbitrary binary tree?
3. Compare your method with one that records the path to each target. How do they behave on a balanced tree and on a chain?
4. What does your code do when a target is missing from the tree?
5. What changes when each node has a pointer to its parent and you do not get the root?
6. How would you answer a very large number of queries on a tree that does not change?

## Assumptions

1. **Interface:** The source does not confirm one. The base function takes nodes and returns a node.
2. **Own ancestor:** A node is an ancestor of itself.
3. **Same node twice:** The source promises two different nodes. If both targets are the same node, the functions return that node.
4. **Target order:** Swapping `p` and `q` does not change the answer.
5. **Missing input:** A root or target that is `None` raises `ValueError`. The one exception is `lowest_common_ancestor_value`, which returns `None` for an empty tree.
6. **Missing target:** The base function, the many-target function and the repeated-value function trust the caller, so their result is not defined for a target outside the tree. Variants 1 and 2 do check.
7. **Valid tree:** The functions do not check that the tree follows the search order.
8. **Ties:** In the base problem, no two values are equal. In variant 4, an equal value goes right and never left, and targets are compared as nodes and not as values.
9. **Many targets:** The list may repeat a node. One target gives that target back. An empty list raises `ValueError`.
10. **Input changes:** The functions do not modify the tree.
11. **Values:** The values are integers, and negative numbers and zero are allowed.
