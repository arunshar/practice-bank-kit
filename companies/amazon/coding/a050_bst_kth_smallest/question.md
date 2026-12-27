# a050: Kth smallest element in a binary search tree

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: untagged | level: untagged | round: phone screen | reported month: Sep 2026 | mentions: 1 | difficulty: untagged | listed frequency: single report

**Source:** a reported Amazon interview (Sep 2026). A listing summary and a short question page were available. The page names a public problem, LeetCode 230, states the task in one sentence and shows no date. It says that Amazon's exact interface and follow-ups are not known.

## Problem

You get the root of a binary search tree and an integer `k`. In such a tree, the values in the left subtree of a node come before the node's value in sorted order, and the values in its right subtree come after it.

Imagine all the values written in increasing order. Return the value at position `k`, where the first position is 1. The rank `k` is valid, so it is between 1 and the number of nodes.

Implement `kth_smallest(root, k)`. Each `TreeNode` has the fields `value`, `left` and `right`. Return the value, not the node.

## Examples

The source shows no worked examples, so all of these are mine. Examples 1 to 3 use this tree, whose sorted values are 1, 3, 5, 6, 8, 10, 12:

```text
          8
        /   \
       3     12
      / \    /
     1   6  10
        /
       5
```

| Example | `k` | Answer | Reason |
| --- | --- | --- | --- |
| 1 | 1 | 1 | This is the smallest value. |
| 2 | 4 | 6 | The values 1, 3 and 5 come before it. |
| 3 | 7 | 12 | This is the largest value. |

**Example 4:** The tree is the chain 1, 2, 3, 4, where each node is the right child of the one before it. For `k` = 4 the answer is 4.

**Example 5:** The tree is the chain 4, 3, 2, 1, where each node is the left child of the one before it. For `k` = 1 the answer is 1.

## Constraints

- `k` starts at 1 and is a valid rank.
- The source gives no limit on the size, the height or the values. The tree may be a single long chain.

## Variants

The source describes no variants. These three are mine.

1. **Kth largest:** Implement `kth_largest(root, k)`, where rank 1 is the largest value. **Example 6:** in the first tree, `k` = 2 gives 10.
2. **Very little memory:** Implement `kth_smallest_low_memory(root, k)`. It may use only a fixed number of extra variables, with no recursion and no list, set or other collection. It may change child pointers while it runs, but the tree must have its original shape when the function returns or raises. **Example 7:** the answers are the same as in Examples 1 to 5.
3. **Values that change:** Implement a class `RankedSet` with four operations, for a workload that mixes many updates with many rank queries. The method `add(value)` returns `True` if the value is new and `False` if it was already there. The method `remove(value)` returns `True` if the value was there and `False` if it was not. The method `kth(k)` returns the kth smallest value. `len()` returns the number of values. **Example 8:** add 8, 3, 12 and 6. Then `kth(2)` is 6. Remove 3, and `kth(2)` becomes 8.

## Follow-ups

The source reports no interview follow-ups. The first two come from the preparation advice on its page. The others are mine.

1. Trace your code by hand on Example 2. Why does its count advance exactly once for each value?
2. How does your code behave for the first and the last rank, on a balanced tree and on a chain?
3. What happens to your code on a chain of one million nodes?
4. The tree changes often, and rank queries arrive between the changes. What would you do?
5. How would you return the median of the tree?
6. The values are split across many machines, and each machine holds one range of values. How would you find the kth smallest value?

## Assumptions

1. **Interface:** The source does not confirm one. The functions take the root node and return a value.
2. **Invalid rank:** The source promises a valid rank. The code still raises `ValueError` when `k` is less than 1 or greater than the number of nodes. An empty tree has no valid rank, so it raises `ValueError` too.
3. **Type of `k`:** `k` is an integer. The code does not check its type.
4. **Ties:** The usual version has unique values. If values do repeat, each node takes its own rank. The sorted values 2, 2, 3 therefore have 2 at ranks 1 and 2, and 3 at rank 3. An equal value may be on either side, as long as the sorted reading order holds.
5. **`RankedSet` ties:** The class stores each value once, so a repeated `add` changes nothing.
6. **Valid tree:** The functions do not check that the tree follows the search order.
7. **Input changes:** `kth_smallest` and `kth_largest` do not modify the tree. Only variant 2 may do so, and it restores the tree before it ends.
8. **Values:** The values are integers, and negative numbers and zero are allowed.
