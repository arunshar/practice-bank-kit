# a131: Binary Tree Right Side View

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** no month given | **Mentions:** 1 (a default count) | **Difficulty:** not stated

**Source:** a reported Amazon interview (no month given). Only the title was available. The statement below is the standard form of the problem with that title (LeetCode 199), so the interviewer's exact wording may have differed.

## Problem

You receive the root of a binary tree. The root is at depth 0, and a child is one level deeper than its parent.

Picture a person who stands to the right of the tree and looks at it from the side. On each level, this person sees only the node that is furthest to the right.

Write `right_side_view(root)`. It returns the values of the visible nodes as a list, from the top level to the bottom level.

Each node is a `TreeNode` with the fields `value`, `left` and `right`. A missing child is `None`.

## Examples

The source showed no examples. All of these examples are mine. Each tree is written level by level, and `None` marks a missing child.

| Tree | Result |
|---|---|
| `[1, 2, 3, None, 5, None, 4]` | `[1, 3, 4]` |
| `[1, 2, 3, 4]` | `[1, 3, 4]` |
| `[1, 2, 3, None, 5]` | `[1, 3, 5]` |
| `[1, None, 3]` | `[1, 3]` |
| `[]` | `[]` |

Here is the second tree as a picture. The node 4 is on the left side of the tree, but it is the only node on its level, so it is visible.

```text
      1        <- 1
     / \
    2   3      <- 3
   /
  4            <- 4
```

## Constraints

The source gave no limits. These limits are my choice.

- The tree has 0 to 100,000 nodes.
- The tree can be one long chain, so its height can be as large as its number of nodes.
- Values are integers. They can be negative, and they can repeat.

## Variants

The source listed no variants. These three are mine, and `solution.py` holds code for each one.

1. **Left side view:** Write `left_side_view(root)`. The person now stands to the left of the tree and sees the leftmost node of each level.
2. **Wide tree with little memory:** Write `right_side_view_wide(root)`. It returns the same list as the base problem. The tree may have a huge number of nodes on one level but only a small height, and the extra memory must be $O(h)$ for height $h$.
3. **Any number of children:** Write `right_side_view_nary(root)`. Each node is a `NaryNode` with the fields `value` and `children`, and `children` is a list ordered from left to right.

## Follow-ups

The source listed no follow-ups. These are the ones that I would expect.

1. Why is it wrong to start at the root and keep following right children?
2. Which approach uses less memory on a complete tree, and which one uses less on a long chain?
3. What happens to a recursive solution when the tree is a chain of 100,000 nodes?
4. How would you return the view from both sides in one pass?
5. New leaves arrive over time. How would you keep the view up to date without a full pass?
6. Suppose that "visible" depends on drawn horizontal positions instead of levels. Does the answer change?

## Assumptions

- **What visible means:** The visible node of a level is the last one on that level in left-to-right order. Drawn distances do not matter.
- **Left-to-right order:** Everything under a left child comes before everything on the same level under its right sibling.
- **Single node on a level:** This node is visible from both sides, even when it is a left child.
- **Empty tree:** The result is an empty list.
- **Equal values:** Nodes are told apart by position, so a repeated value appears once for each level where it is visible.
- **Valid input:** The input is a real tree. No node has two parents, and there are no cycles. The code does not check this.
- **Children lists:** A `children` list in the third variant never contains `None`. The code raises `ValueError` if it does.
- **Input is not changed:** The functions only read the tree.
