# l044: Move the nth node of a linked list to the front

- **Kind:** coding
- **Topic:** trees, tries and linked lists
- **Roles:** SWE
- **Level:** untagged in the report
- **Round:** Phone screen, one of two coding questions, dry run only with no code execution
- **Reported month:** Oct 2026
- **Difficulty:** easy (the candidate's word)
- **Mentions:** 1 report, which the Q4 2026 trends report also counts
- **Source:** a reported LinkedIn interview (Oct 2026)

## Problem

You receive the head of a singly linked list with at least one node, and an integer `n`. Take the node at position `n`, make it the first node of the list, and return the new head. All other nodes stay in the same order relative to each other.

You must change the links between the existing nodes. Moving values from node to node does not count as a solution.

Write `move_nth_to_front(head, n)`. Positions start at 1, so the head is at position 1.

```python
class ListNode:
    value: int
    next: Optional[ListNode]
```

**Text version:** Write `move_from_json(text)` for the practice format. The text is a JSON object with two keys. The key `values` holds the node values in list order, and the key `n` holds the position. Return the final list as the text of a JSON array.

## Examples

**Example 1 (from the source):**

```text
Input:  {"values": [1, 2, 3, 4, 5], "n": 3}
Output: [3, 1, 2, 4, 5]
```

**Example 2 (the rule is from the source, the numbers are mine):** When `n` is 1, the list does not change.

```text
Input:  {"values": [1, 2, 3], "n": 1}
Output: [1, 2, 3]
```

**Example 3 (mine, the last node moves):**

```text
Input:  {"values": [1, 2, 3, 4, 5], "n": 5}
Output: [5, 1, 2, 3, 4]
```

**Example 4 (mine, equal values):** The second 7 moves. The printed list looks the same as before, but the two nodes have traded places.

```text
Input:  {"values": [7, 7, 8], "n": 2}
Output: [7, 7, 8]
```

## Constraints

- The list has between 1 and 100000 nodes.
- $1 \le n \le$ the length of the list.
- Each value is between $-10^9$ and $10^9$, and values may repeat.

The candidate's report gives only one sentence: move the nth node of a linked list to the start. The source's practice version added the 1-based positions, the JSON format and these limits. The report does not confirm them.

## Variants

The source shows no variants. This one is mine, for practice.

1. **Count from the end:** Position 1 is now the last node. Write `move_nth_from_end_to_front(head, n)`. The length of the list is not given.

## Follow-ups

The report says that the interviewer asked about the structure of the code several times, and the candidate did not understand what was wanted. Follow-up 1 is my reading of that remark. The other follow-ups are mine.

1. **Code structure:** How would you split this function into parts, and why?
2. **Invalid position:** What should happen when `n` is 0, negative or larger than the list?
3. **Many moves:** You receive $q$ moves, one after the other, on a list of $m$ nodes. Can you do better than running the function $q$ times?
4. **Direct handle:** The caller already holds a reference to the node that should move. What changes?
5. **Concurrent callers:** Several threads read the list and move nodes at the same time. What can go wrong?

## Assumptions

The source leaves these points open. This entry makes the following choices, and the tests check them unless a point says otherwise.

1. **Position:** Positions start at 1.
2. **Invalid position:** A position below 1 or beyond the last node raises `ValueError`, and the list stays exactly as it was. The source assumes that `n` is valid.
3. **Type of `n`:** A value that is not an `int` raises `ValueError`. `True` and `False` are rejected too.
4. **Empty list:** `None` as the head has no valid position, so it raises `ValueError`.
5. **Position 1:** The function returns the same head, and no link changes.
6. **Same nodes:** The result uses the original node objects. No node is created, and no value is written.
7. **Equal values:** The position alone picks the node. Two nodes with the same value are still two different nodes.
8. **Old head:** After a move with `n` above 1, a caller that still holds the old head misses the new first node. Callers must use the returned head. The tests do not check this point.
9. **No cycle:** The input list ends with `None`. The code does not look for cycles, and the tests do not check this point.
10. **Text version:** Text that is not a JSON object with a non-empty integer array `values` and a valid integer `n` raises `ValueError`. Extra keys are ignored. The code does not enforce the upper limits on length and value.
