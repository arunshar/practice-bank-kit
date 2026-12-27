# b018: Overlaps between two interval lists

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE (backend). **Level:** experienced hire. **Round:** phone screen. **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** medium.

**Source:** a reported ByteDance interview (Aug 2026). Three sources appear to describe this one interview. The experience report gives sorted lists, closed endpoints, limits and an input format, but its hints and test cases were not available. The candidate wrote only that two lists of intervals are given and that their intersection must be returned, so those details belong to the practice version attached to the report. The question page leaves the same points open, and it matches the task to LeetCode 986. The listing card has only a short summary. The experience report was posted in Aug 2026, and its interview season is tagged Jan to Mar 2026.

## Problem

You receive two lists of intervals, `A` and `B`. Each interval is a pair `[start, end]`, and it covers every point from `start` to `end`, with both ends included.

Each list is sorted by start. Two intervals from the same list never share a point.

An interval of `A` and an interval of `B` overlap when they have at least one point in common. Their overlap is the interval of all points that lie in both. If they have only one point in common, the overlap is that single point, written as `[p, p]`.

Return every overlap between an interval of `A` and an interval of `B`, in increasing order of start. The function name in this bank is `interval_overlaps(first, second)`.

**Text format of the report:** The function `solve(text)` handles this form. The input holds `m`, then `m` pairs for `A`, then `n`, then `n` pairs for `B`. Print the number of overlaps, and then print one overlap per line as `start end`.

## Examples

These two examples come from the source:

| A | B | Output | Reason |
|---|---|---|---|
| `[[0,2],[5,10],[13,23],[24,25]]` | `[[1,5],[8,12],[15,24],[25,26]]` | `[[1,2],[5,5],[8,10],[15,23],[24,24],[25,25]]` | Three of the six overlaps are single points. |
| `[[1,2]]` | `[[2,3]]` | `[[2,2]]` | The two intervals share only the point 2. |

In the text format, the first example prints `6`, and then the lines `1 2`, `5 5`, `8 10`, `15 23`, `24 24` and `25 25`.

I wrote these examples to cover the edge cases:

| A | B | Output | Reason |
|---|---|---|---|
| `[]` | `[[1,5]]` | `[]` | An empty list has no overlaps. |
| `[[1,2],[5,6]]` | `[[3,4],[7,8]]` | `[]` | No point lies in both lists. |
| `[[0,10]]` | `[[1,2],[4,4],[9,12]]` | `[[1,2],[4,4],[9,10]]` | One interval meets three others. |
| `[[1,5]]` | `[[1,5]]` | `[[1,5]]` | Equal intervals overlap completely. |

## Constraints

- `0 <= m, n <= 200000`, so either list can be empty.
- `0 <= start <= end <= 1000000000`.

## Variants

1. **Unsorted lists (from the source):** The question page raises the possibility that the lists arrive in any order, but it does not confirm it. Two intervals of the same list still never share a point. The function is `unsorted_overlaps(first, second)`.
2. **Half-open intervals (from the source):** The interval `[start, end)` does not contain `end`. The question page advises practice with both endpoint rules, and no report confirms that this form was asked. The function is `half_open_overlaps(first, second)`.
3. **Overlaps inside one list (my addition):** The question page says that this point was open. Intervals of the same list may now share points, and the lists may be unsorted. Return one overlap for every pair that meets, with one interval from each list. The function is `all_pair_overlaps(first, second)`.

## Follow-ups

The source shows no follow-up. I added all of these:

1. One list is much shorter than the other. Can you avoid reading the whole long list? The function is `short_list_overlaps(short, long)`.
2. The lists are sorted streams that do not fit in memory. What changes?
3. There are `k` sorted lists. How would you find the points that lie in every list?
4. The caller needs only the total length of the overlaps, or only a yes or no answer. What changes?

## Round notes

- **Shape of the screen:** The phone screen began with behavioral questions about the candidate's experience, communication problems in projects and ambiguity. This problem was the second of two algorithm tasks. The first one removes intervals until none overlap, and entry b019 covers it.

## Assumptions

1. The base problem uses the contract of the experience report, which has sorted lists and closed endpoints. The question page leaves both points open.
2. **Touching rule:** With closed endpoints, `[1,2]` and `[2,3]` overlap at `[2,2]`. With half-open endpoints, `[1,2)` and `[2,3)` do not overlap.
3. **Zero-length rule:** The closed interval `[3,3]` is valid and covers one point. The half-open interval `[3,3)` is accepted, but it covers nothing and never produces an overlap.
4. **Rule inside one list:** With closed endpoints, each start must be greater than the previous end, so `[1,2],[2,3]` in one list raises `ValueError`. With half-open endpoints, each start must be at or after the previous end, so `[1,2),[2,3)` is accepted.
5. A list that breaks its promised order raises `ValueError`. An interval whose start is after its end, or that does not have exactly two values, also raises `ValueError`.
6. Values are integers. The functions also accept negative values and values above the limits.
7. The functions do not change their input, and the output shares no inner list with it.
8. Neighboring overlaps stay separate. The output `[24,24],[25,25]` is not combined.
9. In variant 3, equal overlaps from different pairs are all returned. The starts never decrease, and overlaps with the same start may come in any order.
10. The text function reads values separated by any whitespace. A missing value, an extra value, a negative count, or a value that is not a plain ASCII integer raises `ValueError`. It prints `0` when there are no overlaps.
11. The function for follow-up 1 trusts the caller about the order of the long list, because a full check would read the whole list.
