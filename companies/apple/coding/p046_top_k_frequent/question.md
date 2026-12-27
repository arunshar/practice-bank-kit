# p046: Top K frequent elements, then large data and streams

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, plus an AI Engineer screen on a Java backend team for Variant 1 | **Level:** untagged | **Round:** phone screen | **Difficulty:** medium | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). The source gives a full statement of the base problem and both main follow-ups. It covers the other variants in one or two sentences each, so I chose their exact interfaces.

## Problem

You receive a list of integers `nums` and an integer `k`. Find the `k` values that appear most often in the list, and return them in any order.

Write `top_k_frequent(nums, k)`.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine.

| # | nums | k | Result | Note |
|---|---|---|---|---|
| 1 | [1, 1, 1, 2, 2, 3] | 2 | [1, 2] | 1 appears three times and 2 appears twice. |
| 2 | [1] | 1 | [1] | The list has one value. |
| 3 | [-5, -5, 7] | 1 | [-5] | Values can be negative. |
| 4 | [4, 4, 9, 9] | 2 | [4, 9] | Equal counts are fine when both values are in the answer. |
| 5 | [4, 4, 9, 9] | 1 | [4] | This input breaks the uniqueness promise. Assumption 2 settles it. |

## Constraints

- 1 <= nums.length <= 10^5
- -10^4 <= nums[i] <= 10^4
- k is at least 1 and at most the number of distinct values in `nums`.
- The source promises that exactly one set of `k` values is correct.

## Variants

**Ranking rule for every variant:** A value with a higher count ranks first. When two counts are equal, the smaller value ranks first. Every variant returns its results in this order, and it returns everything it has when fewer than `k` distinct values exist. The source does not give this rule. I added it so that each result can be tested.

- **Second build:** Write `top_k_frequent_alternative(nums, k)`. It follows the same contract as the base function, but it must work in a different way. The source discusses two builds.
- **Variant 1, log lines:** You get a batch of log lines and return the `n` most frequent ones. The interviewer gives no test harness, so you write your own. Write `top_n_log_lines(lines, n)`, which returns `(line, count)` pairs. For the lines `b`, `a`, `b`, `c` and n = 2, the result is `[("b", 2), ("a", 1)]`. This example is mine.
- **Variant 2, sliding window:** Only the last `window` elements of a stream count. Write `SlidingTopK(k, window)` with `add(num)` and `top_k()`.
- **Variant 3, several servers:** Each server sees only its own part of the stream. Write `top_k_from_servers(server_values, k)`, which returns the exact answer for all parts together. `server_values` holds one list of integers per server.
- **Variant 4, no fixed k:** Return every value whose count is strictly above the median count. The median is taken over the distinct values. Write `values_above_median_frequency(nums)`.
- **Variant 5, frequency threshold:** Return every value that appears strictly more than n/k times, where n is the length of `nums`. Write `heavy_hitters(nums, k)`. The extra memory may grow with `k`, but not with the number of distinct values.
- **Variant 6, approximate answers:** Exact counts for every value no longer fit in memory. Write two classes.
  - `ApproximateCounter(error, failure_probability, seed)` has `add(value)` and `estimate(value)`. An estimate is never below the true count. For any one value, it exceeds the true count by more than `error` times the number of additions with probability at most `failure_probability`.
  - `ApproximateTopK(k, error, failure_probability, seed)` has `add(value)` and `top_k()`, which returns `(value, estimate)` pairs.

## Follow-ups

Questions 1 and 2 are the main follow-ups in the source. Questions 3 to 6 come from its discussion notes. Question 7 is mine.

1. What do you do when the data does not fit in memory? The coding form is `top_k_from_file(path, k, max_counters)`. The file holds one integer per line. The function may keep counts for at most `max_counters` different values at a time, plus the best `k` found so far.
2. What do you do when the numbers arrive as an endless stream and the current top `k` can be requested at any moment? The coding form is the class `TopKStream(k)` with `add(num)` and `top_k()`.
3. Which questions would you ask before you choose a design for very large data?
4. Would a random sample of the data be good enough?
5. Several servers each send only their own top `k`. Is a merge of those lists correct?
6. What changes when `k` is not known in advance?
7. What do you do when one value makes up most of the data?

## Assumptions

1. The base function and the second build may return the values in any order, as the source says.
2. If the uniqueness promise is broken, the smaller value wins a tie for the last place. Example 5 shows this rule.
3. `k`, `n`, `window` and `max_counters` must be integers of at least 1. Any other value raises `ValueError`, and so do `True` and `False`.
4. The base function and the second build also raise `ValueError` when `k` is larger than the number of distinct values. An empty list therefore raises it for every `k`.
5. The variants accept empty input and return an empty list.
6. Two log lines are equal when their text matches exactly, including case and inner spaces. One line ending (`\n` or `\r\n`) is removed first. Lines that are empty or hold only white space are skipped. Equal counts are ordered by the text of the line.
7. In the sliding window, element number i leaves when element number i + window arrives. A window that is not yet full counts everything seen so far.
8. With an even number of distinct values, the median count is the mean of the two middle counts. A count equal to the median is not returned.
9. A count of exactly n/k does not pass the threshold in Variant 5. With k = 1 the result is empty, because no value can appear more than n times.
10. In Variant 6, `error` and `failure_probability` lie strictly between 0 and 1. Values must lie strictly between -2^60 and 2^60. Anything else raises `ValueError`.
11. In the file, a line may have white space around the integer and an optional sign. Blank lines are skipped. Only the ten ASCII digits count as digits, and any other content raises `ValueError`. The lines `7`, `+7` and `007` are the same value.
12. File values may be larger than 64 bits. Python itself refuses to parse integers beyond 4300 digits by default, and that also raises `ValueError`.
