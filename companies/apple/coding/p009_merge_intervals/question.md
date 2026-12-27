# p009: Merge overlapping intervals

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, including frontend | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Jul 2026, Jun 2026 | **Mentions:** 2 | **Difficulty:** medium | **Reported frequency:** a single report for the question page, and low for the frontend screen

**Source:** a reported Apple interview (Jul 2026). The source gives the full question for this problem. The Jun 2026 report is a frontend phone screen that names this task as a possible warm-up and gives no further details of it.

## Problem

You are given a list `intervals`. Each entry `[start, end]` stands for every point on the number line from `start` to `end`, with both ends included.

Two intervals overlap when they have at least one point in common. A single shared endpoint is enough. So `[1, 2]` and `[2, 3]` overlap, and `[1, 2]` and `[3, 4]` do not.

Combine the intervals until no two of the remaining ones overlap. The result must cover exactly the same points as the input. Return the result as a list of `[start, end]` pairs, in any order.

Write `merge_intervals(intervals)`.

## Examples

**Example 1 (from the source):**

```text
intervals = [[1, 3], [1, 5], [6, 7]]
answer    = [[1, 5], [6, 7]]
```

The first two overlap. The numbers 5 and 6 are neighbors, but the two intervals have no common point, so they stay apart.

**Example 2 (from the source):**

```text
intervals = [[1, 2], [2, 3]]
answer    = [[1, 3]]
```

**Example 3 (written for this bank):**

```text
intervals = [[8, 9], [1, 10], [2, 3], [12, 12]]
answer    = [[1, 10], [12, 12]]
```

The input is not in order, one interval contains two others, and `[12, 12]` is a single point.

## Constraints

- `1 <= n <= 1000`, where `n` is the number of intervals.
- Every interval has exactly two numbers.
- `0 <= start <= end <= 1000`

These limits come from the source.

## Variants

The source gives no variants of this coding task. The Jun 2026 report describes a newer full-stack version of the screen, but its changes concern CSS and UI topics, which p084 covers. The four variants below were written for this bank.

1. **Small known range:** Every endpoint is an integer from 0 to `max_value`. Write `merge_intervals_in_range(intervals, max_value)`, which returns the same intervals and uses the known range to do less work when `n` is large.
2. **Allowed gap:** Two intervals also join when the empty space between them is at most `max_gap`. Write `merge_with_gap(intervals, max_gap)`. With `max_gap = 1`, `[[1, 2], [3, 4], [6, 7]]` gives `[[1, 4], [6, 7]]`.
3. **End not included:** Each interval holds its start and not its end, as in calendar bookings. Back-to-back bookings have no common moment, so they stay apart. Write `merge_half_open(intervals)`. `[[1, 2], [2, 3], [2, 5]]` gives `[[1, 2], [2, 5]]`.
4. **Sorted stream:** The intervals arrive one at a time, ordered by start, and the stream may never end. Write `merge_sorted_stream(stream)`, which yields each merged interval as soon as a later start proves that it is finished.

## Follow-ups

The source shows no follow-up question. It does say that the frontend candidate discusses time and space complexity, and it advises finishing this task quickly so that the round can move on. The follow-ups below were written for this bank.

1. What are the time and space costs, and can the running time be improved?
2. Can you do it with less extra memory?
3. New intervals keep arriving in any order, and you must answer at any moment. What do you change?
4. The input does not fit in memory, or it is spread over many machines. What do you do?
5. The frontend interviewer wants JavaScript. What changes?
6. How would you test this function?

## Assumptions

- **Touching rule:** A shared endpoint joins two intervals in the base problem, in the small-range variant and in the stream variant. The source states this for the base problem.
- **Neighboring integers:** `[1, 2]` and `[3, 4]` stay apart, because the points between 2 and 3 are not covered.
- **Zero-length intervals:** With both ends included, `[5, 5]` is the single point 5. It joins any interval that contains 5, and otherwise it stays in the result. In the variant that excludes the end, `[5, 5]` is empty and it is dropped.
- **Gap tie:** A gap of exactly `max_gap` joins. `max_gap = 0` gives the base rule. A negative `max_gap` raises `ValueError`.
- **Empty input:** The source promises at least one interval. This bank returns an empty list for an empty input.
- **Bad input:** An entry without exactly two values, or with `start > end`, raises `ValueError`.
- **Range of values:** Only the small-range variant enforces limits. It raises `ValueError` for an endpoint below 0 or above `max_value`, and for a negative `max_value`. The other functions also accept negative numbers.
- **Output order:** Any order is accepted for the functions that return a list. The stream variant yields in increasing order of start.
- **Stream order:** A start that is smaller than the one before it raises `ValueError` when the function reaches it. Equal starts are fine.
- **Input safety:** The functions do not change the caller's list or its pairs.
