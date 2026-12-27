# b013: Reverse a linked list in groups of k, with tail variants

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** SWE and MLE, and RS in one variant. **Level:** untagged. **Round:** phone screen and onsite coding (60 min). **Reported month:** Aug 2026. **Mentions:** 7. **Difficulty:** hard.

**Source:** a reported ByteDance interview (Aug 2026). The full question page was available, but it is short and has only one example, which belongs to a variant. A second listing had only a short summary, and its end was cut off.

## Problem

You receive the head of a singly linked list and an integer `k`. Split the list into groups of `k` nodes, counted from the head. Reverse the nodes inside each full group, and keep the groups in their original order. Return the head of the new list.

The last group can have fewer than `k` nodes. In the base problem, that short group stays unchanged. Some reported interviews use a different rule, so ask the interviewer before you write code.

Implement `reverse_k_group(head, k)`. The source calls this function `reverseKGroup`. Each `ListNode` has the fields `val` and `next`. Change the links between the nodes, and do not copy the values into another list.

## Examples

The source gives no example for the base problem. I wrote these:

| List | k | Output | Reason |
|---|---|---|---|
| 1, 2, 3, 4, 5, 6 | 3 | 3, 2, 1, 6, 5, 4 | Both groups are full. |
| 1, 2, 3, 4, 5 | 2 | 2, 1, 4, 3, 5 | The node 5 is a short last group, so it stays. |
| 1, 2, 3, 4, 5 | 3 | 3, 2, 1, 4, 5 | The short group 4, 5 keeps its order. |
| 1, 2, 3 | 3 | 3, 2, 1 | The whole list is one full group. |

## Constraints

- The source gives no limits on the list length, on the values or on `k`.
- Interviewers often forbid an extra list, so aim for O(1) extra space.

## Variants

1. **Short tail reversed too (from the source):** Reverse the last group even when it has fewer than `k` nodes. Implement `reverse_k_group_with_tail(head, k)`. My example is 1, 2, 3, 4, 5 with `k = 3`, which gives 3, 2, 1, 5, 4.
2. **Two steps (from the source):** Reverse a whole list first with `reverse_list(head)`. Then extend that code to groups in the same round. In one recent phone screen, debugging used up the time that was left for a third follow-up.
3. **Own scaffolding (from the source):** The Lark or HackerRank editor gives no list helper. Write the `ListNode` class, `from_list(values)`, `to_list(head)` and at least one test yourself.
4. **Group order reversed (from the source):** An MLE/RS phone screen inverted the task. The groups appear in reverse order, and the nodes inside each group keep their order. The source example is 1, 2, 3, 4, 5, 6 with `k = 3`, which gives 4, 5, 6, 1, 2, 3. Implement `reverse_group_order(head, k)`.
5. **Group order reversed, with the short group kept last (my addition):** The source does not say what happens to a short last group in variant 4. The option `keep_short_tail_last=True` covers the second reading. For 1, 2, 3, 4, 5 with `k = 2`, the default gives 5, 3, 4, 1, 2, and the option gives 3, 4, 1, 2, 5.

## Follow-ups

1. **k = 1 (from the source):** Explain why `k = 1` changes nothing.
2. **k larger than the list (from the source):** Say what should happen in this case. One recent version promised that `k` is at most the length, and the interviewer still asked about it.
3. **Recursion (from the source's cost note):** Compare the iterative version with a recursive one, and give the space cost of each.
4. **Groups counted from the end (my addition):** What changes if the short group must be the first one?

## Assumptions

1. **Tail rule:** A group with exactly `k` nodes is full. A group with 1 to `k - 1` nodes is short. The base problem leaves a short group unchanged, and variant 1 reverses it.
2. In variant 4, a short last group is a group like any other, so it moves to the front by default.
3. If `k` is larger than the length, the only group is short. The base problem and variant 4 return the list unchanged, and variant 1 reverses the whole list.
4. A `k` below 1 raises `ValueError`, even for an empty list. The source does not state this case.
5. An empty list gives `None`, and a single node comes back unchanged.
6. The functions relink the given nodes. They do not change any `val`, and they do not create a copy. The old `head` can therefore end up in the middle of the result.
7. Values can repeat, and they can be of any type, because the code never compares them.
8. The input list has no cycle. The reversal functions do not check this. The helper `to_list` raises `ValueError` when it finds a cycle, so that a wrong link cannot make a test run forever.
9. The third follow-up of the phone screen in variant 2 is not known, so I did not guess it.
