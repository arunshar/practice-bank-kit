# x023: Maximum of every k neighbors

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** Software Engineer, Commerce and Games. **Level:** L5. **Round:** phone screen coding round, part 2 of 3. **Difficulty:** untagged. **Reported month:** Feb 2026, for an interview held in the last quarter of 2025. **Mentions:** 1 full report.

**Source:** a reported Netflix interview (Feb 2026).

**Detail available:** Only a short summary was available. The report gives one sentence about this part. It says that the problem was very similar to LeetCode 239. The statement below is the standard form of that problem in my own words, so the exact Netflix wording is not confirmed.

## Problem

You receive a list of integers `nums` and an integer `k`. Look at every block of exactly `k` neighboring elements. The first block starts at index 0, the next one starts at index 1, and the last block ends at the last element.

Find the largest value in each block. Return these values in a list, in order from the leftmost block to the rightmost one.

Write `max_of_every_k(nums, k)`. A list of length `n` gives `n - k + 1` values when `1 <= k <= n`. The function must stay fast when both `n` and `k` are large.

## Examples

The source shows no example. All of these examples are mine.

| # | `nums` | `k` | Result | Point |
|---|---|---|---|---|
| 1 | `[2, 6, -1, 0, 4, 3, 9, 5]` | `3` | `[6, 6, 4, 4, 9, 9]` | general case |
| 2 | `[4, 4, 2, 4, 1, 1]` | `2` | `[4, 4, 4, 4, 1]` | repeated values |
| 3 | `[-5, -2, -9]` | `1` | `[-5, -2, -9]` | block of one element |
| 4 | `[2, 8, 5]` | `3` | `[8]` | block as long as the list |
| 5 | `[9, 7, 5, 3]` | `2` | `[9, 7, 5]` | falling values |

## Constraints

- The source gives no limits.
- For practice, assume `1 <= n <= 100000`, `1 <= k <= n`, and values between `-10000` and `10000`. These limits are my choice.
- Values can be negative, and they can repeat.

## Variants

The source reports no variant. It says "very similar", so the story or the output may differ from the standard problem. I added these four variants for practice.

1. **Minimum:** Return the smallest value of each block, with `min_of_every_k(nums, k)`.
2. **Positions:** Return the index in `nums` of each block's maximum, with `max_positions_of_every_k(nums, k)`. When the maximum occurs more than once in a block, return its smallest index.
3. **Stream:** Values arrive one at a time, and the full list is never available. Write a class `LastKMax(k)` with a method `push(value)`. It returns the maximum of the last `k` values, or `None` while fewer than `k` values have arrived. The object may store at most `k` of the values.
4. **Lists only:** Solve the base problem with only lists and plain variables, and import nothing. Write `max_of_every_k_lists_only(nums, k)`. It must stay fast when `k` is large.

The bank also has `max_of_every_k_direct(nums, k)`, which is the shortest obvious version and may be slow.

## Follow-ups

The report names no follow-up for this part. The same round went on to a third part, which is x010 (no_shared_letters). These five follow-ups are mine:

1. Would a heap work, and what would it cost?
2. What changes when a block covers the last `T` seconds and holds a changing number of elements?
3. The list is too large for one machine. How do you split the work?
4. The queries are now arbitrary ranges with different lengths. What do you use?
5. The input is a matrix, and the block is a rectangle of `r` rows and `c` columns. How do you extend the solution?

## Assumptions

The source leaves every point below open.

- **Same task as the standard problem:** I treat "very similar" as the same input and the same output. Ask the interviewer to confirm the output with a small example.
- **Empty list:** The result is `[]` for every `k >= 1`.
- **Block size below 1:** A zero or negative `k` raises `ValueError`, even when the list is empty. The constructor of `LastKMax` follows the same rule.
- **Block larger than the list:** `k > len(nums)` raises `ValueError` when the list is not empty, because it is more likely a caller mistake than a real request. The stream has no such check, and it returns `None` until `k` values have arrived.
- **Ties:** Equal values are allowed. The base problem returns values, so it does not matter which equal element supplies the maximum. The positions variant returns the smallest index inside the block.
- **Partial blocks:** Only full blocks produce output.
- **Input safety:** The functions do not change `nums`.
- **Value type:** The values are integers, so floating-point values such as NaN are out of scope.
- **Interview date:** The report was posted in Feb 2026 and describes an interview at the end of 2025.
- **Part 1 of the round:** The candidate did not remember it and called it very simple, so this bank entry cannot describe it.
