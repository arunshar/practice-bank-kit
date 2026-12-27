# p030: Deep copy a linked list with random pointers

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, round 1 of a six-round onsite | **Difficulty:** medium | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026). The candidate's own report names the task and gives the follow-ups. A practice version of the same task adds the input format and the size limits. The label "practice rule" below marks what comes from that version.

## Problem

You get the head of a singly linked list. Each node holds an integer value and two links. The `next` link leads to the following node, or to null at the end. The `random` link leads to any node of the list, including the node itself, or to null.

Return the head of a deep copy of the list:

- Every node of the copy is a new node.
- The copy has the same values in the same order.
- If the random link of node `i` leads to node `j`, then the random link of copy `i` leads to copy `j`. A null link stays null.
- No link in the copy leads to an original node.
- The original list is exactly as it was when the function returns.

The practice version passes the list as text. It gives `n`, then the `n` values, then `n` random indices. An index is the position of the random target, and -1 means null. The output is the values of the copy and then its random indices.

Write these functions:

- `copy_list(head)` returns the head of the copy.
- `build_list(values, random_indices)` builds a list from the two arrays and returns its head.
- `describe_list(head)` returns the pair `(values, random_indices)`.
- `run_text(text, copier=copy_list)` handles the text format.

## Examples

The source shows no worked input and output, because it gave no test cases. All of these examples are mine. Each one is written as values and random indices, and the copy must describe itself with the same two arrays.

| Values | Random indices | What it covers |
|---|---|---|
| `[7, 13, 11, 10, 1]` | `[-1, 0, 4, 2, 0]` | It mixes a null link, backward links and a forward link. |
| `[1, 2]` | `[1, 1]` | Two nodes share a target, and one node targets itself. |
| `[3, 3, 3]` | `[-1, 0, -1]` | Equal values belong to different nodes. |
| `[5]` | `[0]` | The only node targets itself. |
| `[5]` | `[-1]` | The only node has a null random link. |
| `[]` | `[]` | The list is empty, so the copy is null. |

The first example in the text format:

```
Input:
5
7 13 11 10 1
-1 0 4 2 0

Output:
7 13 11 10 1
-1 0 4 2 0
```

## Constraints

- The number of nodes satisfies 0 <= n <= 1000 (practice rule).
- Each value is from -10^4 to 10^4 (practice rule).
- The original list must be unchanged when the function returns.

## Variants

1. **Small memory (source, asked right after the first solution):** Write `copy_list_small_memory(head)`. It may use only O(1) extra space, not counting the new nodes. The original list must be fully restored before the function returns.
2. **Read-only original (mine):** Write `copy_list_read_only(head)`. It has the same O(1) space limit, and it may never write to an original node, not even for a moment. It may be slower.
3. **Any shape (mine):** Write `copy_any_shape(head)`. The `next` links may form a cycle, and a random link may lead to a node that no `next` link reaches. Copy every node that is reachable from the head by either link.

## Follow-ups

1. **From the source:** Can you reduce the extra space to O(1)?
2. **From the source:** Explain once more how the original list gets back to its first state. Why does no link stay wrong?
3. **From the source:** The interviewer points at the last node. What is its `next` link when you finish?
4. **From the source's practice advice:** How would you test that the original list is unchanged?
5. **Mine:** What if other threads read the list while you copy it?
6. **Mine:** What if creating a node fails halfway through the small-memory version?

**Round context:** The interviewer began with the coding task and skipped introductions. The candidate felt that the round tested careful pointer work more than algorithms. A later commenter called the follow-up nasty.

## Assumptions

- **Identity:** Two nodes are the same only when they are the same object. Values may repeat.
- **Empty list:** The copy of `None` is `None`.
- **Limits:** The size and value limits are not enforced, and larger lists also work.
- **Random target:** In the base problem it is null or a node of the same list. `copy_list`, `copy_list_read_only` and `describe_list` raise `ValueError` when it is a node outside the list.
- **End of the list:** In the base problem the `next` links end at null. `copy_list` and `describe_list` raise `ValueError` on a cycle.
- **Unchecked input:** `copy_list_small_memory` checks neither of these two rules, and `copy_list_read_only` does not check for a cycle. The caller must keep the rules.
- **Temporary changes:** `copy_list_small_memory` may change the original during the call. The source asks only that it be restored, so assume that nobody else uses the list at that time.
- **Index base:** Random indices count from 0. The source does not state the base.
- **Array checks:** `build_list` raises `ValueError` when the lengths differ, when an entry is not an integer, or when an index is outside -1 to n - 1. `True` and `False` are not accepted.
- **Text input:** Numbers may be separated by any whitespace, so an empty list may be just `0`. Only ASCII digits with an optional minus sign are accepted. A wrong count of numbers raises `ValueError`.
- **Text output:** The result is one line of values and one line of indices, with no newline at the end. The source does not fix the line layout. Both lines are empty for `n = 0`.
