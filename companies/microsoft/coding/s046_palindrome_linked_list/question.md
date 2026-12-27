# s046: Palindrome linked list in O(1) space, then restore it

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** SWE. **Level:** untagged. **Round:** onsite coding. **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** medium.

**Source:** a reported Microsoft interview (Aug 2026). A question write-up and two listing entries were available. They give the task, the space limit, one follow-up and short practice advice. They give no example, no size limit and no function signature.

## Problem

You receive the head of a singly linked list. Decide whether the values read the same from front to back as from back to front. You may use only O(1) extra space, so you may not copy the values into another container.

This entry uses a `ListNode` with the fields `val` and `next`. Implement `is_palindrome(head)`, which returns `True` or `False`.

## Examples

The source gives no example. I wrote these:

| List | Output | Reason |
|---|---|---|
| 1, 2, 2, 1 | True | The length is even, and both pairs match. |
| 1, 2, 3, 2, 1 | True | The length is odd, and the middle value has no partner. |
| 1, 2 | False | The first and last values differ. |
| 1, 2, 3, 1 | False | The outer pair matches, but the inner pair does not. |
| 7 | True | A single value reads the same both ways. |
| empty | True | There is no pair that could differ. |

## Constraints

- Extra space must be O(1). This limit comes from the source.
- The source gives no limits on the length or on the values.
- Aim for O(n) time. The source does not state a time limit, so this target is mine.
- The code must handle a list of 100,000 nodes. This size is also mine.

## Variants

The source shows no variant. I added one:

1. **No writes at all (my addition):** Another thread may read the list during the call, so no link may change, even for a moment. Extra space must still be O(1), and the running time may be worse than O(n). Implement `is_palindrome_read_only(head)`.

## Follow-ups

**From the source:**

1. Return the same answer, but give the list back with its original structure, so that the caller never receives a changed input. Implement `is_palindrome_restoring(head)`.

**My additions:**

2. What happens to the list if comparing two values raises an exception?
3. Is the restoring version safe when other threads read the list?
4. Can you avoid all writes and still use O(n) time and O(1) space?
5. How would you test that the list really is restored?
6. What changes if the list is doubly linked?

## Assumptions

- **Empty list:** The answer is `True`. The source does not state this case.
- **Single node:** The answer is `True`, because no comparison is needed.
- **Middle value:** In a list of odd length, the middle value is not compared with anything.
- **Equality:** Two values match when `!=` between them is false. Values can have any type that supports this test.
- **Side effects of the base problem:** `is_palindrome` may leave the links changed. The source treats restoring as a follow-up, so the base problem makes no promise.
- **Meaning of restored:** Every node has the same `next` node as before the call, and the nodes are the same objects. This holds for both answers, and also when a comparison raises.
- **Cycle:** A list with a cycle has no last node, so all three functions raise `ValueError` before they change any link.
- **Threads:** No other thread uses the list during `is_palindrome` or `is_palindrome_restoring`.
