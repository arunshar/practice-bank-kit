# q025: Closest value in a binary search tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Mentions:** 1 (a single report) | **Difficulty:** easy

**Source:** a reported Roblox interview (month not stated). Only a title and a one-sentence summary were available. The title calls the question a variant of LeetCode 270, but nothing says what differs from the standard form. The details below follow the usual public form of that problem, and they are this bank's choices.

## Problem

You receive two inputs:

- `root` is the root of a binary search tree. Each node holds an integer, and all the integers are different.
- `target` is a real number. It does not have to be in the tree.

Write `closest_value(root, target)`, which returns the value in the tree that is nearest to `target`. The distance of a value `v` is `|v - target|`. When two values are equally near, return the smaller one.

The examples write a tree as a level-order list with `null` for a missing node. Each real node, in list order, takes the next two entries as its left and right children.

## Examples

The source shows no examples. All of these are mine:

```text
root = [4, 2, 5, 1, 3],             target = 3.714286 -> 4
root = [2, 1, 3],                   target = 2.5      -> 2
root = [10, 5, 20, 1, 7],           target = 9        -> 10
root = [10, 5, 20, 1, 7, null, 40], target = 100      -> 40
root = [1],                         target = 4.5      -> 1
```

In the second example, 2 and 3 are both 0.5 away, so the smaller value wins. In the third example, 10 is 1 away and 7 is 2 away.

## Constraints

The source gives no limits. This bank uses these:

- The tree holds between 1 and $10^4$ nodes.
- Node values and `target` are between $-10^9$ and $10^9$.
- The tree is a strict binary search tree with distinct values.
- The tree may be unbalanced.

## Variants

The source describes no variant beyond the word in its title. These are mine, and they cover the likely changes:

1. **Report every winner:** Implement `closest_values_tied(root, target)`. It returns all the values at the smallest distance, in ascending order. The list has one or two values.
2. **The `k` nearest values:** Implement `closest_k_values(root, target, k)`. It returns the `k` nearest values in ascending order. This is LeetCode 272.
3. **Many queries on one tree:** Implement `RepeatedClosest(root)` with a method `query(target)`. The tree does not change, and many queries arrive.
4. **Tree from a list:** Implement `build_tree(level_order)`, which turns the level-order list into nodes.

## Follow-ups

The source lists no follow-ups. These are mine:

1. Do you have to visit every node? How many nodes do you read?
2. What does your method cost when the tree is not balanced?
3. What changes when the interviewer wants the larger value on a tie?
4. What changes when the tree may hold repeated values?
5. How do you compare two distances safely when `target` is a floating-point number?
6. Other threads insert and delete nodes while you answer. What can go wrong, and what would you do?

## Assumptions

- A tie goes to the smaller value. The source gives no tie rule, and this choice follows the current public form. The rule also applies when a tie decides the last place among `k` values.
- Distances are compared exactly. Two distances that differ by a tiny amount are not a tie, even if rounded subtraction makes them look equal.
- A node whose value equals `target` has distance 0, so it is the only winner.
- The caller guarantees the search-tree order. The functions do not check it.
- Repeated values are outside the limits. The functions still accept them when the sorted order holds. `closest_values_tied` lists each value once, and `closest_k_values` counts each copy.
- An empty tree has no nearest value, so `closest_value`, `closest_values_tied`, `closest_k_values` and `RepeatedClosest.query` raise `ValueError`. Creating `RepeatedClosest(None)` is allowed.
- `ValueError` is raised when `target` is not a finite `int` or `float`. It is also raised when `k` is not an integer, is below 1 or is above the number of nodes. Booleans are rejected for both.
- The tree can be one long path of $10^4$ nodes, and the code must handle it.
- `build_tree` raises `ValueError` for an entry that is neither an integer nor `None`, and for an entry that belongs to no node. Missing entries at the end of the list count as `None`.
