# l047: Second smallest value in a tournament tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** New grad | **Round:** phone screen, main question after a short warm-up, l024 (valid_number_string) | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). The candidate's short description, a fuller statement written by the source, one example and the limits were available. The hint and test-case panels were closed in the source pages. A separate trends report lists only the title and two keywords.

## Problem

A knockout tournament is stored as a binary tree. Every leaf holds the value of one competitor. Every other node has exactly two children and holds the smaller of their two values, so the smaller value wins each match and moves up.

You receive `root`. Each node has the fields `val`, `left` and `right`, and a leaf has `None` for both children.

Write `second_minimum(root)`, which returns the second smallest value among the leaves. Second smallest means the item at position two after you sort all the leaf values. It equals the minimum when two leaves share the minimum.

Return `-1` when the tree has fewer than two leaves.

The interviewer asks for a method that is faster than $O(N)$ on $N$ nodes, and the target is $O(\log N)$.

## Examples

This example comes from the source:

```text
        1
      /   \
     1     3
    / \   / \
   4   1 3   8

second_minimum(root) -> 3
```

The leaves are 4, 1, 3 and 8, and the second one in sorted order is 3.

These examples are mine. Each one lists the leaves from left to right:

```text
leaves = [2, 2, 5, 9]     -> 2     (two leaves share the minimum)
leaves = [7, 9]           -> 9
leaves = [-5, 0, -3, 4]   -> -3
leaves = [1, 2, 3, 4]     -> 2     (the top two meet in the first match)
leaves = [6]              -> -1    (there is only one leaf)
```

## Constraints

The source gives these limits:

- All leaves are at the same depth.
- The number of leaves $L$ is between 2 and $2^{20}$.
- Values are signed 32-bit integers.
- The target is $O(\log L)$ time and $O(1)$ extra space. A recursion stack does not count toward the space.

## Variants

1. **Second distinct value (from the source's title):** The source labels this question with the name of LeetCode 671, which asks for the smallest value that is strictly larger than the minimum. Implement `second_distinct_minimum(root)`, and return `None` when all leaves are equal.
2. **Plain list (mine):** You receive an unsorted list of $n \ge 2$ integers and no tree. Implement `two_smallest(values)`, which returns the smallest and the second smallest value. Use at most $n + \lceil \log_2 n \rceil - 2$ comparisons between values.
3. **The `k` smallest values (mine):** Implement `k_smallest(root, k)`, which returns the `k` smallest leaf values in ascending order. It must not read the whole tree when `k` is small.
4. **Changing scores (mine):** Implement `TournamentTree(values)` with `replace(index, value)` and `second_minimum()`. Calls to the two methods are mixed, and neither may scan all the values.

## Follow-ups

1. Explain the property of the tournament tree that lets you skip most of the nodes. Why is your method certain to find the second smallest value? (source, reworded so that it does not name the method)
2. Does your argument still hold when values repeat? (mine)
3. Can the second distinct value also be found in $O(\log L)$ time? (mine)
4. What changes when the leaves are at different depths? (mine)
5. The return value `-1` can also be a real leaf value. How would you fix the interface? (mine)
6. How would you return the leaf itself, or its position, and not only its value? (mine)

## Assumptions

- The question is about the leaves. The candidate's description says "in the entire tree", but every inner node repeats a leaf value, so counting inner nodes would only count the winner several times.
- A tie counts as two items. For leaves `[2, 2, 5, 9]` the answer is 2. Only `second_distinct_minimum` skips repeats.
- When both children hold the same value, either one may be treated as the winner. The answer is the same.
- `root = None` and a single leaf both give `-1`, although the source's limits exclude them.
- `-1` is also a legal leaf value, so the caller cannot tell the two meanings apart from the result alone. The base function keeps the source's rule. `second_distinct_minimum` returns `None` when there is no answer, while LeetCode uses `-1` there.
- The tree functions also accept leaves at different depths. The time then depends on the height of the tree, and a tree can be one long path that is deeper than Python's recursion limit.
- A node with exactly one child, or an inner node whose value is not the smaller of its children's values, is invalid. The tree functions raise `ValueError` when they meet such a node. They do not search the nodes that they would otherwise skip.
- `two_smallest` raises `ValueError` for fewer than two values. `TournamentTree` raises it for an empty list, and its `second_minimum` returns `-1` when it holds one value.
- `k_smallest` raises `ValueError` when `k` is not an integer, is below 1, or is larger than the number of leaves. An empty tree has no valid `k`.
- `replace` raises `ValueError` for an index that is not an integer from 0 to $n - 1$. Negative indices are rejected.
- The functions that take a list raise `ValueError` for an entry that is not an integer, and booleans do not count as integers. They do not enforce the 32-bit range.
