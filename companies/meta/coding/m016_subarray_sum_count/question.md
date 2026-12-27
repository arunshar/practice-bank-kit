# m016: Count subarrays whose sum equals k

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE, MLE, Infra Eng | level not stated | round phone screen and onsite coding | reported Aug 2026 | mentions 3

**Source:** a reported Meta interview (Aug 2026). The source gives a short statement, three examples and preparation notes. It has no function signature and no size limits.

## Problem

You receive a list of integers `nums` and an integer `k`. The integers may be negative, zero or positive. A subarray is a run of one or more neighboring elements. Return how many subarrays add up to exactly `k`.

Write `count_subarrays_with_sum(nums, k)`. Two subarrays are different when they start or end at different positions, even if they hold the same values.

## Examples

The first three inputs come from the source. The remaining rows are mine.

| `nums` | `k` | Result | Reason |
|---|---|---|---|
| `[1, 1, 1]` | 2 | 2 | The first two and the last two elements work. |
| `[1, 2, 3]` | 3 | 2 | `[1, 2]` and `[3]` work. |
| `[3, 4, -7, 1, 2, -1]` | 0 | 2 | `[3, 4, -7]` and `[4, -7, 1, 2]` work. The source prints 4, which is wrong. |
| `[4, -1]` | 3 | 1 | Only the whole list works. |
| `[0, 0, 0]` | 0 | 6 | Every one of the six subarrays works. |
| `[5]` | 5 | 1 | The single element works. |
| `[]` | 0 | 0 | An empty list has no subarray to count. |

## Constraints

- The source gives no size limits. I use up to $10^5$ integers as a working size.
- The source says that values may be negative.
- The source lists a 40-minute slot. This question often comes second in a phone screen, after a heavier first problem such as a Kth largest question or another subarray question. The source suggests practicing until you can write the base function in under 5 minutes.

## Variants

The first two variants come from the source, which names them without details. The function names and exact contracts are mine.

1. **Longest subarray:** Write `longest_subarray_with_sum(nums, k)`, which returns the length of the longest subarray that adds up to `k`. It returns 0 when there is none. For `[1, -1, 5, -2, 3]` and `k = 3`, the result is 4 (my example).
2. **Divisible sums:** Write `count_subarrays_divisible_by(nums, k)`, which counts the subarrays whose sum is a multiple of `k`. For `[4, 5, 0, -2, -3, 1]` and `k = 5`, the result is 7 (my example).
3. **No negative values (mine):** Write `count_subarrays_with_sum_nonnegative(nums, k)`. It returns the same count as the base problem, but every value is zero or positive. Use only a fixed number of extra variables. For `[0, 3, 0]` and `k = 3`, the result is 4.

## Follow-ups

These two come from the source:

1. Which tests would you propose for this function?
2. Why does a sliding window fail when negative values are allowed?

These three are mine:

3. How would you return the subarrays themselves?
4. What changes if the values arrive one at a time and the count is needed after each one?
5. What could go wrong with number sizes in C++ or Java?

## Assumptions

- **Zero-length rule:** The empty subarray never counts, even when `k` is 0.
- **Overlaps and repeats:** Subarrays may overlap. They are counted by position.
- **Longest version:** Only the length is returned, so ties need no rule. The result 0 always means that no subarray works, because a real subarray has length 1 or more.
- **Divisible version:** `k` must be at least 1. A `k` of zero or below raises `ValueError`. A sum of 0 and a negative multiple of `k` both count as divisible.
- **Nonnegative version:** A negative value in `nums` raises `ValueError`. A negative `k` is allowed and gives 0.
- **Type of k:** A `k` that is not a plain integer raises `ValueError` in every function. `True` and `False` do not count as integers here.
- **Input list:** No function changes the caller's list.
- **Values:** The values are Python integers that fit in memory. Floats are out of scope because rounding breaks exact equality.
