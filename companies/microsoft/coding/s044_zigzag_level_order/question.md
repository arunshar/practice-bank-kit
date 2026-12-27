# s044: Zigzag level order traversal of a binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1 (single report)

**Source:** a reported Microsoft interview (Aug 2026). Only a short statement was available. It gives the task, the alternating direction and one follow-up. It names LeetCode 103 and shows no example, no signature and no limits. The answer builds on the one in the Apple bank (p048).

## Problem

You receive the root of a binary tree. Return the node values grouped by level, where a level holds all nodes at the same distance from the root.

The reading direction changes at each level:

- The root level reads from left to right.
- The level below it reads from right to left.
- The direction keeps alternating down to the last level.

Write `zigzag_level_order(root)`, which returns one list of values for each level, from the top level to the bottom one. An empty tree gives an empty list.

**Runnable form:** `zigzag_from_array(values)` takes the tree as a level-order array, in the same format as the examples, and returns the same result.

## Examples

The source shows no example. Example 1 is the usual example for this problem number, and Examples 2 to 5 are mine. A null in the array marks a missing node, and only real nodes take two child entries.

**Example 1:** `root = [3,9,20,null,null,15,7]` gives `[[3],[20,9],[15,7]]`.

```text
      3
     / \
    9   20
       /  \
     15    7
```

**Example 2:** `root = [1,2,3,4,5,6,7,8]` gives `[[1],[3,2],[4,5,6,7],[8]]`.

**Example 3:** `root = [1,2,3,4,null,null,5]` gives `[[1],[3,2],[4,5]]`. The two missing nodes in the last level leave no mark in the output.

**Example 4:** `root = [1,2,3,4,5,null,null,null,null,6,7]` gives `[[1],[3,2],[4,5],[7,6]]`.

**Example 5:** `root = []` gives `[]`.

## Constraints

The source states no limits. These are the usual limits for this problem number, from general knowledge:

- The tree has between 0 and 2000 nodes.
- Every node value lies between -100 and 100, with both ends included.

## Variants

Variant 1 comes from the source. Variants 2 and 3 are my additions.

1. **Two alternating stacks:** Produce the same grouped output with two stacks that take turns, one for the current level and one for the next. Write `zigzag_level_order_alternate(root)`.
2. **One flat stream:** Return an iterator that gives the same values in the same order, one value at a time and with no grouping. Write `zigzag_values(root)`. Example 1 then gives 3, 20, 9, 15, 7.
3. **Any number of children:** Each node now has an ordered list of children in place of a left and a right child. The output rule stays the same. Write `zigzag_level_order_nary(root)`. For a root 1 with children 2, 3, 4, where 2 has children 5, 6 and 4 has child 7, the answer is `[[1],[4,3,2],[5,6,7]]`.

## Follow-ups

Follow-up 1 comes from the source. The others are mine.

1. Solve it again with two stacks that alternate between levels. In which order do you push the children, and why does that order change?
2. Can you produce each level in its final order without reversing any list?
3. The tree is now a chain of a million nodes. Does your code still work?
4. Can you solve it with a depth-first walk? What does that change?
5. One level is too large for memory. How do you still produce the output?
6. The caller wants the first level to read from right to left. What changes?

## Assumptions

- **Empty tree:** A missing root returns `[]`. It does not return `[[]]`.
- **First direction:** The root level counts as left to right. The first visible change is therefore at the second level.
- **Meaning of left and right:** The order comes from the position in the tree. The values play no part in it.
- **Gaps:** A missing node adds nothing to the output, and it does not affect the direction of any level.
- **Duplicates:** Two nodes can hold the same value. Each node adds its own entry.
- **Array format:** Missing entries at the end count as null, and extra nulls at the end are ignored. An empty array and an array of nulls only both mean an empty tree. A real value that has no parent raises `ValueError`.
- **Same result:** `zigzag_level_order_alternate` returns exactly what `zigzag_level_order` returns, and an empty tree gives `[]` there too.
- **Child lists:** In the third variant, a child list holds only nodes. A `None` inside it raises `ValueError`.
- **Limits are not enforced:** The code accepts larger trees and other values, because neither limit changes the answer. Trees much deeper than 1000 levels must also work.
- **Valid tree:** No node has two parents, and there is no cycle. The code does not check this.
- **Read-only tree:** The functions do not change the tree. The caller must not change it while reading the iterator.
