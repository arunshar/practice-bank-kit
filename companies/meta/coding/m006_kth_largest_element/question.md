# m006: Kth largest element of an unsorted array

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | difficulty medium | roles SWE, MLE, Infra Eng | level E6 (named for one MLE variant only) | round phone screen and onsite coding | reported Oct 2026 and Nov 2026 | mentions 6

**Source:** a reported Meta interview (Oct 2026 and Nov 2026). The source gives a short summary with notes. It has no full statement, no examples and no function signature.

## Problem

You receive a list of integers in no particular order and an integer `k`. Return the value that would stand at position `k`, counting from 1, if the list were sorted from largest to smallest.

Write `kth_largest(nums, k)`. The caller's list must stay unchanged. Before you code, ask the interviewer whether any technique or library is off limits.

## Examples

The source shows no examples. All of these are mine.

| `nums` | `k` | Result | Reason |
|---|---|---|---|
| `[7, 2, 9, 4, 9, 1]` | 1 | 9 | It is the maximum. |
| `[7, 2, 9, 4, 9, 1]` | 2 | 9 | The second copy of 9 takes its own position. |
| `[7, 2, 9, 4, 9, 1]` | 3 | 7 | The order is 9, 9, 7, 4, 2, 1. |
| `[7, 2, 9, 4, 9, 1]` | 6 | 1 | The last position is the minimum. |
| `[-5, -1, -3]` | 3 | -5 | Negative values are allowed. |
| `[42]` | 1 | 42 | The list has one value. |
| `[]` | 1 | `ValueError` | An empty list has no valid position. |
| `[1, 2]` | 3 | `ValueError` | `k` is larger than the list. |

## Constraints

- The source gives no size limits. I use up to $10^5$ integers as a working size.
- The source says to guard against an empty list and against `k` larger than the list.
- The source budgets 20 to 25 minutes for this problem in a phone screen. A second problem, such as counting the subarrays that sum to a target, can share the same 40-minute slot.

## Variants

The first four variants come from the source. The function names and the exact contracts are mine.

1. **Heaps are banned:** One E6 MLE phone screen disallowed heaps from the start. Other interviewers added a similar restriction after the candidate offered a first answer. Write `kth_largest_in_place(nums, k)`, which may reorder `nums`. Afterward `nums` must hold the same values with the same counts.
2. **K-th smallest:** Write `kth_smallest(nums, k)`, which counts positions from the smallest value.
3. **Duplicates:** The source says only that some versions ask about duplicates. I read this as counting each different value once. Write `kth_largest_distinct(nums, k)`. For `[7, 2, 9, 4, 9, 1]` and `k = 2`, the result is 7.
4. **Stream:** Values arrive one at a time. Write the class `KthLargestStream(k, initial)` with a method `add(value)` that returns the k-th largest of everything seen so far. With `k = 3` and `initial = [5, 1]`, adding 4, 8, 2 and 10 returns 1, 4, 4 and 5.
5. **One read of the input (mine):** Write `kth_largest_one_pass(values, k)`, where `values` may be a generator that can be read only once.

## Follow-ups

These two come from the source:

1. How would you support online insertion of new values?
2. How do you choose the pivot, and how do the worst case and the expected case differ? As a coding extension of mine, write `kth_largest_guaranteed(nums, k)`, whose running time must not depend on luck or on the input order.

These two are mine:

3. When would you pick each of your solutions in production?
4. What changes when the data is spread over many machines?

## Assumptions

- **Duplicates:** Equal values take separate positions in every function except `kth_largest_distinct`.
- **Range of k:** `k` counts from 1. A `k` that is zero, negative, larger than the number of values, or not a plain integer raises `ValueError`. `True` and `False` do not count as integers here.
- **Empty input:** Every `k` is out of range for an empty input, so the function raises `ValueError`.
- **Distinct version:** `k` larger than the number of different values raises `ValueError`.
- **Input list:** Only `kth_largest_in_place` may reorder the caller's list. When it raises `ValueError`, the list stays as it was.
- **Short stream:** `add` returns `None` until at least `k` values have been seen, counting the initial ones. `initial` may be empty, and the class does not change it.
- **Values:** The values are integers that fit in memory. NaN and mixed types are out of scope.
