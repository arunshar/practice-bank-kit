# b004: Merge overlapping intervals

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** phone screen and onsite coding. **Reported month:** Aug to Oct 2026. **Mentions:** 5. **Difficulty:** medium.

**Source:** a reported ByteDance interview (Aug to Oct 2026). The full question page was available. It matches this task to LeetCode 56 with no twist.

## Problem

You receive a list of intervals. Each interval is a pair `[start, end]`, and it covers every point from `start` to `end`, with both ends included.

Some of the intervals share points. Combine them until no two intervals in the result share a point. The result must cover exactly the same points as the input. Two intervals that meet at a single endpoint share that point, so they must be combined.

Return the list of combined intervals. The function name in this bank is `merge_ranges(intervals)`.

## Examples

These two examples come from the source:

| Input | Output | Reason |
|---|---|---|
| `[[1,3],[2,6],[8,10],[15,18]]` | `[[1,6],[8,10],[15,18]]` | The first two intervals share the points from 2 to 3. |
| `[[1,4],[4,5]]` | `[[1,5]]` | Both intervals contain the point 4. |

I wrote these examples to cover the edge cases:

| Input | Output | Reason |
|---|---|---|
| `[[1,10],[2,3],[4,5]]` | `[[1,10]]` | The first interval contains the other two. |
| `[[6,8],[1,3],[2,7]]` | `[[1,8]]` | The input is not sorted, and `[2,7]` connects the other two. |
| `[[1,2],[3,4]]` | `[[1,2],[3,4]]` | No point is shared, because the points between 2 and 3 are not covered. |
| `[[1,2],[4,4],[6,7]]` | `[[1,2],[4,4],[6,7]]` | A single point is a valid interval. |

## Constraints

- The source gives no limits on the number of intervals or on their values.
- Endpoints are closed.
- The base question does not promise any input order.

## Variants

1. **Sorted, non-empty input (from the source):** In a QA platform screen, the interviewer promised that the input was sorted and not empty. This form is less common, so ask about both points before you use them. The function is `merge_sorted_ranges(intervals)`.
2. **Merge in place (my addition):** The input is sorted by start, and you must change the given list with O(1) extra space. The function is `merge_sorted_ranges_in_place(intervals)`. Reports for this company often mention a tighter space limit after the first working answer, but no report ties that limit to this question.

## Follow-ups

1. **Database update inside a transaction (from the source):** In one recent screen, this task was the first of two. A quick finish led straight to an exercise on updating a database inside a transaction. The source gives no more detail.
2. **Space cost (from the source's practice advice):** State the time and space costs, and say whether the output counts as extra space.
3. **Intervals that arrive one at a time (my addition):** How would you keep the merged list current after each insertion?
4. **Input larger than memory (my addition):** How would you merge intervals that do not fit on one machine?
5. **Half-open intervals (my addition):** What changes if `end` is not included?

## Round notes

- **Time for code:** One screen began with the resume and questions on technical challenges, and about 25 minutes were left for code. In the QA platform screen, coding took 26 of the 60 minutes.
- **What was judged:** The QA platform screen looked for hand-written code that runs and for correct loop variables. It also checked intervals inside other intervals, where the larger earlier end must be kept.

## Assumptions

1. The output is sorted by start. The source does not state an order.
2. The base function does not change its input, and the output shares no inner list with it. The source does not say whether changes are allowed.
3. **Touching rule:** Two intervals merge when they share at least one point, so `[1,4]` and `[4,5]` merge. The intervals `[1,2]` and `[3,4]` do not merge, even though 2 and 3 are neighboring integers.
4. **Zero-length rule:** An interval such as `[3,3]` is valid and covers one point. It merges with any interval that contains 3, and otherwise it stays in the output.
5. An interval whose start is after its end raises `ValueError`. An interval without exactly two values also raises `ValueError`.
6. Values are integers, and negative values are allowed. The code does not check the type, and it also works for ordinary floats. A NaN endpoint raises `ValueError`, because it cannot be ordered.
7. An empty input is allowed in every function, including the sorted variant. `merge_ranges` and `merge_sorted_ranges` return an empty list, and the in-place function leaves the empty list as it is.
8. In the sorted variants, "sorted" means that the starts never decrease. The ends of equal starts may be in any order. An unsorted list raises `ValueError`.
9. The in-place function returns `None`, and it leaves the list unchanged when it raises an error.
