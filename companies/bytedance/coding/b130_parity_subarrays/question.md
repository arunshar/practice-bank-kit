# b130: Count contiguous subarrays whose parity alternates

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE. **Level:** intern. **Round:** online assessment (4 problems, 70 minutes, hidden tests). **Reported month:** Mar 2026. **Mentions:** 2 (the listing counts two related discussions for the whole assessment). **Difficulty:** hard, which is a tag for the whole assessment. **Frequency:** low.

**Source:** a reported ByteDance interview (Mar 2026). The source gives a short statement of this problem as one of the four in the assessment. It says the set was reported for intern assessments in winter 2025 and spring 2026. It gives no signature, limits or examples. It budgets about 15 to 20 minutes for each of the four problems. It also lists an earlier set of four problems from December 2025, as bare titles only: counting triplets in a string, a minimum-jump task with jumps of at most 10, round-robin packaging across centers with capacities, and building a sawtooth sequence. It gives no rules for any of them.

## Problem

You get an array of integers `nums`. A contiguous subarray is **alternating** when every two neighbors inside it have different parity, so one is even and the other is odd. A subarray with a single element is alternating.

Write `count_alternating_subarrays(nums)`, which returns the number of alternating contiguous subarrays. Subarrays at different positions are counted separately, even when they hold the same values.

## Examples

The source shows no example. I wrote all of these.

| `nums` | Result | Reason |
|---|---|---|
| `[1, 2, 3, 4]` | `10` | All 10 contiguous subarrays qualify. |
| `[2, 4, 6]` | `3` | Only the single elements qualify. |
| `[1, 2, 2, 3, 4]` | `9` | No counted subarray holds both copies of 2. |
| `[5, 0, -7, 7, 8]` | `9` | The pair `-7, 7` has the same parity. |
| `[0]` | `1` | A single element counts. |
| `[]` | `0` | There is no subarray. |

## Constraints

The source shows no limits. I chose these for practice:

- `0 <= len(nums) <= 10^5`
- `-10^9 <= nums[i] <= 10^9`

## Variants

The source shows no variant. I wrote all of these for practice.

1. **Longest:** `longest_alternating_length(nums)` returns the length of the longest alternating contiguous subarray, or `0` for an empty array. For `[1, 2, 2, 3, 4]` it returns `3`.
2. **Minimum length:** `count_alternating_at_least(nums, k)` counts only the alternating subarrays of length `k` or more. For `[1, 2, 3, 4]` and `k = 3` it returns `3`.
3. **Online input:** The class `AlternatingCounter` receives one value at a time through `add(value)`. Each call returns the count for all values received so far. Adding `1`, `2`, `2` returns `1`, `3`, `4`.
4. **Many ranges:** `count_alternating_in_ranges(nums, queries)` gets pairs `(left, right)` of inclusive indices. For each pair it returns the count for `nums[left..right]`. For `[1, 2, 3, 3, 4]` and `[(0, 4), (1, 3)]` it returns `[9, 4]`.

## Follow-ups

The source shows no follow-up. I wrote all of these for practice.

1. How large can the answer be, and does it fit in a 32-bit signed integer?
2. What changes in C++ or Java when values can be negative?
3. The array arrives as a stream that is too large to store. What can you still compute?
4. There are $10^5$ range queries on one array of length $10^5$. How do you answer them?
5. The array is split into chunks on several machines. How do you combine the results?
6. How would you handle updates to single elements between counts?

## Assumptions

- **Signature:** The source gives none. The function takes a list of integers and returns one integer.
- **Single elements:** Every single element counts, which the source states.
- **Empty array:** The result is `0`. The source only lists empty input as a case to test.
- **Negative values and zero:** Parity is the usual one. `-3` is odd, and `0` and `-2` are even.
- **Equal neighbors:** Two equal values have the same parity, so no alternating subarray holds both as neighbors.
- **Value types:** A value that is not an `int` raises `ValueError`. This includes `bool`, `float` and `str`.
- **Input:** The functions do not change `nums`.
- **Minimum length:** `k` must be an `int` of at least 1, else `ValueError`. A `k` above the array length returns `0`.
- **Ranges:** Both ends are inclusive, and `0 <= left <= right < len(nums)` must hold. Any other query raises `ValueError`, so an empty array accepts no query.
