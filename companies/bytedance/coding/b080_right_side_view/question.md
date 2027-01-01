# b080: Right side view of a binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged (the one linked report is about an intern online assessment) | **Round:** phone screen or onsite coding, 60 minutes | **Reported month:** Feb 2026 | **Difficulty:** medium | **Mentions:** 1 (a single report)

**Source:** a reported ByteDance interview (Feb 2026). The full question page was available. It gives the signature, the order of the output, two rules for the round and three tree shapes to test. It prints no worked example and no limits. The Assumptions section says which rules come from the source and which are mine.

## Problem

Imagine that you stand to the right of a binary tree and look at it. On each level, you see only the node that is farthest to the right, because it hides the other nodes on that level.

Return the values of the nodes that you can see, from the root level down to the deepest level. Write `right_side_view(root) -> list[int]`. The source calls it `rightSideView(root)`, with the same input and the same output.

Each node has the fields `val`, `left` and `right`, and a missing child is `None`.

The round adds two rules:

- You define the class `TreeNode` yourself.
- You build the input tree by hand in the editor, and you write and run your own tests.

Both rules take time from the same 60 minutes. Write `build_tree(values)` as well, which turns a level-order list into a tree, because it makes each new test one line long. The blank `exercise.py` already holds the node classes, since the tests of this bank use them. For a full rehearsal, write the class from memory in an empty file first.

## Examples

The source prints no example with values, so all of these are mine. It does name three shapes to test, and the last column marks them. A tree is written in level order, and `null` marks a missing child. A missing node has no entries for its own children.

| tree | result | what it covers |
|---|---|---|
| `[6,2,9,null,4,null,8]` | `[6,9,8]` | the right side is the deepest side |
| `[6,2,9,4]` | `[6,9,4]` | a node on the left is visible below a short right side |
| `[5,3,7,1,4,null,null,null,2]` | `[5,7,4,2]` | the view moves between subtrees |
| `[1,2,null,3,null,4]` | `[1,2,3,4]` | a tree with only left children (shape named by the source) |
| `[1,2,3,4,5,6,7]` | `[1,3,7]` | a full tree (shape named by the source) |
| `[7,7,7,null,7]` | `[7,7,7]` | repeated values |
| `[0]` | `[0]` | a single node (shape named by the source), and its value is 0 |
| `[]` | `[]` | an empty tree |

## Constraints

- The source gives no limit on the number of nodes, on the depth, or on the values.

## Variants

The source shows no variant. All of these are mine.

1. **Return the nodes:** The source asks for the values. In this variant, return the node objects themselves. Write `right_side_nodes(root) -> list[TreeNode]`.
2. **Left side view:** Stand on the left. Write `left_side_view(root) -> list[int]`. The tree `[6,2,9,null,4,null,8]` gives `[6,2,4]`.
3. **Any number of children:** Each node has a `val` and an ordered list `children`. Write `right_side_view_nary(root) -> list[int]`. A root 1 with the children 2, 3 and 4, where 2 has the child 5, gives `[1,4,5]`.

## Follow-ups

The first and the last one come from the source, and the others are mine.

1. **Reported:** Some interviewers ask for both the BFS and the DFS solution. Solve the problem with the other traversal, and compare the memory use of the two. Write `right_side_view_dfs(root)` without recursion, and write the short recursive form as `right_side_view_recursive(root)`.
2. What happens when the tree is 50,000 levels deep?
3. Can you use only $O(1)$ extra space, not counting the output? You may change the tree while the function runs, but you must restore it. Write `right_side_view_constant_space(root)`.
4. Can the search stop early, before it reads the whole tree?
5. Which tests would you write first, given that you own all the test code?
6. **From the source's advice:** Why is a plain preorder walk not enough to find the rightmost node on each level, and what else must you know about each node?

## Assumptions

- **Output (source rule):** The base function returns the values, ordered from the root level down. The result has exactly one entry for each level.
- **Rightmost (source rule):** The visible node is the last node on its level in left-to-right order. It can be a left child, and it can sit in the left subtree of the root.
- **Ties:** Two nodes on one level never share a position, so no tie rule is needed. Repeated values are legal, and each level still adds its own entry.
- **Empty tree:** Every view function returns an empty list.
- **Input format:** In the round, the candidate builds the tree by hand. The source suggests practicing a builder that reads level-order values with `None` placeholders. It does not say whether a missing node gets entries for its own children. In this bank it gets none.
- **Builder input:** Trailing `None` entries are fine. A value that has no parent raises `ValueError`. The value 0 is a real node, and only `None` means a missing child.
- **Input tree:** It is a real tree with no cycles and no shared nodes. The functions do not check this.
- **Changes to the tree:** Only the constant-space version changes the tree, and it restores every link before it returns.
- **Children list:** In the variant with many children, `children` runs from left to right and holds only nodes. An entry of `None` raises `ValueError`.
- **Depth:** The tests include trees that are 50,000 levels deep, so the functions must not depend on Python's default recursion limit of 1000. The only exception is `right_side_view_recursive`. A test expects it to raise `RecursionError` on a tree with 5,000 levels.
