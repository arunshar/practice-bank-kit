# b009: Maximum of every fixed-size window

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged | **Round:** phone screen (90-minute slot, about 15 minutes of coding) | **Reported month:** Oct 2026 | **Mentions:** 2 | **Difficulty:** hard

This is a reported ByteDance interview (Oct 2026). The question was described in full there, but no numeric limits were given. It is the standard version of LeetCode 239.

## Problem

You receive an integer array `nums` and an integer `k`. Picture a frame that covers exactly `k` neighbouring elements. The frame begins over the first `k` elements and then moves right one element at a time, until it covers the last `k` elements.

For each position of the frame, find the largest value that it covers. Return these values in a list, in order from the leftmost position to the rightmost one.

Write `max_sliding_window(nums, k)`. An array of length `n` gives `n - k + 1` values when `1 <= k <= n`.

## Examples

Example 1 comes from the source. Examples 2 to 5 were written for this bank.

| # | `nums` | `k` | Result | Origin |
|---|---|---|---|---|
| 1 | `[1, 3, -1, -3, 5, 3, 6, 7]` | `3` | `[3, 3, 5, 5, 6, 7]` | source |
| 2 | `[4, 4, 2, 4, 1, 1]` | `2` | `[4, 4, 4, 4, 1]` | bank |
| 3 | `[-5, -2, -9]` | `1` | `[-5, -2, -9]` | bank |
| 4 | `[2, 8, 5]` | `3` | `[8]` | bank |
| 5 | `[9, 7, 5, 3]` | `2` | `[9, 7, 5]` | bank |

## Constraints

- The source gives no numeric limits.
- For practice, assume `1 <= n <= 100000`, `1 <= k <= n`, and values between `-10000` and `10000`. These limits are this bank's choice.
- Values can be negative, and they can repeat.

## Variants

The source reports no variant. These three were added for practice.

1. **Minimum:** Return the smallest value in each window, with `min_sliding_window(nums, k)`.
2. **Streaming:** Values arrive one at a time and the full array is never available. After each arrival, report the maximum of the last `k` values, or `None` while fewer than `k` values have arrived. Write a class `SlidingWindowMax(k)` whose method `push(value)` returns that report.
3. **Plain arrays only:** Solve the base problem in linear time without a deque, a heap or a balanced tree. The function is `max_sliding_window_blocks(nums, k)`.

## Follow-ups

The source reports no follow-up. These five are likely ones, and they were added for practice.

1. Why not use a heap, and what would it cost?
2. How does the solution change when the window covers the last `T` seconds and holds a changing number of elements?
3. The array is too large for one machine. How do you split the work?
4. The queries are now arbitrary ranges with different lengths. What do you use?
5. The input is a matrix, and the window is a rectangle of `r` rows and `c` columns. How do you extend the solution?

## Round context

The first round began with the candidate's resume and a question about applications of large language models. The shared coding part took about 15 minutes, which was enough to set up the structure of the solution. The source advises practising without an IDE. It also advises writing both the brute-force scan and the linear version, and being able to state the invariant of the candidate elements. The brute-force function in this bank is `max_sliding_window_brute(nums, k)`.

## Assumptions

The source leaves the first three points open.

- **Empty array:** The result is `[]` for every `k >= 1`.
- **Window size below 1:** A zero or negative `k` raises `ValueError`, even when the array is empty.
- **Window larger than the array:** `k > len(nums)` raises `ValueError` when the array is not empty, because it is more likely a caller mistake than a real request.
- **Ties:** Equal values are allowed. The output holds values and no positions, so it does not matter which equal element supplies the maximum.
- **Partial windows:** Only full windows produce output. No value is reported for a frame that hangs over either end.
- **Input safety:** The function does not change `nums`.
- **Value type:** The values are integers, so special floating-point values such as NaN are out of scope.
