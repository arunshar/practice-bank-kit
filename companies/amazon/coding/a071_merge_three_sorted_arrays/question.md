# a071: Merge three sorted arrays without duplicates

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer | **Level:** not stated | **Round:** fifth and last round of a virtual onsite, with the hiring manager | **Reported month:** Aug 2026 | **Difficulty:** not tagged | **Mentions:** 1

**Source:** a reported Amazon interview (Aug 2026). The problem statement, one example and one follow-up were available. The hints and test cases were not available.

## Problem

You get three integer arrays `a`, `b` and `c`. Each one is already in non-decreasing order, so equal values may sit next to each other.

Return one array that holds every value found in any of the three. The result must be in increasing order, and each value must appear in it exactly once.

Write `merge_three_unique(a, b, c)`.

In the report, each round opened with 20 to 30 minutes of Leadership Principles questions. Plan about 20 minutes for the code and the follow-up.

## Examples

This example comes from the source.

| a | b | c | Output |
|---|---|---|---|
| `[1, 2, 2, 5]` | `[1, 3, 5]` | `[2, 4, 5]` | `[1, 2, 3, 4, 5]` |

These examples are mine. The candidate reported testing many duplicates and an empty array, but gave no data for those tests.

| a | b | c | Output |
|---|---|---|---|
| `[]` | `[]` | `[]` | `[]` |
| `[7, 7, 7]` | `[7]` | `[7, 7]` | `[7]` |
| `[]` | `[-3, 0]` | `[-3, -3, 8]` | `[-3, 0, 8]` |
| `[1, 2]` | `[3, 4]` | `[5, 6]` | `[1, 2, 3, 4, 5, 6]` |

## Constraints

- Each input is in non-decreasing order.
- Any input may be empty, and all three may be empty.
- Do not sort the combined values again.
- The source gives no limits on the lengths or on the values.

## Variants

1. **Sorted linked lists:** The question listing also holds a title about a variant of merging `k` sorted linked lists. Only the title was available, so the details here are my choice. You get the heads of `k` sorted linked lists. Join them into one sorted list and return its head. Write `merge_k_linked_lists(heads, unique=False)`. With `unique=False` every node is kept, and with `unique=True` each value is kept once.

## Follow-ups

1. **k arrays:** How would you handle `k` sorted arrays? This follow-up comes from the source. Write `merge_k_unique(arrays)`.
2. **Inputs too large for memory:** The sorted inputs are now streams, and you may not load them whole. This follow-up is mine. Write `iter_merge_unique(streams)`, which yields the merged values one at a time.

## Assumptions

- **Value type:** Values are Python integers of any size. They may be negative.
- **Equal values:** A value counts as a duplicate when it repeats inside one array or across arrays. One copy goes to the output.
- **Empty input:** Three empty arrays give an empty list. Zero arrays, or only empty arrays, also give an empty list in the `k` version.
- **Broken order:** An input that decreases at any point raises `ValueError`. Equal neighbors are allowed.
- **Input safety:** The array functions return a new list and never change their inputs.
- **Streams:** `iter_merge_unique` cannot see a drop before it reads that far, so some values may already have been yielded before the `ValueError`.
- **Linked lists:** An empty list is `None`. The function reuses the given nodes and changes their `next` links. The lists share no nodes and have no cycles.
- **Linked list ties:** When equal values come from different lists, the node from the earlier list comes first. With `unique=True`, that first node is the one kept.
- **Linked list order errors:** The order is checked before any link changes, so a `ValueError` leaves every list as it was.
