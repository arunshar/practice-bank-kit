# g023: Sliding-window average after removing the K largest values

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE, level full-time (level not stated), round tech phone screen R1 (coding plus behavioral), reported Sep 2026 (interview Jul to Sep 2026), mentions 1. Source: a reported Google interview (Sep 2026).

## Problem

You receive an integer array `nums` of length `n`, a window length `w`, and a non-negative integer `k`. A window of exactly `w` consecutive elements slides from the left end of the array to the right end, one step at a time. For each full window, throw away its `k` largest elements and report the mean of the `w - k` elements that remain.

Duplicates count by occurrence. If a window holds the maximum value twice and `k = 1`, only one copy is removed. The input guarantees `0 <= k < w <= n`, so at least one element always remains.

Return the `n - w + 1` averages in window order. The practice version prints each one with 6 digits after the decimal point, separated by single spaces.

**Input format:** The first line holds `n w k`, and the second line holds the `n` integers.

**Output format:** One line with `n - w + 1` averages, each printed with 6 decimals.

**Constraints:** `1 <= n <= 2 * 10^5`, `1 <= w <= n`, `0 <= k < w`, and `-10^9 <= nums[i] <= 10^9`.

## Examples

| n | w | k | nums | output |
|---|---|---|------|--------|
| 5 | 3 | 1 | 1 5 2 4 3 | 1.500000 3.000000 2.500000 |

The window [1, 5, 2] removes 5 and averages 1 and 2 to get 1.5. The window [5, 2, 4] removes 5 and averages 2 and 4 to get 3.0. The window [2, 4, 3] removes 4 and averages 2 and 3 to get 2.5.

## Variants

1. **k = 0:** Nothing is removed, so the answer is a plain moving average. The source flags this as a case to watch.
2. **Many duplicates:** Several copies of the window maximum must be handled one occurrence at a time. The source flags this as well.
3. **Trimmed mean (natural extension):** Drop the `k` largest and also the `j` smallest values in each window. This is the standard robust-statistics form of the same question.

## Follow-ups

1. How do you handle big data and a stream of values? The reporter answered with incremental updates as the window slides, so no window is re-sorted from scratch.
2. Which order-statistic structure would you use in a language without an ordered multiset? The tags point to a Fenwick tree over compressed coordinates.

## Assumptions

- **Output type:** The function returns floats, and a separate formatter prints 6 decimals. Ties in rounding follow Python's standard formatting.
- **Exactness:** Window sums stay as exact integers, because a sum can reach about $2 \times 10^{14}$. Division happens once per window, so each float is correctly rounded.
- **Duplicates:** Each element is a separate item, keyed by its index, so removal of one copy never removes another.
- **Invalid input:** Arguments that break `0 <= k < w <= n` raise `ValueError`. The source guarantees valid input, so this only guards misuse.
- **Streaming API:** A stream object returns `None` until `w` values have arrived, and then it returns one average per pushed value.
- **Trimmed variant:** It requires `k + j < w`, so at least one value remains.
