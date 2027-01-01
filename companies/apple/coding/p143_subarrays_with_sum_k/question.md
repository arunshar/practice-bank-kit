# p143: Count the subarrays that add up to k

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen (45 minutes) | **Difficulty:** medium | **Reported:** Jan 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Jan 2026). The question page gives a full statement with three examples, and its summary names one follow-up about negative numbers. The answer is reused from the bytedance bank (b084) and adapted to this page.

## Problem

You receive a list of integers `nums` and an integer `k`. A subarray is a run of neighboring elements, and it has at least one element. The values can be negative or zero.

Return the number of subarrays whose elements add up to exactly `k`. Two subarrays at different positions count separately, even when they hold the same values.

Write `count_subarrays(nums, k) -> int`.

## Examples

Examples 1 to 3 come from the source. The others are mine.

| # | `nums` | `k` | Output | Reason |
|---|---|---|---|---|
| 1 | `[1,1,1]` | 2 | 2 | The first two and the last two elements each sum to 2. |
| 2 | `[1,2,3]` | 3 | 2 | The subarrays are `[1,2]` and `[3]`. |
| 3 | `[1,-1,0]` | 0 | 3 | The subarrays are `[1,-1]`, `[1,-1,0]` and `[0]`. |
| 4 | `[2,-1,3,1,-2,2]` | 4 | 3 | The subarrays are `[2,-1,3]`, `[3,1]` and `[3,1,-2,2]`. |
| 5 | `[0,0,0]` | 0 | 6 | Every one of the 6 subarrays sums to 0. |
| 6 | `[4,-1]` | 3 | 1 | The whole list sums to 3. |
| 7 | `[-1,-1,-1]` | -2 | 2 | The target can be negative. |
| 8 | `[5]` | 5 | 1 | One element is enough. |
| 9 | `[5]` | 0 | 0 | The empty subarray does not count. |
| 10 | `[]` | 0 | 0 | An empty list has no subarray. |

## Constraints

These come from the source.

- `1 <= len(nums) <= 2 * 10^4`.
- `-1000 <= nums[i] <= 1000`.
- `-10^7 <= k <= 10^7`.

## Variants

The source shows no variant. I added all of these:

1. **No negative values:** Every value is zero or more. Count the subarrays in O(n) time with O(1) extra space. Write `count_subarrays_nonnegative(nums, k)`.
2. **List the subarrays:** Return the start and end index of every subarray whose sum is `k`. Write `list_subarrays(nums, k)`.
3. **Longest subarray:** Return the length of the longest subarray whose sum is `k`, or 0 when none exists. Write `longest_subarray(nums, k)`.
4. **Divisible sums:** Count the subarrays whose sum is a multiple of a given positive integer. Write `count_divisible_subarrays(nums, divisor)`.
5. **Matrix form:** Count the rectangles of cells in a matrix whose sum is `k`. Write `count_submatrices(matrix, k)`.

## Follow-ups

Follow-up 1 comes from the source. I added the others:

1. A candidate suggests a sliding window. Does it still work when the list can hold negative numbers?
2. The values arrive as a stream. How do you report the count after each value? Write the class `SubarraySumCounter(k)`. Its method `add(value)` returns how many subarrays that end at the new value sum to `k`, and its attribute `total` holds the count so far.
3. Someone picks the input on purpose to make your code slow. Can you still guarantee O(n log n) time in the worst case? Write `count_subarrays_guaranteed(nums, k)`, which returns the same count.
4. How do you answer many different values of `k` on the same list?
5. The list does not fit on one machine. How do you split the work?
6. What can go wrong with integer types in C++ or Java?

## Assumptions

1. Values and `k` are integers of any sign. A float, a string or a boolean raises `TypeError`.
2. **Limits:** The code does not enforce the limits of the source.
3. **Zero-length rule:** The empty subarray never counts, so `k = 0` on `[1,2]` gives 0.
4. **Tie rule:** Subarrays count by position. Equal values at two positions give two subarrays, and overlapping subarrays all count.
5. The source has at least one element. For an empty list the code returns 0, and an empty matrix or a matrix with empty rows also gives 0.
6. No function changes its input.
7. The variant without negative values raises `ValueError` when it finds a negative value. A negative `k` is allowed there and gives 0.
8. The listing variant returns 0-based pairs with both ends included. It orders them by end and then by start.
9. The divisor must be at least 1, and otherwise the function raises `ValueError`. A sum of 0 is a multiple of every divisor.
10. Matrix rows of different lengths raise `ValueError`.
