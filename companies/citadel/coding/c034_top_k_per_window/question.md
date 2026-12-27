# c034: Largest K elements of every window

**Metadata:** kind coding | topic two pointers and sliding window | roles SWE | level not stated | round GQS phone screen with a quant developer, 60 minutes, spoken only | reported Jun 2026 | mentions 1

**Source:** a reported Citadel interview (Jun 2026). This was the second of two problems in the round, and c033 holds the first one. The source gives the task and a discussion of possible designs. It shows no examples, no limits and no function names, so those parts were written for this bank.

## Problem

You get an array of numbers, a window size `W` and a count `K`. The window covers `W` neighbouring elements. It starts at the left end of the array and moves right one position at a time.

Report the `K` largest elements for every position of the window. The maximum alone is not enough.

Write `top_k_per_window(values, window, k)`. It returns one list per window position, from left to right. Each inner list holds the `K` largest elements of that window, largest first.

The reported round was a discussion, and the candidate wrote no code. Practice it in two steps. Explain your design and its cost aloud first, and then write the code.

## Examples

The source shows no examples. All of these were written for this bank.

| values | W | K | Result |
|---|---|---|---|
| `[5, 3, 8, 1, 6]` | 3 | 2 | `[[8, 5], [8, 3], [8, 6]]` |
| `[4, 9, 1, 9, 3, 7]` | 4 | 2 | `[[9, 9], [9, 9], [9, 7]]` |
| `[-2, -7, -1]` | 2 | 1 | `[[-2], [-1]]` |
| `[2, 1, 3]` | 3 | 3 | `[[3, 2, 1]]` |
| `[2, 1]` | 3 | 1 | `[]`, because no full window fits |

In the first row, the windows are `[5, 3, 8]`, `[3, 8, 1]` and `[8, 1, 6]`.

## Constraints

The source states no limits. These limits were chosen for this bank:

- The array has 0 to 200,000 numbers. They may be negative and they may repeat.
- `1 <= K <= W`, and `W` may be larger than the array.
- The input array must stay unchanged.
- Sorting every window from scratch should be your baseline, and you should beat it.

## Variants

The source asks for a comparison of designs and mentions the case of the maximum alone. Variants 1 and 2 turn that discussion into code. Variants 3 to 5 were added for this bank.

1. **Only the maximum:** Write `max_per_window(values, window)`, which returns one number per window. Look for a method that is simpler and faster than the general one.
2. **The store behind the window:** Write a class `ValueBag` that holds numbers with repeats. It has `insert(value)`, `erase(value)`, `largest(k)` and `len(bag)`. The call `erase` removes one copy only. The call `largest(k)` returns up to `k` elements, largest first, and it does not change the bag.
3. **Distinct values:** Write `top_k_distinct_per_window(values, window, k)`. Repeated values count once. A window with fewer than `K` different values returns all of them. For `[4, 9, 1, 9, 3, 7]` with `W = 4` and `K = 2`, the result is `[[9, 4], [9, 3], [9, 7]]`.
4. **Only the sum:** Write `top_k_sum_per_window(values, window, k)` for integers. It returns the sum of the `K` largest elements of each window. The time per step should not grow in proportion to `K`. For the same input as variant 3, the result is `[18, 18, 16]`.
5. **A second method:** Write `top_k_per_window_second_method(values, window, k)` with the same result as the base function. When `K` is small, its time per step should not grow with `W`.

## Follow-ups

The first five come from the discussion in the source. The last three were added for this bank.

1. Which operations must the store support, and which abstract data structure offers all of them?
2. A queue that keeps only candidates for the maximum solves the case `K = 1`. Does it still work for larger `K`?
3. What goes wrong if you keep the window in one heap?
4. Compare these options: a monotonic queue, a heap with lazy deletion, a sorted list, a balanced search tree and a split into two heaps.
5. Does the interviewer want code that can be implemented now, or an argument about what an interface can and cannot do?
6. What changes when the numbers arrive as a live stream?
7. What changes when the window covers the last `T` seconds instead of the last `W` elements?
8. Which option would you ship for a small window, such as `W = 50`?

## Assumptions

- **Window movement:** The source says only that the window slides. This bank moves it by one position, and it reports full windows only.
- **Output order:** The source does not state an order inside a window. This bank returns the largest element first.
- **Equal values:** Each copy counts as its own element in the base problem, so `[9, 9]` is a valid answer. Equal values are interchangeable, so it does not matter which copy is reported or erased. Variant 3 holds the other reading.
- **Window larger than the array:** The result is an empty list. The same is true for an empty array.
- **Bad arguments:** `W` and `K` must be integers of at least 1, and `K` must not exceed `W`. Other inputs raise `ValueError`, even when the array is empty. `True` and `False` do not count as integers here.
- **Not a number:** A NaN value has no place in an order, so it raises `ValueError`. Infinite values are allowed, except in variant 4.
- **Variant 4 input:** All values must be integers, so a running total stays exact. Other values raise `ValueError`.
- **`ValueBag` edge cases:** Erasing a missing value raises `ValueError` and leaves the bag unchanged. `largest(0)` returns an empty list, and a negative `k` raises `ValueError`. A `k` above the size returns everything.
