# b031: Rebuild a binary tree from preorder and postorder

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (Aug 2026). The report describes the task in a few sentences. The source relates it to LeetCode 889, and it gives no example, no limits, no variant and no follow-up. It also says that the uniqueness of the values and the exact return value were not reported. The Assumptions section settles those points.

## Problem

Someone walked a binary tree twice and wrote down the node values each time.

- The **preorder** list visits a node first, then its left subtree, then its right subtree.
- The **postorder** list visits the left subtree first, then the right subtree, then the node.

You receive the two lists, and the tree itself is lost. Build a binary tree that produces both lists, and return its root. Write `construct_from_pre_post(preorder, postorder) -> TreeNode | None`.

More than one tree can fit. Any one of them is a correct answer, but the Assumptions section fixes which one the tests expect. When no binary tree fits, raise `ValueError`.

Each node has the fields `val`, `left` and `right`, and a missing child is `None`.

For practice, write the solution twice. The function `construct_recursive` has the same inputs and the same result, and it uses recursion. The function `construct_from_pre_post` must also work on a tree that is 50,000 levels deep.

## Examples

The source shows no example, so all of these are mine. A tree is written in level order, and `null` marks a missing child.

| preorder | postorder | returned tree | trees that fit |
|---|---|---|---|
| `[8,3,1,6,10,14]` | `[1,6,3,14,10,8]` | `[8,3,10,1,6,14]` | 2, because 14 can hang on either side of 10 |
| `[5,2,9,4,7]` | `[2,4,7,9,5]` | `[5,2,9,null,null,4,7]` | 1 |
| `[42]` | `[42]` | `[42]` | 1 |
| `[]` | `[]` | `None` | 1, the empty tree |
| `[1,2]` | `[2,1]` | `[1,2]` | 2 |
| `[1,2,3]` | `[3,2,1]` | `[1,2,null,3]` | 4 |

These inputs fit no binary tree, so they raise `ValueError`:

| preorder | postorder | reason |
|---|---|---|
| `[1,2]` | `[1]` | The lengths differ. |
| `[1,2,3]` | `[2,4,1]` | The lists hold different values. |
| `[1,2]` | `[1,2]` | The root must be the last value in postorder. |
| `[1,2,3,4]` | `[2,3,4,1]` | The root would need three children. |
| `[1,1]` | `[1,1]` | The base problem needs distinct values. |

## Constraints

- The source gives no limit on the number of nodes, on the depth or on the values.
- My choice is that values are distinct integers in the base problem, and that they can be zero or negative.
- My tests use trees of up to 50,000 levels for `construct_from_pre_post`. They keep `construct_recursive` at 60 nodes or fewer, except in one test that expects `RecursionError` on a chain of 20,000 nodes.

## Variants

The source shows no variant. All four of these are mine.

1. **Count and list every tree:** Write `count_trees(preorder, postorder) -> int`, which returns how many binary trees fit. Then write `all_trees(preorder, postorder)`, which returns an iterator over all of them in any order. For `[1,2,3]` and `[3,2,1]` the count is `4`.
2. **Repeated values:** Values may now repeat. Write `construct_with_duplicates(preorder, postorder)`, which returns one tree that fits. For `[1,1]` and `[1,1]` it returns `[1,1]`. Small inputs of up to about 20 nodes are enough.
3. **Any number of children:** A node now has an ordered list `children`. Write `construct_nary(preorder, postorder)`. For `[1,2,3,4]` and `[2,3,4,1]` it returns a root 1 with the children 2, 3 and 4.
4. **Checker:** Write `traversals(root) -> tuple[list, list]`, which returns the preorder and the postorder of a binary tree. It must work on a chain of 20,000 nodes.

## Follow-ups

The source shows no follow-up. It does advise candidates to compare the version that copies slices with the version that passes indices, and question 1 comes from that advice. The others are mine.

1. What does it cost to copy list slices in each call, compared with passing index bounds?
2. When is the tree unique, and how many trees fit otherwise?
3. What happens when the tree is 50,000 levels deep?
4. Can you solve it without a hash map?
5. What breaks when values repeat?
6. What changes if you receive the inorder list in place of one of these lists?

## Assumptions

- **Distinct values:** The source does not say whether values repeat. In the base problem they are distinct, and a repeated value raises `ValueError`. Variant 2 removes this rule.
- **Valid input:** The source does not say whether the lists always match. Every builder checks this and raises `ValueError` when no tree fits. It never returns a partial tree.
- **Which tree to return:** Any tree that fits should be accepted in the interview, and you should confirm that. The tests need one exact rule, so an only child is always the left child. With distinct values this rule leaves exactly one answer.
- **Which tree to return when values repeat:** Any tree that fits is accepted for a mixed input. The reference tries the largest left subtree first at each node, so an only child on the left wins when it works. The tests check this for the two small examples and for inputs with distinct values.
- **Empty input:** Two empty lists give `None`. They count as one tree, so `count_trees([], [])` is `1` and `all_trees([], [])` yields `None` once.
- **Node representation:** I use a small class with `val`, `left` and `right`. The function builds new nodes and leaves the input lists unchanged.
- **Listing:** The trees from `all_trees` share no nodes, and their order is free. Bad input raises `ValueError` at the call, before the first tree is requested.
- **Depth:** Python's default recursion limit is 1000. The functions `construct_recursive` and `construct_with_duplicates` use recursion and are meant for smaller depths.
