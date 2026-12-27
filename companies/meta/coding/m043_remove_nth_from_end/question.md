# m043: Remove the nth node from the end of a linked list

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty easy | roles SWE | level Senior SDE | round phone screen, second problem | reported May 2026 | mentions 1

**Source:** a reported Meta interview (May 2026). The source gives the input, the output, the one-pass rule and some preparation notes, and it names the task as LeetCode 19. It gives no example, no size limit, no variant and no follow-up. The preparation notes describe the approach, so they are in `solution.md`.

## Problem

You receive the head of a singly linked list and an integer `n`. Count positions from the tail, so that the last node is number 1, the node before it is number 2, and so on.

Write `remove_nth_from_end(head, n)`. It takes node number `n` out of the list and returns the head of the list that remains. You must do this in one pass over the list.

Each node is a `ListNode` with a value `val` and a link `next`. The link of the last node is `None`.

## Examples

The source gives no examples. All of these are mine.

| List | `n` | Result | Reason |
|---|---|---|---|
| `3 -> 8 -> 5 -> 1 -> 9` | 2 | `3 -> 8 -> 5 -> 9` | Counting from the tail, 9 is number 1 and 1 is number 2. |
| `3 -> 8 -> 5` | 1 | `3 -> 8` | The last node goes away. |
| `3 -> 8 -> 5` | 3 | `8 -> 5` | The head goes away, so the function returns a new head. |
| `7` | 1 | empty list (`None`) | The only node goes away. |
| `4 -> 4 -> 6 -> 4` | 3 | `4 -> 6 -> 4` | The position decides which node goes, and the value does not matter. |
| `3 -> 8` | 3 | `ValueError` | The list has no third node. |

## Constraints

- The source states one constraint, which is to use one pass.
- The source lists this as a 20-minute question.
- My size limit is $0 \le L \le 10^5$ for a list of $L$ nodes.
- My target is $O(L)$ time and $O(1)$ extra memory.

## Variants

The source gives no variants. These two are mine. The second one follows a remark in the source that the same preparation helps with other deletion questions on linked lists.

1. **Find without removing:** Write `nth_from_end(head, n)`, which returns node number `n` from the tail and leaves the list as it was.
2. **Remove by value:** Write `remove_all_with_value(head, value)`, which takes out every node whose value equals `value` and returns the head of the list that remains.

| Call | Result |
|---|---|
| `nth_from_end` on `3 -> 8 -> 5 -> 1` with `n = 3` | the node that holds 8 |
| `remove_all_with_value` on `6 -> 6 -> 2 -> 6` with value 6 | `2` |
| `remove_all_with_value` on `6 -> 6` with value 6 | empty list (`None`) |

## Follow-ups

The source lists no follow-ups, but its notes advise you to say aloud what stays true while your loop runs. The first question below comes from that advice. The others are mine.

1. What is true before, during and after your loop, and why does it make the answer correct?
2. Is your method really one pass? How does it compare with counting the nodes first?
3. How do you handle an `n` that is larger than the list?
4. What if you may follow each link only once, for example because the nodes arrive as a stream?
5. What changes if the list is doubly linked and you hold a reference to the tail?
6. What else must the code do in C++?

## Assumptions

- **Counting:** `n` counts from 1 at the tail.
- **One pass:** Once the code has reached the end of the list, it does not walk the list again. It may still read a constant number of links at the end.
- **Invalid `n`:** `n < 1` and `n > L` raise `ValueError`, and the list stays unchanged. An empty list raises `ValueError` for every `n`, because it has no node to remove.
- **In place:** The remaining nodes are the original node objects in their original order. The code does not copy values between nodes.
- **Removed node:** The result does not contain it. The value of its own `next` link afterwards is not specified.
- **Values:** They may repeat. `remove_all_with_value` compares with `==`, and an empty list gives `None`.
- **Shape:** The list has no cycle. The functions do not check this.
