# b026: Reverse a linked list in place

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** untagged. **Level:** untagged. **Round:** a coding part of 10 minutes, after 50 minutes of technical questions. **Reported month:** Sep 2026. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (Sep 2026). A question page and a short listing card were available. They give the task, the ban on new nodes and some practice advice. They have no example, size limit, variant or follow-up.

## Problem

You receive the head of a linked list. Turn the list around, so that the last node comes first and the first node comes last. Do this by changing the links between the nodes that already exist. You may not create new nodes.

The report does not describe the node or the return value. This entry uses a singly linked list, where each `ListNode` has the fields `val` and `next`. Implement `reverse_list(head)`, which returns the new head.

## Examples

The source gives no example. I wrote these:

| List | Output | Reason |
|---|---|---|
| 1, 2, 3, 4, 5 | 5, 4, 3, 2, 1 | Every link turns around. |
| 1, 2 | 2, 1 | This is the shortest list that changes. |
| 7 | 7 | A single node is its own reverse. |
| empty | empty | The function returns `None`. |
| 4, 4, 9 | 9, 4, 4 | Values can repeat, and the two nodes with 4 also trade places. |

## Constraints

- New nodes are not allowed. This limit comes from the source.
- The source gives no limits on the length or on the values.
- Aim for O(n) time and O(1) extra space, which is the cost that the source's practice notes name.

**Practice plan from the source:** Take 15 minutes for the iterative code, and then 10 minutes to trace lists with zero, one and three nodes. Check that the nodes are the same objects, and that a second reversal restores the list.

## Variants

The source shows no variant. I added these three because they are natural next steps:

1. **Recursive form (my addition):** Solve the base problem with recursion, and say when it fails. Implement `reverse_list_recursive(head)`.
2. **Part of the list (my addition):** Reverse only the nodes from position `left` to position `right`. Positions start at 1, and both ends are included. Implement `reverse_between(head, left, right)`. For 1, 2, 3, 4, 5 with `left = 2` and `right = 4`, the output is 1, 4, 3, 2, 5.
3. **Doubly linked list (my addition):** Each `DoublyNode` has the fields `val`, `prev` and `next`. Reverse the list so that it reads correctly in both directions. Implement `reverse_doubly(head)`.

The entry b013 covers reversal in groups of `k`.

## Follow-ups

The source shows no follow-up. I wrote these for practice:

1. How do you show that the code changed the links and did not build a new list?
2. What does the caller's old `head` variable point to after the call?
3. What does your loop do if the list contains a cycle?
4. What changes if the caller must keep the original list?
5. How does the code look in C++ when each node owns the next one through `std::unique_ptr`?

## Assumptions

1. **Node and return value:** The list is singly linked, and the function returns the new head. The practice page behind this entry makes the same assumption, and it says that the report does not confirm it.
2. **No new nodes:** The result holds the same node objects as the input. Swapping values between nodes does not count as changing links, so no function changes a `val`.
3. **Zero length:** An empty list gives `None`. A single node comes back as it is, with `next` equal to `None`.
4. **Values:** They can repeat and can have any type, because the code never compares them.
5. **Cycles:** The input has no cycle, and `reverse_list` does not check for one. The third follow-up explains what happens if this is wrong. The helper `to_list` raises `ValueError` on a cycle, so a wrong link cannot hang a test.
6. **Position rule for variant 2:** A call is valid when 1 <= `left` <= `right` <= length. When `left` equals `right`, the list stays unchanged. Any other call raises `ValueError` before a link changes, and this includes zero, negative positions and an empty list.
7. **Depth for variant 1:** The recursive form is only for short lists. Python's default recursion limit is 1000, so the iterative form is the answer to submit.
8. **Doubly linked input:** The given head is the real first node, so its `prev` is `None`, and the `prev` and `next` links agree with each other.
