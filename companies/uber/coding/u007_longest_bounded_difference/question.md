# u007: Longest window whose spread stays within a limit

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE, MLE | **Level:** Senior in one report, untagged on the question page | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** May 2026 and Jul 2026 (last asked 17 Jul 2026) | **Mentions:** 2 | **Difficulty:** medium

This is a reported Uber interview (Jul 2026). The question was described in full there, with limits and examples. A second source gave no hint and no test cases. It is equivalent to LeetCode 1438.

## Problem

You receive an integer array `nums` and an integer `limit`. A window is a block of neighbouring elements, and it holds at least one element.

A window is valid when no two of its elements are more than `limit` apart. In other words, its largest value minus its smallest value is at most `limit`.

Return the length of the longest valid window. Write `longest_bounded_window(nums, limit)`.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 6 were written for this bank.

| # | `nums` | `limit` | Result | One longest window | Origin |
|---|---|---|---|---|---|
| 1 | `[8, 2, 4, 7]` | `4` | `2` | `[2, 4]` or `[4, 7]` | source |
| 2 | `[10, 1, 2, 4, 7, 2]` | `5` | `4` | `[2, 4, 7, 2]` | source |
| 3 | `[4, 2, 2, 2, 4, 4, 2, 2]` | `0` | `3` | `[2, 2, 2]` | source |
| 4 | `[6]` | `0` | `1` | `[6]` | bank |
| 5 | `[1, 5, 9]` | `4` | `2` | `[1, 5]` or `[5, 9]` | bank |
| 6 | `[3, 9, 4, 5]` | `100` | `4` | the whole array | bank |

## Constraints

- `1 <= len(nums) <= 100000`
- `1 <= nums[i] <= 1000000000`
- `0 <= limit <= 1000000000`

These limits come from the source. They are too large for a method that checks every window.

## Variants

The source reports variant 1 as a senior-level version. Variants 2 and 3 were added for practice.

1. **Length at every right end (source):** For each index `right`, find the length of the longest valid window that ends exactly at `right`. Return all of these lengths in an array, with `running_lengths(nums, limit)`. Example 2 gives `[1, 1, 2, 3, 3, 4]`, which was worked out for this bank.
2. **Report the window (bank):** Return the first and last index of the longest valid window, both inclusive. When several windows tie, return the leftmost one. The function is `longest_window_bounds(nums, limit)`.
3. **Streaming (bank):** Values arrive one at a time, and the full array is never available. Write a class `BoundedWindowStream(limit)` whose method `push(value)` returns the length of the longest valid window that ends at the new value. Its property `best` holds the longest length seen so far.

## Follow-ups

The first two follow-ups come from the source. The other four are likely ones, and they were added for practice.

1. How do you report the running length for each right end, and what does it cost?
2. Suppose you keep only the bookkeeping that finds the largest value of the window. Why is one such structure not enough?
3. Which slower approach would you still accept in an interview, and what would it cost?
4. How do you count all the valid windows?
5. What changes when the values arrive as an endless stream?
6. The input is now a matrix. How do you find the largest square whose largest and smallest values differ by at most `limit`?

One May 2026 onsite report says that the interviewer changed an earlier problem into a largest-square question (u060). That earlier problem may be this one, but the report does not confirm it.

## Assumptions

The source settles the main rule, and this bank chose the rest.

- **Touching the limit:** A spread exactly equal to `limit` is valid. The source states this rule.
- **Empty array:** The source rules it out. This bank returns `0` for the length, `[]` for the running lengths and `None` for the bounds.
- **Negative limit:** It raises `ValueError`, even when the array is empty, because then even a single element would fail.
- **Single element:** Its spread is `0`, so it is valid for every allowed `limit`.
- **Ties:** The length does not depend on which longest window you pick. Only variant 2 names a window, and it returns the leftmost one.
- **Value range:** The code also accepts zero and negative integers. It does not check the upper limits.
- **Stream before any value:** `best` is `0`.
- **Input safety:** The functions do not change `nums`.
- **Value type:** The values are integers, so floating-point values such as NaN are out of scope.
