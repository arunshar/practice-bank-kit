# b084: Count subarrays that sum to k

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** untagged. **Round:** untagged. **Reported month:** not shown. **Mentions:** 1. **Difficulty:** medium.

**Source:** a reported ByteDance interview (month not shown). Only a short summary of the question was available. The source says that the signature, the limits and the examples are not known, and it tags the question with prefix sum and hash map. The same title also appears in its list of coding problems. The details below follow the standard form of this problem.

## Problem

You receive a list of integers `nums` and an integer `k`. A subarray is a run of neighboring elements, and it has at least one element.

Return the number of subarrays whose elements add up to exactly `k`. Two subarrays at different positions count separately, even when they hold the same values.

## Examples

The source gives no example. The first row is a common example of the standard problem, and I wrote the others:

| `nums` | `k` | Output | Reason |
|---|---|---|---|
| `[1,2,3]` | 3 | 2 | The subarrays are `[1,2]` and `[3]`. |
| `[2,-1,3,1,-2,2]` | 4 | 3 | The subarrays are `[2,-1,3]`, `[3,1]` and `[3,1,-2,2]`. |
| `[0,0,0]` | 0 | 6 | Every one of the 6 subarrays sums to 0. |
| `[4,-1]` | 3 | 1 | The whole list sums to 3. |
| `[-1,-1,-1]` | -2 | 2 | The target can be negative. |
| `[5]` | 5 | 1 | One element is enough. |
| `[5]` | 0 | 0 | The empty subarray does not count. |
| `[]` | 0 | 0 | An empty list has no subarray. |

## Constraints

- The source gives no limit on the length of the list or on its values.
- The source does not say whether values can be negative. This entry allows negative values and zeros, as the standard form does.

## Variants

The source shows no variant. I added all of these:

1. **No negative values:** Every value is zero or more. Count the subarrays in O(n) time with O(1) extra space.
2. **List the subarrays:** Return the start and end index of every subarray whose sum is `k`.
3. **Longest subarray:** Return the length of the longest subarray whose sum is `k`, or 0 when none exists.
4. **Divisible sums:** Count the subarrays whose sum is a multiple of a given positive integer.
5. **Matrix form:** Count the rectangles of cells in a matrix whose sum is `k`.

## Follow-ups

The source shows no follow-up. I added all of these:

1. Why does a sliding window fail on the base problem?
2. The values arrive as a stream. How do you report the count after each value? Write the class `SubarraySumCounter(k)`. Its method `add(value)` returns how many subarrays that end at the new value sum to `k`, and its attribute `total` holds the count so far.
3. Can you avoid the hash map, or give a worst-case time guarantee? Write `count_subarrays_sorted(nums, k)`, which returns the same count.
4. How do you answer many different values of `k` on the same list?
5. The list does not fit on one machine. How do you split the work?
6. What can go wrong with integer types in C++ or Java?

## Assumptions

1. Values and `k` are integers of any sign. A float or a string raises `TypeError`, because the method compares sums for exact equality.
2. **Zero-length rule:** The empty subarray never counts, so `k = 0` on `[1,2]` gives 0.
3. **Tie rule:** Subarrays count by position. Equal values at two positions give two subarrays, and overlapping subarrays all count.
4. An empty list returns 0, and an empty matrix or a matrix with empty rows also returns 0.
5. No function changes its input.
6. The variant without negative values raises `ValueError` when it finds a negative value. A negative `k` is allowed there and gives 0.
7. The listing variant returns 0-based pairs with both ends included. It orders them by end and then by start.
8. The divisor must be at least 1, and otherwise the function raises `ValueError`. A sum of 0 is a multiple of every divisor.
9. Matrix rows of different lengths raise `ValueError`.
