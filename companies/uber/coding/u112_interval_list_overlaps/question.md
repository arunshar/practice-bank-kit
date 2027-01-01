# u112: Overlaps between two sorted interval lists

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported month:** Jan 2026 | **Mentions:** 1, marked as a single report | **Difficulty:** medium

**Source:** a reported Uber interview (Jan 2026). The page gives a full statement with two examples and one follow-up. The answer is reused from the bytedance bank (b018) and was adapted.

## Problem

You receive two lists of intervals, `first` and `second`. Each interval is a pair `[start, end]`, and it covers every point from `start` to `end`, with both ends included.

Each list is sorted by start. Two intervals from the same list never share a point.

An interval of `first` and an interval of `second` overlap when they have at least one point in common. Their overlap is the interval of all points that lie in both. It runs from the larger start to the smaller end. If they have only one point in common, the overlap is that single point, written as `[p, p]`.

Return every overlap between the two lists, in increasing order of start. The source gives no function name. In this bank it is `interval_overlaps(first, second)`.

## Examples

Examples 1 and 2 come from the source. The other examples are extra examples of this bank.

| # | `first` | `second` | Output | Reason |
|---|---|---|---|---|
| 1 | `[[0,10],[20,30]]` | `[[5,8],[15,22]]` | `[[5,8],[20,22]]` | The first overlap is a whole interval, and the second one is a part. |
| 2 | `[[0,2],[5,10],[13,23],[24,25]]` | `[[1,5],[8,12],[15,24],[25,26]]` | `[[1,2],[5,5],[8,10],[15,23],[24,24],[25,25]]` | Three of the six overlaps are single points. |
| 3 | `[[1,2]]` | `[[2,3]]` | `[[2,2]]` | The two intervals share only the point 2. |
| 4 | `[]` | `[[1,5]]` | `[]` | An empty list has no overlaps. |
| 5 | `[[1,2],[5,6]]` | `[[3,4],[7,8]]` | `[]` | No point lies in both lists. |
| 6 | `[[0,10]]` | `[[1,2],[4,4],[9,12]]` | `[[1,2],[4,4],[9,10]]` | One interval meets three others. |
| 7 | `[[1,5]]` | `[[1,5]]` | `[[1,5]]` | Equal intervals overlap completely. |

## Constraints

These limits come from the source.

- `0 <= len(first), len(second) <= 10^5`, so either list can be empty.
- Every interval has exactly two values.
- `0 <= start <= end <= 10^9`
- Both lists are sorted by start, and the intervals inside one list are pairwise disjoint.

## Variants

Variant 1 is the coding form of the follow-up in the source. Variants 2 to 4 are practice from the earlier entry, and the Uber page does not show them.

1. **Inputs that do not fit in memory:** Each list is now an iterator that gives its intervals one at a time, in order, and only once. Write `stream_overlaps(first, second)`, which returns an iterator over the same overlaps.
2. **Unsorted lists:** The lists may arrive in any order. Two intervals of the same list still never share a point. Write `unsorted_overlaps(first, second)`.
3. **Half-open intervals:** The interval `[start, end)` does not contain `end`. Write `half_open_overlaps(first, second)`.
4. **Overlaps inside one list:** Intervals of the same list may now share points, and the lists may be unsorted. Return one overlap for every pair that meets, with one interval from each list. Write `all_pair_overlaps(first, second)`.

## Follow-ups

Question 1 comes from the source. I added the others.

1. Neither list fits in memory. What changes?
2. One list is much shorter than the other. Can you avoid reading the whole long list? The function is `short_list_overlaps(short, long)`.
3. There are `k` sorted lists. How would you find the points that lie in every list?
4. The caller needs only the total length of the overlaps, or only a yes or no answer. What changes?

The practice notes of the source ask for tests with touching ends, with one interval that covers several others, and with one empty list.

## Assumptions

1. **Touching rule:** With closed endpoints, `[1,2]` and `[2,3]` overlap at `[2,2]`. With half-open endpoints, `[1,2)` and `[2,3)` do not overlap.
2. **Zero-length rule:** The closed interval `[3,3]` is valid and covers one point. The half-open interval `[3,3)` is accepted, but it covers nothing and never produces an overlap.
3. **Rule inside one list:** With closed endpoints, each start must be greater than the previous end, so `[1,2],[2,3]` in one list raises `ValueError`. With half-open endpoints, each start must be at or after the previous end, so `[1,2),[2,3)` is accepted.
4. **Bad lists:** A list that breaks its promised order raises `ValueError`. An interval whose start is after its end, or that does not have exactly two values, also raises `ValueError`.
5. **Bad streams:** In variant 1, an item is checked when it is read. Overlaps that were found earlier may already have been returned. The iterator stops when one input runs out, so it does not check the rest of the other input.
6. **Values:** Values are integers, and the code does not check their type. It also accepts negative values and values above the limits.
7. **Input and output:** The list functions do not change their input. No function returns a list that it shares with its input.
8. **Output order and neighboring overlaps:** The source does not state an order, but both of its examples go from left to right, so this bank asks for that order. Neighboring overlaps stay separate. The output `[24,24],[25,25]` is not combined.
9. **Equal overlaps:** In variant 4, equal overlaps from different pairs are all returned. The starts never decrease, and overlaps with the same start may come in any order.
10. **Long list:** The function for follow-up 2 trusts the caller about the order of the long list, because a full check would read the whole list.
