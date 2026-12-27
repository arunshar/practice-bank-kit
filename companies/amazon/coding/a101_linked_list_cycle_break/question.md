# a101: Detect and break a linked-list cycle

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding | **Reported:** month not tagged | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Amazon interview (month not tagged). Only a short summary was available, and its last sentence was incomplete. It gave the task and a hint, but no examples, limits or function signature.

## Problem

You are given the head of a singly linked list. Each node has a value and one `next` pointer. In a healthy list, the last node has `next` equal to null.

Some lists are damaged. Their last node points back to an earlier node, or to itself, so a walk along `next` never ends. The first node of the loop that you reach from the head is the cycle entry.

Decide whether the list has a cycle. If it does, repair the list in place. Find the last node of the cycle, which is the node whose `next` leads back to the entry, and set that pointer to null. All other pointers stay as they are.

The base function is `break_cycle(head)`. It returns `True` if it broke a cycle and `False` if there was none.

## Examples

The source gives no example. All of these examples are mine. "Entry" is the zero-based position that the last node points to.

| Example | Values in order | Entry | Return value | List after the call |
|---|---|---|---|---|
| 1 | `3, 7, 1, 9, 4` | 2 (value 1) | `True` | `3, 7, 1, 9, 4`, then null |
| 2 | `5, 6, 8` | 0 (value 5) | `True` | `5, 6, 8`, then null |
| 3 | `2, 4` | 1 (value 4 points to itself) | `True` | `2, 4`, then null |
| 4 | `1, 2, 3` | none | `False` | unchanged |

**Example 5 (for variant 4):** `links = [3, None, 0, 4, 0]` and `head = 2`. The walk visits slots 2, 0, 3, 4 and then returns to slot 0. The call returns `True`, and `links` becomes `[3, None, 0, 4, None]`.

## Constraints

- The source gives no limit on the length of the list. Plan for lists that are far longer than 1,000 nodes.
- I assume that the length is not given to you.
- Values may repeat, so a repeated value does not show a cycle.
- The list may be empty.

## Variants

The source lists no variants. All of these are mine.

1. **Detect only:** Return whether the list has a cycle, and do not change it. Write `has_cycle(head)`.
2. **Find the entry:** Return the entry node, or null when there is no cycle. Do not change the list. Write `cycle_entry(head)`.
3. **Measure the cycle:** Return the number of nodes in the cycle, or 0 when there is none. Do not change the list. Write `cycle_length(head)`.
4. **Slots in place of pointers:** The list is stored in an array, where `links[i]` is the slot that follows slot `i`, or `None` at the end. Break the cycle that is reached from slot `head`. Write `break_cycle_in_links(links, head)`.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. Can you do it with a constant amount of extra memory?
2. Prove that your method stops, and that it finds the right node.
3. How many `next` pointers does your method read in the worst case?
4. What happens in your code when the whole list is one cycle, so that the entry is the head?
5. Another thread may add or remove nodes while you run. What changes?
6. In production you find a list with a cycle. Is cutting the pointer enough?
7. Each read of `next` is a slow network call. How would you reduce the number of reads?

## Assumptions

1. **Return value:** The source does not give one. `break_cycle` returns `True` if it changed the list and `False` if it did not. The head never changes, so it is not returned.
2. **Which pointer to cut:** Only the pointer from the last node of the cycle to the entry is cut. Every node stays reachable from the head, in the same order.
3. **Entry:** The entry is the first node of the cycle on the walk that starts at `head`. If the caller passes a node inside the cycle, that node is the entry.
4. **Self-loop:** A node whose `next` is itself is a cycle of length 1. Its own pointer is cut.
5. **Whole list:** The entry may be the head. The last node then points to the head, and that pointer is cut.
6. **Empty list:** A null head has no cycle. The results are `False`, null and 0.
7. **Identity:** Two nodes are the same only if they are the same object. Equal values mean nothing.
8. **At most one cycle:** Each node has one `next`, so a walk from the head can reach at most one cycle.
9. **Slots:** Slot numbers start at 0. `head` and every entry of `links` must be `None` or an integer from 0 to `len(links) - 1`. Any other value raises `ValueError`, even in a slot that the walk does not reach, and nothing is changed. Booleans are rejected.
10. **Unreachable slots:** A cycle in `links` that cannot be reached from `head` is ignored and stays as it is.
11. **Threads:** Nothing else changes the list during the call.
