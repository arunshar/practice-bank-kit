# b094: Quicksort

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: not stated | level: not stated | round: not stated | reported month: not shown | mentions: 1 | difficulty: not stated

**Source:** a reported ByteDance interview (month not shown). Only the title was available, and it says no more than "implement quicksort". Everything below that title is the standard form of the problem, written for this bank.

## Problem

You receive an array of numbers `nums`. Put the numbers in ascending order with quicksort, and write the partition step yourself. You may not call a library sort.

Write two entry points:

- `quicksort_in_place(nums)` reorders the given list and returns nothing.
- `quicksort(nums)` returns a new sorted list and leaves the input unchanged.

## Examples

The source shows no example. All five examples below were written for this bank.

| `nums` | Sorted result | Reason |
|---|---|---|
| `[9, 4, 7, 1, 8]` | `[1, 4, 7, 8, 9]` | This is a plain case with distinct values. |
| `[5, 2, 5, 5, 1, 2]` | `[1, 2, 2, 5, 5, 5]` | Repeated values all stay in the result. |
| `[-3, 0, -8, 2.5]` | `[-8, -3, 0, 2.5]` | Negative numbers and fractions follow the usual number order. |
| `[4, 4, 4, 4]` | `[4, 4, 4, 4]` | All values are equal, and this input is slow for some partition schemes. |
| `[]` | `[]` | An empty array is already sorted. |

## Constraints

- The source gives no limit on the array length or on the values.
- The source does not say whether the sort must work in place.
- The source does not name a pivot rule, a worst-case target or a stability requirement.
- For practice, aim for expected $O(n \log n)$ time and $O(\log n)$ extra memory on every input, including sorted input and input with many equal values.

## Variants

The source shows no variant. These variants were added for practice:

1. **Sort a range:** The signature is `quicksort_range(nums, lo, hi)`, and both ends are included. Only that part of the list may change.
2. **Two-way partition:** Write `quicksort_hoare(nums)`, which sorts in place with the Hoare partition. Two pointers move toward each other.
3. **Worst-case guarantee:** Write `introsort(nums)`, which sorts in place. Keep quicksort as the main method, but guarantee $O(n \log n)$ time on every input.
4. **Stable sort by key:** Write `quicksort_stable(records, key=None, reverse=False)`, which returns a new list. Sort records by a key, in either direction, so that records with equal keys keep their input order. Extra memory of $O(n)$ is allowed.

## Follow-ups

The source shows no follow-up. These were added as likely next questions:

1. How do you choose the pivot, and which input makes your choice slow?
2. What happens when many values are equal?
3. How deep can the recursion go, and how do you limit it?
4. Is your quicksort stable? Can it be made stable?
5. When would you choose merge sort or heap sort instead?
6. How do you change the code to find only the k-th smallest value?
7. How would you run quicksort on several cores?
8. How would you make it faster in practice?

## Assumptions

1. **In place or not:** The source does not say. The main routine sorts in place, and `quicksort` applies it to a copy.
2. **Order:** The result is ascending. Only variant 4 offers a descending order.
3. **Ties:** Equal values all stay in the output. The in-place versions may reorder equal items, and variant 4 keeps their input order in both directions.
4. **Pivot:** The default pivot is a random position in the current range. Every function except `introsort` also takes an optional last argument `choose_index`. This is another pivot rule, which receives `lo` and `hi` and returns an index. An index outside that range raises `ValueError`.
5. **Value type:** Values are integers or floats. The code needs only a consistent `<` and `>`. `0.0` and `-0.0` count as equal, so either one may come first.
6. **NaN:** A floating-point NaN has no place in the order, so it raises `ValueError` before anything moves. Variant 1 checks only the values inside the range.
7. **Range bounds:** In variant 1, `lo` and `hi` are integers with `0 <= lo`, `hi <= len(nums) - 1` and `lo <= hi + 1`. The case `lo == hi + 1` is the empty range and changes nothing. A range with `lo == hi` has one item and also changes nothing. Any other bounds and boolean bounds raise `ValueError`.
8. **Size:** The array fits in memory. The code uses an explicit list of pending ranges, so Python's recursion limit of 1000 does not matter.
