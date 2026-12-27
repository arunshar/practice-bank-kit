# l054: Merge two sorted linked lists

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported LinkedIn interview (month untagged). Only a title was available, in a list of coding problems. The statement below follows the standard form of this well-known problem (LeetCode 21), in my own words. The examples, limits, variants and follow-ups are all mine.

## Problem

You receive the heads of two singly linked lists, `head_a` and `head_b`. The values in each list never decrease from one node to the next.

Write `merge_two_sorted(head_a, head_b)`. It joins the nodes of both lists into one list whose values never decrease, and it returns the head of that list. Reuse the nodes you were given and change only their `next` links. Return `None` when both lists are empty.

## Examples

The source shows no examples. These are mine:

```text
A: 1 -> 4 -> 6     B: 2 -> 3 -> 7 -> 9    -> 1 -> 2 -> 3 -> 4 -> 6 -> 7 -> 9
A: 2 -> 5          B: 2 -> 2 -> 5         -> 2 -> 2 -> 2 -> 5 -> 5
A: 1 -> 2          B: 8 -> 9              -> 1 -> 2 -> 8 -> 9
A: empty           B: -3 -> 0             -> -3 -> 0
A: empty           B: empty               -> empty
```

In the second example, the first 2 and the first 5 of the result are the nodes from A.

## Constraints

The source gives no limits. I chose these:

- Let $m$ and $n$ be the list lengths. Each is between 0 and $10^5$.
- Node values are integers, and they may be negative or repeated.
- The time must be $O(m + n)$.
- The extra space must be $O(1)$, and the call stack counts as space.

## Variants

The source shows no variants. These are mine.

1. **Keep the inputs:** Implement `merge_as_copy(head_a, head_b)`. It returns the same values in the same order, but it builds new nodes and leaves both input lists as they were.
2. **Each value once:** Implement `merge_unique(head_a, head_b)`. It reuses nodes, and the result holds each distinct value exactly once, in increasing order.
3. **Largest first:** Implement `merge_descending(head_a, head_b)`. It reuses nodes and returns them from the largest value to the smallest. Read each list only from front to back, and use $O(1)$ extra space.
4. **Many lists:** Implement `merge_many(heads)`. It takes any number of sorted lists and joins all of their nodes into one sorted list.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Can you write it with recursion, and would you ship that version?
2. What does it mean for the merge to be stable, and which line of the code decides it?
3. What happens when both arguments are the same list, or when the two lists share their last nodes?
4. How would you merge two sorted arrays when the first one has free space at its end?
5. One list has a million nodes and the other has three. Can you do better than reading everything?
6. The two inputs are sorted files that do not fit in memory. What changes?
7. Other threads may read or change the lists during the merge. What do you do?

## Assumptions

- **Order:** "Sorted" means that values never decrease, so repeated values are allowed.
- **Ties:** When a node of A and a node of B have equal values, the node of A comes first. Nodes from the same list keep their order.
- **Ties with many lists:** Equal values follow the order of the lists in `heads`.
- **Ties in the descending result:** The result is the exact reverse of the base result, so nodes of B come before nodes of A on a tie.
- **Ties in the unique result:** The kept node is the first one with that value in the base result. The `next` link of every dropped node becomes `None`.
- **Empty lists:** A head may be `None`, which means an empty list. `merge_many` returns `None` for an empty collection of heads.
- **Old heads:** After a merge that reuses nodes, the caller uses only the returned head.
- **Bad head:** A head that is neither a `ListNode` nor `None` raises `ValueError`.
- **Unsorted input:** A list whose values decrease somewhere raises `ValueError`.
- **Shared nodes:** A function that reuses nodes raises `ValueError` when two of its lists share any node. `merge_as_copy` accepts such lists, because it changes no links.
- **State after an error:** Every input list is unchanged when a `ValueError` is raised.
- **Cycles:** The caller promises that no list contains a cycle, and the functions do not check this.
