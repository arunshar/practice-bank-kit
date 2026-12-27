# h018: Intersection of two linked lists that may have cycles

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes | **Reported:** May 2026 | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** low

**Source:** a reported Airbnb interview (May 2026). The full question page was available, but it shows no sample data and no size limits. The two mentions are the related discussions on the listing card. The trend report counts one mention in its window. Part of the answer is reused from the linkedin bank (l039), where the lists have no cycles in the base problem.

## Problem

You receive the heads of two singly linked lists, `head_a` and `head_b`. Each node is a `ListNode` with a `value` and a `next` field. Either list may end normally, or it may loop back into itself and never end.

Write `lists_intersect(head_a, head_b)`. It returns `True` when at least one node belongs to both lists, and `False` otherwise. The shared part can be a plain chain, or it can include a cycle.

Two nodes with equal values are still different nodes. Only the identity of a node counts.

In the reported round, the interviewer did not mention that cycles are possible. The candidate was expected to ask.

## Examples

The source gives no data. It only suggests that you trace two shapes by hand: two tails that join one chain, and a tail that runs into the middle of a cycle. The data below is mine. An arrow back to a value means that the last node points to that earlier node.

```text
1. Two tails join one chain
   A: 1 -> 2 -> 7 -> 8        B: 3 -> 7 -> 8, with the same nodes 7 and 8        -> True

2. A tail runs into the middle of a cycle
   A: 1 -> 2 -> 3 -> 4 -> back to 2        B: 9 -> 3, the same node 3 as in A    -> True

3. Equal values in separate nodes
   A: 1 -> 2 -> 3             B: 1 -> 2 -> 3, built from separate nodes          -> False

4. Two separate cycles
   A: 1 -> 2 -> back to 1     B: 1 -> 2 -> back to 1, built from separate nodes  -> False

5. Only one list has a cycle
   A: 1 -> 2 -> back to 1     B: 5 -> 6                                          -> False

6. One empty list
   A: empty                   B: 1                                               -> False
```

## Constraints

The source states no limits. I chose these:

- Each list has between 0 and $10^5$ distinct nodes.
- The lists must not be modified, not even for a moment.
- The time must be linear in the number of distinct nodes.

## Variants

1. **Return the node (from the source):** Implement `first_shared_node(head_a, head_b)`. It returns the first shared node, or `None` when there is none. The source calls this optional at first, and the interviewer then asks for it as a follow-up. It expects you to list about five cases and handle each one:
   - Neither list has a cycle.
   - Exactly one list has a cycle.
   - Each list has its own separate cycle.
   - Both lists run into the same cycle, but they enter it at different nodes.
   - Both lists share a tail that runs into one cycle.
2. **Bounded streams (mine, made from the source's last follow-up):** Implement `streams_share_item(stream_a, stream_b, limit)`. Each stream is an iterator that may never end. Return `True` when some item among the first `limit` items of one stream equals an item among the first `limit` items of the other stream, and `False` otherwise. Never take more than `limit` items from a stream.

## Follow-ups

The first two come from the source, and the others are mine.

1. A solution with $O(n + m)$ extra space is accepted as a warm-up. Can you do it with $O(1)$ extra space?
2. What changes when both inputs are infinite generators and not fixed linked lists?
3. Can exactly one of two intersecting lists have a cycle? Prove your answer.
4. When can swapping `head_a` and `head_b` change the node that variant 1 returns?
5. The interviewer has no test inputs ready. Which ones do you build by hand, and in which order?

## Assumptions

- **Node fields:** The source names only the type `ListNode`. I chose the fields `value` and `next`.
- **Empty lists:** A head may be `None`, which means an empty list. An empty list shares no node with anything, not even with another empty list.
- **Same head:** When both heads are the same node, the lists intersect, and that node is the first shared node.
- **One list inside the other:** `head_b` may be a node inside list A, on or before its cycle. The lists then intersect. The same holds with the roles swapped.
- **A node that points to itself:** This is a cycle of length one.
- **First shared node:** It is the first node in the order of list A that `head_b` can also reach. The source leaves this open. The choice matters only when both lists enter one cycle at different nodes.
- **Bad head:** A head that is neither a `ListNode` nor `None` raises `ValueError`.
- **Stream items:** Items are integers or strings, and they are compared by equality. A stream may end before `limit` items.
- **Stream limit:** `limit` is an integer that is zero or more. A limit of 0 returns `False`. A negative limit, a boolean or any other type raises `ValueError`.
