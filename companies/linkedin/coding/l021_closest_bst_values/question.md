# l021: K values in a binary search tree closest to a target

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** Senior, applications track | **Round:** onsite coding, in the same round as l020 (combinations_to_target) | **Reported month:** Sep to Oct 2026 (last asked 17 Oct 2026) | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep to Oct 2026). The candidate said that the problem is LeetCode 272. The full statement, two examples, the limits and one follow-up were available. The panels with extra test cases were closed in the source pages.

## Problem

You receive three inputs:

- `root` is the root of a binary search tree. Each node holds an integer, and all the integers are different.
- `target` is a real number. It does not have to be in the tree.
- `k` is a positive integer that is at most the number of nodes.

Write `closest_k_values(root, target, k)`, which returns the `k` values in the tree that are nearest to `target`. The distance of a value `v` is `|v - target|`.

Return the values in ascending order. When two values are equally near, prefer the smaller one. The candidate's report does not state these two rules. The source added them so that every input has one expected output.

The examples write a tree as a level-order list with `null` for a missing node. Each real node, in list order, takes the next two entries as its left and right children.

## Examples

These examples come from the source:

```text
root = [4, 2, 5, 1, 3], target = 3.714286, k = 2 -> [3, 4]
root = [2, 1, 3],       target = 2.5,      k = 1 -> [2]
```

In the first example, 4 is about 0.29 away and 3 is about 0.71 away. In the second example, 2 and 3 are both 0.5 away, so the smaller value wins.

These examples are mine:

```text
root = [10, 5, 20, 1, 7, null, 40], target = 8,   k = 3 -> [5, 7, 10]
root = [10, 5, 20, 1, 7, null, 40], target = 100, k = 2 -> [20, 40]
```

## Constraints

The source gives these limits:

- The tree holds between 1 and $10^4$ nodes.
- Node values and `target` are between $-10^9$ and $10^9$.
- $1 \le k \le n$, where $n$ is the number of nodes.
- The tree is a strict binary search tree with distinct values.

The source does not promise that the tree is balanced in the base problem.

## Variants

1. **Any order, unique answer (from the source):** One version of the statement accepts the values in any order and promises that the set of `k` nearest values is unique. An ascending answer also satisfies this version.
2. **Unknown `k` (mine):** Implement `iter_closest(root, target)`, which hands out the values one at a time from the nearest to the farthest. The caller stops when it has enough.
3. **Many queries on one tree (mine):** Implement `RepeatedClosest(root)` with a method `query(target, k)`. The tree does not change, and many queries arrive.
4. **Tree from a list (mine, based on the source's input format):** Implement `build_tree(level_order)`, which turns the level-order list into nodes.

## Follow-ups

1. The tree is balanced. Can you answer in less than $O(n)$ time, without visiting every node? Implement it as `closest_k_values_balanced`. (source)
2. What does that faster version cost when the tree is not balanced? (mine)
3. What happens when `k` is close to $n$? (mine)
4. What changes when the tree may hold repeated values? (mine)
5. Each node also has a link to its parent. Can you lower the extra memory? (mine)
6. Other threads insert and delete nodes while you answer. What can go wrong, and what would you do? (mine)

## Assumptions

- The output is in ascending order. The first source example also appears in the source as `[4, 3]`, which is the same set in the any-order version.
- A tie goes to the smaller value. This rule also applies when the tie decides the last place among the `k` values.
- Distances are compared exactly. Two distances that differ by a tiny amount are not a tie, even if rounded subtraction makes them look equal.
- A node whose value equals `target` has distance 0.
- The caller guarantees the search-tree order. The functions do not check it, because a full check reads every node.
- Repeated values are outside the source's limits. The functions still accept them when the sorted order holds, and they count each copy as its own value.
- An empty tree has no valid `k`, so the three functions that take `k` raise `ValueError`. `iter_closest` returns an empty iterator.
- `ValueError` is raised when `k` is not an integer, is below 1 or is above $n$. It is also raised when `target` is not a finite `int` or `float`. Booleans are rejected for both.
- The tree can be one long path of $10^4$ nodes, and the code must handle it.
- `build_tree` raises `ValueError` for an entry that is neither an integer nor `None`, and for an entry that belongs to no node. Missing entries at the end of the list count as `None`.
