# p107: Count the nodes of a complete binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** not stated | **Mentions:** 1

**Source:** a title in a side list of other Apple problems. Only the title was available. The title asks for a node count of a complete binary tree and also names a check for whether a node exists. The statement, rules and examples below are a reconstruction from the standard form of this problem. They are not confirmed.

## Problem

You are given the root of a complete binary tree. In a complete binary tree, every level is full except possibly the last one. The nodes on the last level sit as far left as possible.

Return the number of nodes in the tree. An empty tree has 0 nodes. Visiting every node gives a correct answer, but the goal is to read far fewer nodes than the tree holds.

A node has a value and two links, `left` and `right`. A missing child is `None`.

For practice, the node class is `TreeNode(val, left, right)` and you write `count_nodes(root)`.

## Examples

The source shows no examples. All of these are mine. Each tree is written level by level, from left to right.

| Tree | Count |
|---|---|
| `[]` | 0 |
| `[1]` | 1 |
| `[1, 2]` | 2 |
| `[1, 2, 3, 4, 5, 6]` | 6 |
| `[1, 2, 3, 4, 5, 6, 7]` | 7 |
| `[1, 2, 3, 4, 5, 6, 7, 8]` | 8 |

The tree with six nodes looks like this.

```
        1
      /   \
     2     3
    / \   /
   4   5 6
```

## Constraints

The source shows no constraints. These are practice assumptions.

- The tree has between 0 and about 1,000,000 nodes.
- The input tree really is complete.
- Node values can be anything, including repeats. They do not affect the count.
- You may not change the tree.

## Variants

The first variant comes from the title. The others are my own practice additions. The function names are `node_exists(root, position)`, `count_from_checker(exists)`, `is_complete(root)` and `count_any_tree(root)`, in the order below.

1. **Does a node exist:** Number the positions level by level from left to right, and give the root the number 1. Write a function that takes the root and a number and says whether the tree has a node at that position.
2. **Hidden tree:** You cannot see any node. You only have a function `exists(k)` that says whether position `k` is filled. The filled positions are exactly 1 to n. Return n, and call the function as few times as you can.
3. **Check the promise:** Given any binary tree, say whether it is complete.
4. **Any binary tree:** Count the nodes when the tree may have any shape.

## Follow-ups

The source shows no follow-ups. These are my own practice questions.

1. What is the running time of your answer in terms of the number of nodes?
2. Can the count be found faster if each node also stores the size of its subtree? What does that cost?
3. What changes if the tree is stored in an array, level by level?
4. What happens to your answer if the input is not complete? Can you detect that cheaply?
5. What if nodes are added and removed while you count?

## Assumptions

- **What the existence check means:** The title does not define it. I take it to mean a test of one level-order position, counted from 1 at the root.
- **Bad positions:** A position below 1, a boolean or a non-integer raises `ValueError`. A valid position beyond the last node returns `False`.
- **Empty tree:** The count is 0, every position is absent, and the tree counts as complete.
- **Input that is not complete:** The fast count and the existence check do not detect it, and their result then carries no meaning. The completeness check and the any-shape count accept every binary tree.
- **Deep input:** The any-shape functions must work on a chain that is thousands of nodes deep.
- **Shared nodes:** The input is a tree, so no node has two parents and there is no cycle.
