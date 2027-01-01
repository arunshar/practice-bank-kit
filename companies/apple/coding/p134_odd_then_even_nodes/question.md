# p134: Move odd-position list nodes ahead of even-position nodes

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (May 2026). The source gives the task, two examples and the limits. It names no function and lists no follow-ups.

## Problem

You receive the head of a singly linked list. Number the nodes by position, and give the first node the number 1. Positions 1, 3, 5 and so on are odd, and positions 2, 4, 6 and so on are even.

Rearrange the list so that all the odd-position nodes come first and all the even-position nodes come after them. Inside each group, the nodes keep the order that they had before. Return the head of the rearranged list.

The position decides the group. The value stored in the node does not matter.

For practice, the node class is `ListNode(val, next)` and you write `odd_then_even(head)`.

## Examples

The first two examples come from the source. The others are mine.

| Input | Output |
|---|---|
| `[1,2,3,4,5]` | `[1,3,5,2,4]` |
| `[2,1,3,5,6,4,7]` | `[2,3,6,7,1,5,4]` |
| `[1,2,3,4]` | `[1,3,2,4]` |
| `[8,9]` | `[8,9]` |
| `[5]` | `[5]` |
| `[]` | `[]` |

## Constraints

From the source:

- The list has between 0 and 10,000 nodes.
- Each value is between -1,000,000 and 1,000,000.

I add two practice rules. Move the existing nodes, leave every `val` alone and create no new nodes. In `odd_then_even`, use only a fixed number of extra variables.

## Variants

The source lists no variants. These three are mine.

1. **More than two groups:** Write `group_by_step(head, step)`. The first group holds positions 1, 1 + `step`, 1 + 2 · `step` and so on. The second group starts at position 2, and the pattern continues up to position `step`. For `[1,2,3,4,5,6,7]` with `step = 3`, the result is `[1,4,7,2,5,3,6]`.
2. **Group by value:** Write `odd_values_first(head)`. Now the nodes with odd values come first, and the nodes with even values follow. Both groups keep their order. For `[2,1,3,5,6,4,7]`, the result is `[1,3,5,7,2,6,4]`.
3. **Undo the change:** Write `restore_positions(head)`. It receives a list that `odd_then_even` returned, and it puts every node back in its first position. For `[1,3,5,2,4]`, the result is `[1,2,3,4,5]`.

## Follow-ups

The source lists no follow-ups. These are mine.

1. Can you do it with constant extra memory and one pass?
2. Why move nodes and not copy values between nodes?
3. What changes for a doubly linked list?
4. What happens to your code if the input list contains a cycle?
5. How would you do the same thing on an array?
6. What goes wrong if another thread reads the list while you rearrange it?

## Assumptions

- **Return value:** Each function returns the head of the list. An empty list gives `None`.
- **Same nodes:** The functions change the `next` links of the input nodes. The caller's old list no longer exists in its first order.
- **End of the list:** The last node of the result has `next` equal to `None`.
- **No cycle:** The input ends with a node whose `next` is `None`. The functions do not check this.
- **Step:** `step` is an integer of at least 1, and anything else raises `ValueError`, including a boolean. A step of 1 leaves the list unchanged, and so does a step of at least the list length.
- **Value parity:** Zero is even, and -3 is odd.
- **Limits:** The code does not enforce the limits on length or values.
