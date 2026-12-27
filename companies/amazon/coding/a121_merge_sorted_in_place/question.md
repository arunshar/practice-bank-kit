# a121: Merge two sorted arrays in place

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** not stated, with a listed time of 25 minutes | **Reported:** month untagged | **Mentions:** 1 | **Difficulty:** easy

**Source:** a reported Amazon interview (month untagged). Only a short summary was available. It gives the task, the rule against an extra array, an expected technique and the two follow-up themes. The technique is named only in `solution.md`, so that this page does not give it away. The interface, the examples and the limits below are mine and follow the standard form of the problem.

## Problem

You have two arrays, and each one is sorted in ascending order. Merge them so that the first array ends up holding every value from both, still in ascending order. You may not build another array to do it.

The first array has room for the result. Its real values fill the first `first_count` slots, and the slots after them are spare. The content of a spare slot means nothing.

Write `merge_in_place(first, first_count, second)`. It changes `first` and returns nothing.

## Examples

The source shows no examples, so all of these are mine. An underscore marks a spare slot.

| `first` | `first_count` | `second` | `first` after the call |
|---|---|---|---|
| `[1, 4, 7, _, _, _]` | 3 | `[2, 4, 9]` | `[1, 2, 4, 4, 7, 9]` |
| `[5, 6, _, _]` | 2 | `[1, 2]` | `[1, 2, 5, 6]` |
| `[_]` | 0 | `[5]` | `[5]` |
| `[3]` | 1 | `[]` | `[3]` |

## Constraints

- The source gives no size limits. Assume up to $10^5$ values in each array.
- The source forbids an auxiliary array. A fixed number of extra variables is fine.
- Either array may have no values, and values may repeat.

## Variants

The source lists no separate variants. Its two follow-ups are written here as functions so that you can code and test them.

1. **Any direction:** `merge_in_place_directed(first, first_count, second, first_descending, second_descending, output_descending)` takes one flag for each input and one for the result. Example (mine): `first = [9, 5, 1, _, _]` is descending, `second = [2, 6]` is ascending, and the output is descending. The result is `[9, 6, 5, 2, 1]`.
2. **Unsorted inputs:** `merge_unsorted_in_place(first, first_count, second)` accepts inputs in any order and still leaves `first` ascending. Example (mine): `first = [7, 1, _, _]` and `second = [5, 0]` give `[0, 1, 5, 7]`.
3. **Order check:** `is_ascending(values, count)` tells whether the first `count` items never decrease. This helper is mine.

## Follow-ups

From the source:

1. How does your answer change when the direction of the inputs changes?
2. What happens when the inputs are unsorted?

These extra ones are mine:

3. What if the first array has no spare room, and the result must be split across both arrays?
4. What if one array is far longer than the other?

## Assumptions

- **Spare room:** `first` has at least `first_count + len(second)` slots. The summary does not say this, so confirm it first.
- **Extra room:** Slots beyond that total keep their content.
- **Ties:** Equal values are all kept. The ones from `first` come before the ones from `second`. In `merge_in_place`, equal values from the same array also keep their order. The directed version makes no promise about that last point, and the unsorted version makes no promise about ties at all.
- **Zero length:** `first_count = 0` and an empty `second` are both valid. If both hold, nothing changes.
- **Bad arguments:** A negative `first_count`, too little room, or the same list passed twice raises `ValueError` before anything changes.
- **Second array:** `second` does not change.
- **Unchecked order:** `merge_in_place` trusts that its inputs are sorted. If they are not, it still keeps every value, but the result may be unsorted.
- **Values:** Any two values can be compared with each other. NaN is excluded because it has no place in an order.
