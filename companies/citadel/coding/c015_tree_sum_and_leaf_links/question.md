# c015: Tree sum, then link the leaves in order

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** Data Storage / Infra technical phone screen, 60 min | **Reported month:** Jun 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Citadel interview (Jun 2026). The question page was readable in full and is tagged medium. It gives three parts and some notes, but it shows no example tree.

## Problem

This is a live coding round about one data structure. The interviewer gives three parts in order.

1. **Part 1:** Design a type for the nodes of a tree. Nothing limits a node to two children, so a node may hold a list of any length. Given the root, return the sum of the values of all nodes.
2. **Part 2:** Add a field called `next` to each node. A leaf is a node with no children. Set the fields so that every leaf points to the leaf that follows it when a depth-first traversal visits the children of each node from left to right.
3. **Part 3:** Do Part 2 again with $O(1)$ extra space. A helper array, an explicit stack and the call stack all count as extra space.

The round grades how clearly you define the structure, state the visiting order and account for memory. Part 3 separates candidates more than the first two parts do.

Write this class and these functions:

| Name | Part |
|---|---|
| `TreeNode(value, children=None)` with the fields `value`, `children` and `next` | 1 and 2 |
| `tree_sum(root)` returns the sum | 1 |
| `link_leaves(root)` sets the links and returns the first leaf | 2 |
| `link_leaves_constant_space(root)` has the same result under the space limit | 3 |
| `sum_and_link_leaves(root)` returns the pair `(sum, first leaf)` | Variant 1 |
| `BinaryNode(value, left=None, right=None)` and `link_leaves_binary(root)` | Variant 2 |

## Examples

The source has no examples. All of these are mine, and the tests check each one.

**Example 1:** Node 1 has the children 2, 3 and 4. Node 2 has the children 5 and 6. Node 4 has the child 7.

```text
        1
      / | \
     2  3  4
    / \     \
   5   6     7
```

- The sum is 28.
- The links are `5 -> 6 -> 3 -> 7 -> None`. Leaf 3 is on a higher level than its neighbors, and the depth of a leaf does not matter.

**Example 2:** The tree is the single node 9. The sum is 9, the node is the only leaf, and its `next` is `None`.

**Example 3:** The tree is the chain `4 -> -4 -> 10`, where each node has one child. The sum is 10, and the only leaf is node 10.

**Example 4:** The root is `None`. The sum is 0, and there is no first leaf, so the linking functions return `None`.

## Constraints

- The source states no limits. I use up to $10^5$ nodes, and I allow a tree that is a single long chain.
- Values are integers of any sign, and they may repeat.
- Every part should take time linear in the number of nodes.

## Variants

Both variants are mine. The source's preparation notes suggest practice with binary trees under a space limit, and that suggestion led to Variant 2.

1. **Variant 1, one call for both results:** Return the sum and set the leaf links in the same call, still with $O(1)$ extra space.
2. **Variant 2, internal `next` fields are off limits:** The tree is binary, with the fields `left`, `right` and `next`. The function must never write the `next` field of an internal node. It may change `left` and `right` while it runs, but it must restore them before it returns. It still has $O(1)$ extra space.

## Follow-ups

The first three come from the source or its notes. The others are mine.

1. Reach $O(1)$ extra space for the linking step. This is Part 3.
2. May you write temporary values into the `next` field of an internal node, and what must those fields hold at the end?
3. How much memory does each version use, and does the call stack cost less than a helper structure on the heap?
4. What happens if the tree changes and you run the linking again?
5. What happens if the input is not a valid tree?
6. Can other threads read the tree while you link it?
7. How does Part 3 change if a node stores `first_child` and `next_sibling` in place of a list?

## Assumptions

- **Visiting order:** Children are visited in list order. In a binary tree, `left` comes before `right`.
- **Leaf rule:** A node with an empty `children` list is a leaf. A root with no children is therefore a leaf.
- **Return value:** The source does not name one. The linking functions return the first leaf so that a caller can follow the chain.
- **Last leaf:** The `next` field of the last leaf is `None`.
- **Internal nodes:** In Parts 2 and 3 and in Variant 1, you may write any temporary value into any `next` field. At the end, `next` is `None` on every internal node.
- **Old values:** The `next` fields may hold leftover values when a call starts. They must not affect the result.
- **Children lists:** The functions for `TreeNode` do not change `children`.
- **Empty tree:** A root of `None` is allowed, as in Example 4.
- **Space accounting:** The `next` fields belong to the input, so they do not count as extra space. Local variables count.
- **Valid input:** The input is a tree, so no node is reachable by two paths. The functions do not check this rule. The constructors raise `ValueError` when a child is not a node of the same type, and `None` inside a `children` list is such a case.
- **Equal values:** Nodes are compared by identity, so two leaves with equal values stay separate.
