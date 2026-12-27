# m044: Subarray whose sum is a multiple of k

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium (my rating, because no difficulty tag is visible) | roles SWE | level E5 | round phone screen, second problem | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only a one-sentence summary was available. It names the task, the minimum length of 2, and the public problem it matches (LeetCode 523). It has no examples, signature, limits, variants or follow-ups.

## Problem

You receive a list of integers `nums` and a positive integer `k`. A subarray is a run of neighboring elements. Decide whether some subarray with at least two elements has a sum that is a multiple of `k`.

A sum is a multiple of `k` when it equals `k` times some integer. That integer may be 0, so a sum of 0 qualifies for every `k`.

Write `has_multiple_subarray(nums, k)`, which returns `True` or `False`.

## Examples

The source shows no examples. All of these are mine.

| `nums` | `k` | Result | Reason |
|---|---|---|---|
| `[5, 3, 4, 1]` | 7 | `True` | `[3, 4]` adds up to 7. |
| `[2, 3, 5]` | 10 | `True` | Only the whole list works. |
| `[7, 3]` | 7 | `False` | The single 7 is too short, and the whole list adds up to 10. |
| `[3, 0]` | 3 | `True` | The whole list has two elements and adds up to 3. |
| `[0, 0]` | 5 | `True` | The sum 0 is a multiple of 5. |
| `[1, 0]` | 2 | `False` | The only long enough subarray adds up to 1. |
| `[4, -4]` | 9 | `True` | The sum is 0. |
| `[6]` | 3 | `False` | One element is too short. |
| `[]` | 3 | `False` | There is no subarray. |

## Constraints

- The source gives no size limits. I use up to $10^5$ integers as a working size, and `k` may be larger than the list length.
- The source lists a 20-minute slot, so plan to explain, code and trace the solution in that time.

## Variants

The source gives no variants. These three are mine.

1. **Return the subarray:** The source summary says "find", so an interviewer may want the positions. Write `find_multiple_subarray(nums, k)`, which returns `(start, end)` so that `nums[start:end]` is the subarray, or `None`. Among all answers, return the one with the smallest `end`, and break ties by the smallest `start`. For `[1, 2, 2, 1, 5]` and `k = 6`, the result is `(0, 4)`.
2. **Any minimum length:** Write `has_multiple_subarray_of_length(nums, k, min_length)`, where the subarray needs at least `min_length` elements. For the same list and `k = 6`, the result is `True` for `min_length = 4` and `False` for `min_length = 5`.
3. **Shortest subarray:** Write `shortest_multiple_subarray(nums, k)`, which returns the length of the shortest qualifying subarray of length at least 2, or 0 when there is none. For the same list and `k = 6`, the result is 2, from `[1, 5]`.

## Follow-ups

The source gives no follow-ups. These six are mine.

1. What changes if `k` may be 0 or negative?
2. What can go wrong with negative values or large sums in C++ or Java?
3. How long must the list be before the answer is certain to be `True`, whatever the values are?
4. What if the values arrive one at a time and the answer is needed after each one?
5. How would you count all qualifying subarrays?
6. Would a sliding window work if every value were nonnegative?

## Assumptions

- **Return type:** The base function returns a boolean. Variant 1 covers the reading that wants the subarray.
- **Length rule:** A subarray of exactly 2 elements is long enough. A single element never counts, even when it is 0 or a multiple of `k`.
- **Empty and short lists:** A list with fewer than 2 elements gives `False`, `None` or 0.
- **Zero sum:** A sum of 0 is a multiple of every `k`.
- **Sign of the values:** Values may be negative, zero or positive. A negative multiple such as -6 for `k = 3` counts.
- **Range of k:** `k` must be a plain integer of at least 1. Any other `k`, including `True`, raises `ValueError`. For `k = 1`, every list with at least 2 elements works.
- **Range of min_length:** `min_length` must be a plain integer of at least 1, or the function raises `ValueError`. A value above the list length gives `False`.
- **Input list:** No function changes the caller's list.
- **Values:** The values are Python integers. The functions do not check each value.
