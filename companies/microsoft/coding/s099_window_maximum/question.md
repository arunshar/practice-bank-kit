# s099: Maximum of every window of size k

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer or untagged | **Level:** not given | **Round:** not given | **Reported month:** not given | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Microsoft interview (month not given). Only the title "Sliding window maximum" was available. The source shows no statement, example, limit, variant or follow-up. The statement below is the standard form of the well-known public problem (LeetCode 239) in my own words. The answer is reused from the ByteDance bank (b009).

## Problem

You receive an integer array `nums` and an integer `k`. Picture a frame that covers exactly `k` neighboring elements. The frame begins over the first `k` elements and then moves right one element at a time, until it covers the last `k` elements.

For each position of the frame, find the largest value that it covers. Return these values in a list, in order from the leftmost position to the rightmost one.

Write `max_sliding_window(nums, k)`. An array of length `n` gives `n - k + 1` values when `1 <= k <= n`.

## Examples

The Microsoft source shows no examples. Example 1 comes from the ByteDance report of the same problem. Examples 2 to 5 were written for the banks.

| # | `nums` | `k` | Result | Origin |
|---|---|---|---|---|
| 1 | `[1, 3, -1, -3, 5, 3, 6, 7]` | `3` | `[3, 3, 5, 5, 6, 7]` | ByteDance report |
| 2 | `[4, 4, 2, 4, 1, 1]` | `2` | `[4, 4, 4, 4, 1]` | mine |
| 3 | `[-5, -2, -9]` | `1` | `[-5, -2, -9]` | mine |
| 4 | `[2, 8, 5]` | `3` | `[8]` | mine |
| 5 | `[9, 7, 5, 3]` | `2` | `[9, 7, 5]` | mine |

## Constraints

- The source gives no numeric limits.
- For practice, assume `1 <= n <= 100000`, `1 <= k <= n`, and values between `-10000` and `10000`. These limits are my choice.
- Values can be negative, and they can repeat.
- Rescanning every window is too slow at these limits when `k` is large.

## Variants

The source reports no variant. These three were added for practice.

1. **Minimum:** Return the smallest value in each window, with `min_sliding_window(nums, k)`.
2. **Streaming:** Values arrive one at a time and the full array is never available. After each arrival, report the maximum of the last `k` values, or `None` while fewer than `k` values have arrived. Write a class `SlidingWindowMax(k)` whose method `push(value)` returns that report. The object may store at most `k` of the values.
3. **Plain arrays only:** Solve the base problem in linear time with ordinary lists that you read and write by index. Any other container is off limits. The function is `max_sliding_window_arrays(nums, k)`.

The tests also call `max_sliding_window_brute(nums, k)`, which is the direct solution that you would write first.

## Follow-ups

The source reports no follow-up. These five are likely ones, and they were added for practice.

1. Which other data structure could solve the base problem, and what would it cost?
2. How does the solution change when the window covers the last `T` seconds and holds a changing number of elements?
3. The array is too large for one machine. How do you split the work?
4. The queries are now arbitrary ranges with different lengths. What do you use?
5. The input is a matrix, and the window is a rectangle of `r` rows and `c` columns. How do you extend the solution?

## Assumptions

The source leaves every point open, so each choice below is mine.

- **Task:** The title stands for the standard public problem, and the output holds values and no positions.
- **Empty array:** The result is `[]` for every `k >= 1`.
- **Window size below 1:** A zero or negative `k` raises `ValueError`, even when the array is empty.
- **Window larger than the array:** `k > len(nums)` raises `ValueError` when the array is not empty, because it is more likely a caller mistake than a real request.
- **Stream shorter than the window:** `push` returns `None` until `k` values have arrived. A stream has no known length, so a large `k` is not an error there.
- **Ties:** Equal values are allowed. It does not matter which equal element supplies the maximum.
- **Partial windows:** Only full windows produce output. No value is reported for a frame that hangs over either end.
- **Input safety:** The function does not change `nums`.
- **Value type:** The values are integers, so special floating-point values such as NaN are out of scope.
