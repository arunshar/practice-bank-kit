# u052: Maximum of every window of size k

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 60 minutes | **Reported month:** Jun 2026 (last asked 16 Jun 2026) | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Uber interview (Jun 2026). The source gave a short statement, a few notes and a list of edge cases to clarify. It showed no example data, no numeric limits and no function signature. It names the well-known problem Sliding Window Maximum (LeetCode 239). The base answer is reused from the ByteDance bank (b009), which holds the same question.

## Problem

You receive an integer array `nums` and an integer `k`. Picture a frame that covers exactly `k` neighbouring elements. The frame begins over the first `k` elements and then moves right one element at a time, until it covers the last `k` elements.

For each position of the frame, find the largest value that it covers. Return these values in a list, in order from the leftmost position to the rightmost one.

The interviewer expects something faster than scanning every window on its own.

Write `max_sliding_window(nums, k)`. An array of length `n` gives `n - k + 1` values when `1 <= k <= n`.

## Examples

All of these examples are this bank's, because the source gave none. Examples 2 to 5 cover the four edge cases that the source says to clarify: repeated maxima, negative values, `k = 1` and `k = n`.

| # | `nums` | `k` | Result | What it shows |
|---|---|---|---|---|
| 1 | `[1, 3, -1, -3, 5, 3, 6, 7]` | `3` | `[3, 3, 5, 5, 6, 7]` | a mixed array |
| 2 | `[4, 4, 2, 4, 1, 1]` | `2` | `[4, 4, 4, 4, 1]` | repeated maxima |
| 3 | `[-4, -3, -8, -9, -7]` | `2` | `[-3, -3, -8, -7]` | negative values |
| 4 | `[-5, -2, -9]` | `1` | `[-5, -2, -9]` | `k = 1` |
| 5 | `[2, 8, 5]` | `3` | `[8]` | `k = n` |
| 6 | `[9, 1, 2, 3]` | `3` | `[9, 3]` | the maximum leaves the window |

## Constraints

- The source gives no numeric limits. It asks only for better performance than scanning each window independently.
- For practice, assume `1 <= n <= 100000`, `1 <= k <= n`, and values between `-10000` and `10000`. These limits are this bank's choice.
- Values can be negative, and they can repeat.

## Variants

The source reports no variant. These four were added for practice.

1. **Minimum:** Return the smallest value in each window, with `min_sliding_window(nums, k)`.
2. **Streaming:** Values arrive one at a time and the full array is never available. After each arrival, report the maximum of the last `k` values, or `None` while fewer than `k` values have arrived. Write a class `SlidingWindowMax(k)` whose method `push(value)` returns that report. The memory must not grow with the length of the stream.
3. **Time window:** Each value arrives with a timestamp, and the window covers the last `duration` time units. Write a class `TimeWindowMax(duration)`. Its method `push(timestamp, value)` records an event and returns the maximum of the window that ends at that timestamp. Its method `current(now)` returns the maximum at time `now`, or `None` when the window is empty.
4. **Plain lists only:** Solve the base problem in linear time with ordinary lists and index access, and without any other container. The function is `max_sliding_window_plain(nums, k)`.

The brute-force function in this bank is `max_sliding_window_brute(nums, k)`.

## Follow-ups

The source reports no follow-up. These six are likely ones, and they were added for practice.

1. Why not use a heap, and what would it cost?
2. In the time-window variant, what happens when events arrive out of order?
3. The array is too large for one machine. How do you split the work?
4. The queries are now arbitrary ranges with different lengths. What do you use?
5. The input is a matrix, and the window is a rectangle of `r` rows and `c` columns. How do you extend the solution?
6. Which tests would you write for this function?

## Assumptions

The source leaves these points open, and each one has a stated choice here.

- **Window larger than the array:** `k > len(nums)` raises `ValueError` when the array is not empty, because it is more likely a caller mistake than a real request. Some interviewers prefer an empty list, so ask.
- **Window size below 1:** A zero or negative `k` raises `ValueError`, even when the array is empty.
- **Empty array:** The result is `[]` for every `k >= 1`.
- **Ties:** Equal values are allowed. The output holds values and no positions, so it does not matter which equal element supplies the maximum.
- **Partial windows:** Only full windows produce output. No value is reported for a frame that hangs over either end.
- **Input safety:** The functions do not change `nums`.
- **Value type:** The values are integers, so special floating-point values such as NaN are out of scope.
- **Time-window boundary:** The window at time `now` covers timestamps greater than `now - duration` and at most `now`. An event whose age is exactly `duration` has therefore left the window.
- **Time order:** Timestamps never decrease, and equal timestamps are allowed. A call to `current(now)` also moves the clock to `now`. A call with an earlier time than the clock raises `ValueError` and changes nothing.
- **Duration:** `duration` must be positive. Zero or a negative value raises `ValueError`.
- **The second problem in the round:** The source says that this question shared its round with another hard array problem, and it does not name that problem. This bank assumes an even split, so aim to finish this one in 25 minutes.
