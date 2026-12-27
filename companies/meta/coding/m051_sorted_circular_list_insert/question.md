# m051: Insert into a sorted circular linked list

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE | level new grad | round onsite coding (first question of coding round 1) | reported Aug 2026 | mentions 1

**Source:** a reported Meta interview (Aug 2026). The report is from Aug 2026, and it describes a loop from Oct 2025. The candidate's own words give only one line, which says to insert an element into a circular linked list. The full statement comes from the problem summary attached to that report. A trend table lists the same question with a title and two keywords only.

## Problem

A singly linked list has no end, because its last node links back to its first. The list is sorted, which means that at least one starting node exists from which one trip around the list never goes down. The same value may appear several times.

You receive `head`, which is a reference to some node of this list, and an integer `insert_val`. `head` can be any node, so it may not hold the smallest value. When the list is empty, `head` is `None`.

Write `insert(head, insert_val)`. It adds one new node that holds `insert_val`, and the list must stay circular and sorted. Return any node of the resulting list. If the list was empty, the new node is the whole list and links to itself.

Each node is a `Node` with the fields `val` and `next`.

## Examples

A list is written as the values you read when you start at `head` and go around once.

The first two examples come from the source:

| `head` | `insert_val` | One valid result |
|---|---|---|
| `[3, 4, 1]` | 2 | `[3, 4, 1, 2]` |
| `[]` | 1 | `[1]`, a node that links to itself |

These examples are mine:

| `head` | `insert_val` | One valid result |
|---|---|---|
| `[3, 4, 1]` | 9 | `[3, 4, 9, 1]` |
| `[3, 4, 1]` | 0 | `[3, 4, 0, 1]` |
| `[5]` | 2 | `[5, 2]` |
| `[1, 2, 2, 3]` | 2 | `[1, 2, 2, 2, 3]` |
| `[3, 3, 3]` | 5 | `[3, 5, 3, 3]`, and several other places are also valid |

## Constraints

- The list has 0 to $10^4$ nodes.
- Node values and `insert_val` are integers from $-10^6$ to $10^6$.

## Variants

1. **The short wording (source):** The candidate's summary leaves out the word "sorted". Ask whether the list is sorted before you design anything.
2. **Return the smallest node (mine):** Write `insert_and_return_min(head, insert_val)`. It does the same insertion, and it returns the node from which one trip around the list reads the values in non-decreasing order.
3. **Delete a value (mine):** Write `delete_value(head, target)`. It removes exactly one node that holds `target` and returns any remaining node. It returns `None` when the list is empty afterward. When `target` is absent, the list does not change and the function returns `head`.

## Follow-ups

The source shows no formal follow-up question. It says that the interviewer supplied a test case that exposed a mistake in the candidate's first version, and that the candidate traced it and corrected the code. It also says that verification in these rounds means writing test cases and doing a dry run aloud.

These follow-ups are mine:

1. Which test cases would you trace by hand before you say that you are done?
2. How do you know that your loop stops on every valid list?
3. What happens if the input is broken? As a coding extension, write `is_sorted_circular(head)`, which returns whether the input is a valid list for this problem. It must return an answer even when the links end in `None` or when they loop without coming back to `head`.
4. What would you change if you had to insert many values?
5. What would you change if several threads insert at the same time?

## Assumptions

- **Ties:** When `insert_val` equals existing values, the new node may go before, between or after them. When every existing value is the same, every place in the list is valid.
- **New extreme:** A value above the maximum or below the minimum goes between the largest and the smallest node. A value equal to the maximum or the minimum may also go there.
- **Returned node:** The source accepts any node, so the tests accept any node of the result.
- **Existing nodes:** The function adds one new node. The old nodes keep their identity, their values and their order around the loop.
- **Bad values:** An `insert_val` or `target` that is not a plain integer raises `ValueError`, and the list stays unchanged. `True` and `False` do not count as integers here.
- **Range:** The value range is a promise from the caller, so the function does not check it.
- **Valid input:** `insert`, `insert_and_return_min` and `delete_value` trust that the list is circular and sorted. Only `is_sorted_circular` accepts broken input.
- **Empty list:** `is_sorted_circular(None)` returns `True`, because an empty list is a legal input.
- **Smallest node with equal values:** When every value is the same, `insert_and_return_min` may return any node.
