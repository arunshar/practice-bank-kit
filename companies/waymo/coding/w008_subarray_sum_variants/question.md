# w008: Subarray sum variants

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: L4 according to a commenter, not confirmed | round: phone screen, 45 minutes | reported month: May 2026 | mentions: 1 | difficulty: easy

**Source:** This is a reported Waymo interview (May 2026). The source gives a short summary of the input, the output and the variants. It has no full problem statement and no examples, so this page fills in the exact contract.

## Problem

You are given an array of integers `nums` and an integer target `k`. The values can be positive, zero or negative. A subarray is a run of one or more neighboring elements.

**Base task:** Return the number of subarrays whose sum is exactly `k`. Two subarrays are different when they start or end at different indices, even if they hold the same values.

The interviewer may ask for a different result on the same input, such as a yes or no answer, a position or a length. Write code that you can adapt quickly.

**Function to write:** `count_subarrays_with_sum(nums, k) -> int`

## Examples

The source shows no examples. All five examples below were written for this bank. Bounds are 0-based and include both ends.

**Example 1:** `nums = [3, 4, -7, 1, 3, 3, 1, -4]` and `k = 7`

| Question | Function | Answer |
|---|---|---|
| How many subarrays sum to 7? | `count_subarrays_with_sum` | `4`, at bounds (0, 1), (0, 5), (3, 5) and (4, 6) |
| Does one exist? | `has_subarray_with_sum` | `True` |
| Which one ends first? | `find_subarray_with_sum` | `(0, 1)` |
| How long is the longest? | `longest_subarray_with_sum` | `6` |
| Where is the longest? | `longest_subarray_bounds` | `(0, 5)` |

**Example 2:** `nums = [2, 4, 6]` and `k = 5`. No subarray matches. The count is `0`, the existence check is `False`, the longest length is `0`, and both functions that return bounds give `None`.

**Example 3:** `nums = [0, 0, 0]` and `k = 0`. All six subarrays match, so the count is `6` and the longest length is `3`.

**Example 4:** `nums = [2, -4, 5, 3]` and divisor `3`, for `count_subarrays_divisible_by`. The answer is `3`. The matching runs are `[2, -4, 5]` with sum 3, `[2, -4, 5, 3]` with sum 6, and `[3]`.

**Example 5:** `bits = [0, 0, 1, 0, 1, 1, 1]`, for `longest_balanced_subarray`. The answer is `6`, because the first six elements hold three 0s and three 1s.

## Constraints

The source gives no limits. This bank uses the following working limits.

- The array length is between 0 and 100,000.
- Each value and the target fit in a signed 64-bit integer.
- Aim for a solution that is clearly faster than checking every pair of endpoints.

## Variants

The first four variants come from the source. The fifth one follows from LeetCode 525, which the source names as part of the same family. The other two related problems are LeetCode 560 and 974.

1. **Existence:** `has_subarray_with_sum(nums, k)` returns whether at least one subarray sums to `k`.
2. **Position:** `find_subarray_with_sum(nums, k)` returns the bounds of one matching subarray, or `None`. The source says only that a variant may return an index.
3. **Longest:** `longest_subarray_with_sum(nums, k)` returns the greatest length of a matching subarray, or 0. `longest_subarray_bounds(nums, k)` returns where it is, or `None`.
4. **Divisible sums:** `count_subarrays_divisible_by(nums, k)` returns the number of subarrays whose sum is a multiple of `k`.
5. **Balanced bits:** `longest_balanced_subarray(bits)` returns the length of the longest subarray with equally many 0s and 1s, or 0.

## Follow-ups

The first two follow-ups come from the source. The other three were added for this bank.

1. The interviewer points at the line that sets your starting state and asks you to explain it. Which subarrays would you lose without it?
2. The interviewer changes the variant in the middle of the round. Which lines of your code change, and which stay the same?
3. Suppose that every value is zero or positive. Can you use less memory?
4. Suppose that the numbers arrive one at a time and never stop. What can you report after each number, and what does it cost in memory?
5. What could go wrong if you port the code to C++ or Java?

## Assumptions

- **Empty subarray:** It never counts. An empty array therefore gives 0, `False` or `None`, even when `k` is 0.
- **Base task:** The source lists several outputs and does not say which came first. This bank uses the count as the base task.
- **Bounds:** They are 0-based and include both ends.
- **Tie rule for `find_subarray_with_sum`:** Choose the smallest end. If several matches share that end, choose the smallest start.
- **Tie rule for `longest_subarray_bounds`:** Choose the smallest start among the subarrays with the greatest length.
- **No match:** Counts and lengths are 0, and bounds are `None`. A length of 0 is clear because every real match has at least one element.
- **Divisor:** `k` must be 1 or more in the divisible variant, and the function raises `ValueError` for any other value. A sum of 0 is divisible by every valid `k`.
- **Bits:** Every element must be 0 or 1, and the function raises `ValueError` for any other value.
- **Value type:** The values are integers. The sum functions do not check this. Floating-point values are out of scope, because rounding makes exact equality unreliable.
- **Input:** The functions do not change the input array.
- **Match between reports:** A full report from the same month describes a 45 minute phone screen in the same problem family, without its statement. It is probably the same interview, so the mention count stays at 1.
