# p133: Merge two sorted linked lists

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** easy | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement and labels the frequency as a single report. It shows no function name, no variant and no follow-up. The answer is reused from the citadel bank (c047).

## Problem

You receive `list1` and `list2`, the heads of two sorted linked lists. In each list the values never decrease from head to tail. Either list may be empty, and an empty list is `None`.

Combine them into a single sorted list and return its first node. The result must consist of the nodes that you received, so you change `next` links and create no new list nodes for the result. If both lists are empty, return `None`.

In this bank the signature is `merge_lists(list1, list2)`, and the node type is `ListNode(value, next=None)`.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine. An array shows the values of a linked list from its head.

| Example | `list1` | `list2` | Result |
|---|---|---|---|
| 1 | [1, 2, 4] | [1, 3, 4] | [1, 1, 2, 3, 4, 4] |
| 2 | [] | [] | [] |
| 3 | [] | [0] | [0] |
| 4 | [1, 3, 5] | [2, 3, 8, 9] | [1, 2, 3, 3, 5, 8, 9] |
| 5 | [7, 8] | [-2, -2, 4] | [-2, -2, 4, 7, 8] |

In example 1, the first 1 and the first 4 of the result are the nodes from `list1`. That follows from my tie rule below.

## Constraints

These limits come from the source.

- Each list has between 0 and 50 nodes.
- -100 <= value <= 100.
- Both lists are in non-decreasing order.

My practice goal is harder. Aim for time linear in the total number of nodes and for constant extra memory. The tests also use lists of 100,000 nodes.

## Variants

The source shows none. These four are mine, for practice.

1. **Keep the inputs intact:** `merge_lists_copy(list1, list2)` returns a merged list made of new nodes. Both input lists stay exactly as they were.
2. **Each value once:** `merge_lists_distinct(list1, list2)` reuses the original nodes, but every value appears exactly once in the result. For `[1, 1, 2]` and `[2, 3]`, the result is `[1, 2, 3]`.
3. **Plain arrays:** `merge_arrays(first, second)` takes two sorted Python lists, returns a new sorted one and leaves the inputs unchanged. For `[1, 4]` and `[2, 4, 6]`, the result is `[1, 2, 4, 4, 6]`.
4. **Array with spare room:** `merge_into(target, count, extra)` changes the Python list `target` and returns `None`. The first `count` entries of `target` are sorted, and the other `len(extra)` entries are free space with arbitrary content. Afterwards `target` holds all the real values in order. For `target = [2, 5, 0, 0]`, `count = 2` and `extra = [1, 5]`, `target` becomes `[1, 2, 5, 5]`.

## Follow-ups

The source shows none. These are mine, and they are common next questions for this problem.

1. Would you write this with recursion in production?
2. What changes if both lists are sorted in descending order?
3. How would you merge k lists?
4. One input has 10 values and the other has 10 million. Can you do better, for linked lists and for arrays?
5. How would you handle the case where the two lists share nodes?
6. What happens if another thread reads one of the lists during the merge?

## Assumptions

- **Ties:** When two values are equal, the ones from `list1` come before the ones from `list2`. Nodes from the same list keep their relative order. The source does not ask for this.
- **Ownership:** `merge_lists` and `merge_lists_distinct` take over both inputs. The caller must use only the returned head afterwards.
- **Empty input:** If one list is empty, `merge_lists` returns the head of the other list.
- **Bad order:** Every function raises `ValueError` when an input is not sorted. The inputs are unchanged in that case.
- **Shared nodes:** `merge_lists` and `merge_lists_distinct` raise `ValueError` when the two lists have a node in common, which includes passing the same nonempty list twice. The inputs are unchanged in that case. `merge_lists_copy` accepts shared nodes.
- **Cycles:** Each list ends in `None`. A list that loops back on itself is outside the contract, and the code does not detect it.
- **Distinct variant:** The node that survives for each value is the one that comes first under the tie rule. The `next` links of the dropped nodes are unspecified.
- **Spare room:** `merge_into` raises `ValueError` when `count` is negative or when `len(target)` differs from `count + len(extra)`. `target` is unchanged in that case. `extra` is a separate list and is never changed.
- **Limits:** The code does not reject input beyond the limits above.
