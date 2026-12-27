# s006: Merge intervals, with a variant that reports overlapping originals

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE, MLE. **Level:** untagged. **Round:** round 1 of a machine learning loop, onsite coding, and a Hiring Event for the variant. **Reported month:** Aug 2026. **Mentions:** 3. **Difficulty:** medium. **Reported frequency:** low.

**Source:** a reported Microsoft interview (Aug 2026). The question write-up and one experience report were read in full. The report was posted in Aug 2026 and tags the interview itself as Apr to Jun 2026. The task matches LeetCode 56. The Hiring Event variant comes with a short description only, and it has no example.

## Problem

You receive a list of intervals in any order. Each interval `[start, end]` covers every point from `start` to `end`, with both ends included.

Two intervals overlap when they share at least one point. One shared endpoint is enough, so `[1,4]` and `[4,5]` overlap.

Combine the overlapping intervals until no two intervals in the result overlap. The result must cover exactly the same points as the input. Return it sorted by start.

Write `merge_intervals(intervals)`. An empty list and a single interval are both valid inputs.

The report says that the interviewer looked for short, readable code, careful edge cases, and a candidate who explains the reasoning while coding.

## Examples

These two examples come from the source:

| Input | Output | Reason |
|---|---|---|
| `[[1,3],[2,6],[8,10],[15,18]]` | `[[1,6],[8,10],[15,18]]` | The first two intervals share the points from 2 to 3. |
| `[[1,4],[4,5]]` | `[[1,5]]` | Both intervals contain the point 4. |

I wrote these examples to cover the edge cases:

| Input | Output | Reason |
|---|---|---|
| `[]` | `[]` | There is nothing to merge. |
| `[[7,9]]` | `[[7,9]]` | A single interval stays as it is. |
| `[[1,10],[2,3],[9,12]]` | `[[1,12]]` | The first interval contains the second one and reaches the third one. |
| `[[6,8],[1,3],[2,7]]` | `[[1,8]]` | The input is not sorted, and `[2,7]` connects the other two. |
| `[[1,2],[3,4]]` | `[[1,2],[3,4]]` | The points between 2 and 3 are not covered, so no point is shared. |

## Constraints

These limits come from the source:

- `0 <= n <= 10^4`, where `n` is the number of intervals.
- Every interval has exactly two integers.
- `-10^4 <= start <= end <= 10^4`

## Variants

A Hiring Event version asks for the intervals that overlap some other interval, and it does not ask for the merged union. The source does not settle whether the answer holds the original intervals or combined ranges. Ask which one is wanted before you write code. This bank practices both readings.

1. **Report the originals (from the source):** Return every original interval that overlaps at least one other interval in the list. Write `overlapping_intervals(intervals)`.
2. **Report combined ranges (the other reading):** Return only those merged ranges that were built from two or more original intervals. Write `overlapping_ranges(intervals)`.

I wrote these examples, because the source has none for the variant:

| Input | `overlapping_intervals` | `overlapping_ranges` |
|---|---|---|
| `[[8,10],[2,6],[15,18],[1,3]]` | `[[2,6],[1,3]]` | `[[1,6]]` |
| `[[1,10],[2,3],[9,12]]` | `[[1,10],[2,3],[9,12]]` | `[[1,12]]` |
| `[[1,4],[4,5],[7,7]]` | `[[1,4],[4,5]]` | `[[1,5]]` |
| `[[2,5],[2,5]]` | `[[2,5],[2,5]]` | `[[2,5]]` |
| `[[1,2],[3,4]]` | `[]` | `[]` |

## Follow-ups

The source shows no follow-up question. All of these are mine.

1. How do you choose the sort key in Python, and does the order among equal starts matter?
2. What are the time and space costs, and what changes when the input is already sorted?
3. What changes in all three functions when touching at an endpoint does not count as an overlap?
4. The interviewer wants the pairs of intervals that overlap. What does that cost?
5. New intervals keep arriving, and the merged list must stay current. What do you do?
6. The input does not fit in memory. What do you do?

## Assumptions

1. **Touching rule:** A shared endpoint is an overlap in all three functions. The source states this for the base problem, and I apply the same rule to the variants.
2. **Neighboring integers:** `[1,2]` and `[3,4]` do not overlap.
3. **Zero-length rule:** `[3,3]` is valid and covers one point. It overlaps any other interval that contains 3.
4. **Duplicates:** Two equal intervals at different positions are two intervals, and they overlap each other. The variant that reports originals returns both of them.
5. **Output order:** `merge_intervals` and `overlapping_ranges` sort by start. `overlapping_intervals` keeps the input order, so that the caller can match the answer to the input.
6. **Bad input:** An interval whose start is after its end raises `ValueError`. An interval without exactly two values also raises `ValueError`.
7. **Value limits:** The code does not enforce the limits on `n` or on the values.
8. **Input safety:** No function changes its input, and no output shares an inner list with it.
