# b080: Right side view of a binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** 60 minute slot | **Reported month:** untagged | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (month not shown). Only a short summary was available. It gives the task in one line, the tags BFS and DFS, and a note that the candidate built the input tree and wrote all the test code. The rest of this page follows the standard form of the problem, and the Assumptions section settles each open point.

## Problem

Imagine that you stand to the right of a binary tree and look at it. On each level, you see only the node that is farthest to the right, because it hides the other nodes on that level.

Return the values of the nodes that you can see, from the root level down to the deepest level. Write `right_side_view(root) -> list[int]`.

Each node has the fields `val`, `left` and `right`, and a missing child is `None`.

You start from a blank file. You write the node class, a helper that builds the input tree, and your own tests. Write `build_tree(values)`, which turns a level-order list into a tree. The blank `exercise.py` already holds the node classes, because the tests use them.

## Examples

The source shows no example, so all of these are mine. A tree is written in level order, and `null` marks a missing child. A missing node has no entries for its own children.

| tree | result | what it covers |
|---|---|---|
| `[6,2,9,null,4,null,8]` | `[6,9,8]` | the right side is the deepest side |
| `[6,2,9,4]` | `[6,9,4]` | a node on the left is visible below a short right side |
| `[5,3,7,1,4,null,null,null,2]` | `[5,7,4,2]` | the view moves between subtrees |
| `[1,2,null,3,null,4]` | `[1,2,3,4]` | every node is a left child |
| `[7,7,7,null,7]` | `[7,7,7]` | repeated values |
| `[0]` | `[0]` | one node whose value is 0 |
| `[]` | `[]` | an empty tree |

## Constraints

- The source gives no limit on the number of nodes, on the depth, or on the values.

## Variants

The source shows no variant. All of these are mine.

1. **Return the nodes:** The source does not say whether to return values or nodes, so the interviewer may want the node objects. Write `right_side_nodes(root) -> list[TreeNode]`.
2. **Left side view:** Stand on the left. Write `left_side_view(root) -> list[int]`. The tree `[6,2,9,null,4,null,8]` gives `[6,2,4]`.
3. **Any number of children:** Each node has a `val` and an ordered list `children`. Write `right_side_view_nary(root) -> list[int]`. A root 1 with the children 2, 3 and 4, where 2 has the child 5, gives `[1,4,5]`.

## Follow-ups

The source shows no follow-up. The first one comes from its BFS and DFS tags, and the others are mine.

1. Solve the problem with the other traversal, and compare the memory use of BFS and DFS. Write `right_side_view_dfs(root)` without recursion, and write the short recursive form as `right_side_view_recursive(root)`.
2. What happens when the tree is 50,000 levels deep?
3. Can you use only $O(1)$ extra space, not counting the output? You may change the tree while the function runs, but you must restore it. Write `right_side_view_constant_space(root)`.
4. Can the search stop early, before it reads the whole tree?
5. Which tests would you write first, given that you own all the test code?

## Assumptions

- **Output:** The base function returns values, ordered from the root level down. The result has exactly one entry for each level.
- **Rightmost:** The visible node is the last node on its level in left-to-right order. It can be a left child, and it can sit in the left subtree of the root.
- **Ties:** Two nodes on one level never share a position, so no tie rule is needed. Repeated values are legal, and each level still adds its own entry.
- **Empty tree:** Every view function returns an empty list.
- **Input format:** The source does not state one, so I chose the level-order list from the examples.
- **Builder input:** Trailing `None` entries are fine. A value that has no parent raises `ValueError`. The value 0 is a real node, and only `None` means a missing child.
- **Input tree:** It is a real tree with no cycles and no shared nodes. The functions do not check this.
- **Changes to the tree:** Only the constant-space version changes the tree, and it restores every link before it returns.
- **Children list:** In the variant with many children, `children` runs from left to right and holds only nodes. An entry of `None` raises `ValueError`.
- **Depth:** The tests include trees that are 50,000 levels deep, so the functions must not depend on Python's default recursion limit of 1000. The only exception is `right_side_view_recursive`. A test expects it to raise `RecursionError` on a tree with 5,000 levels.
