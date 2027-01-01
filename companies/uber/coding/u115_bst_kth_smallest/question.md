# u115: Kth smallest value in a binary search tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported month:** Apr 2026 | **Mentions:** 2 (the page links two related reports, and its frequency label is low) | **Difficulty:** medium

**Source:** a reported Uber interview (Apr 2026). The page gives a full statement with two examples and two follow-ups. The answer is reused from the amazon bank (a050) and was adapted.

## Problem

You are given a binary search tree, through its root node, and a rank `k`. In such a tree, every value in the left subtree of a node is smaller than the node's value, and every value in its right subtree is larger. Both subtrees are binary search trees too.

Imagine all the values written in increasing order. Return the value at position `k`, where the first position is 1.

Implement `kth_smallest(root, k)`. The source gives no function name, so this name is mine. Each `TreeNode` has the fields `val`, `left` and `right`. Return the value, not the node.

The examples write a tree as a list that goes level by level from left to right, where `null` marks a missing child.

## Examples

Examples 1 and 2 come from the source. The other examples are mine.

| # | Tree | `k` | Answer | Reason |
| --- | --- | --- | --- | --- |
| 1 | `[2,1,3]` | 1 | 1 | This is the smallest value. |
| 2 | `[4,3,5,2,null]` | 4 | 5 | The sorted values are 2, 3, 4, 5. |

Examples 3 to 5 use this tree, whose sorted values are 1, 3, 5, 6, 8, 10, 12:

```text
          8
        /   \
       3     12
      / \    /
     1   6  10
        /
       5
```

| # | `k` | Answer | Reason |
| --- | --- | --- | --- |
| 3 | 1 | 1 | This is the smallest value. |
| 4 | 4 | 6 | The values 1, 3 and 5 come before it. |
| 5 | 7 | 12 | This is the largest value. |

**Example 6:** The tree is the chain 1, 2, 3, 4, where each node is the right child of the one before it. For `k` = 4 the answer is 4.

**Example 7:** The tree is the chain 4, 3, 2, 1, where each node is the left child of the one before it. For `k` = 1 the answer is 1.

## Constraints

These limits come from the source.

- `1 <= k <= number of nodes <= 1000`
- `0 <= val <= 1000`

## Variants

Variants 1 and 2 come from the source. Variant 3 is mine.

1. **Kth largest:** Implement `kth_largest(root, k)`, where rank 1 is the largest value. **Example 8:** in the tree of examples 3 to 5, `k` = 2 gives 10.
2. **Constant extra space:** Implement `kth_smallest_low_memory(root, k)`. It may use only a fixed number of extra variables, with no recursion and no list, set or other collection. It may change child pointers while it runs, but the tree must have its original shape when the function returns or raises. This also holds when you know the answer long before the walk would end. **Example 9:** the answers are the same as in examples 1 to 7.
3. **Values that change:** Implement a class `RankedSet` with four operations, for a workload that mixes many updates with many rank queries. The method `add(value)` returns `True` if the value is new and `False` if it was already there. The method `remove(value)` returns `True` if the value was there and `False` if it was not. The method `kth(k)` returns the kth smallest value. `len()` returns the number of values. **Example 10:** add 8, 3, 12 and 6. Then `kth(2)` is 6. Remove 3, and `kth(2)` becomes 8.

## Follow-ups

The first two come from the source. I added the others.

1. Can you solve it with constant extra space, without recursion and without your own stack? This is variant 2.
2. How do you find the kth largest value? This is variant 1.
3. How does your code behave for the first and the last rank, on a balanced tree and on a chain?
4. The tree changes often, and rank queries arrive between the changes. What would you do?
5. How would you return the median of the tree?
6. The values are split across many machines, and each machine holds one range of values. How would you find the kth smallest value?

## Assumptions

1. **Invalid rank:** The source promises a valid rank. The code still raises `ValueError` when `k` is less than 1 or greater than the number of nodes. An empty tree has no valid rank, so it raises `ValueError` too.
2. **Type of `k`:** `k` is an integer. The code does not check its type.
3. **Ties:** The source makes all values different. If values do repeat, each node takes its own rank. The sorted values 2, 2, 3 therefore have 2 at ranks 1 and 2, and 3 at rank 3. An equal value may be on either side, as long as the sorted reading order holds.
4. **`RankedSet` ties:** The class stores each value once, so a repeated `add` changes nothing.
5. **Valid tree:** The functions do not check that the tree follows the search order.
6. **Input changes:** `kth_smallest` and `kth_largest` do not modify the tree. Only variant 2 may do so, and it restores the tree before it ends.
7. **Limits:** The code does not enforce the limits. It also works for larger trees, for a single long chain, and for negative values.
