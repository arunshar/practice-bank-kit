# m048: Merge two sorted lists of disjoint intervals

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | difficulty medium (my estimate) | roles SWE | level not stated | round onsite coding | reported Jun 2026 | mentions 1

**Source:** a reported Meta interview (Jun 2026). Only a one-sentence summary and a title in a trend table were available. The source has no signature, no examples and no size limits. The report is from Jun 2026, and its header places the interview between January and March 2026.

## Problem

You receive two lists of intervals. Inside each list, the intervals are in increasing order and do not overlap one another. An interval from one list may overlap intervals from the other list. Combine the two lists into one list that is also in increasing order and has no overlaps.

Write `merge_interval_lists(first, second)`. Each interval is a pair `(start, end)`, and both ends belong to the interval. When intervals overlap or share an endpoint, the result holds one interval that covers them all. Return a new list of tuples.

## Examples

The source shows no examples, so all of these are mine.

| `first` | `second` | Result | Reason |
|---|---|---|---|
| `[(1, 3), (6, 8)]` | `[(2, 5), (10, 12)]` | `[(1, 5), (6, 8), (10, 12)]` | `(1, 3)` and `(2, 5)` overlap. |
| `[(1, 2), (5, 6)]` | `[(3, 4), (7, 8)]` | `[(1, 2), (3, 4), (5, 6), (7, 8)]` | Nothing overlaps. |
| `[(1, 4), (7, 10)]` | `[(3, 8)]` | `[(1, 10)]` | One interval connects two others. |
| `[(1, 20)]` | `[(2, 3), (5, 6), (25, 30)]` | `[(1, 20), (25, 30)]` | Two intervals lie inside `(1, 20)`. |
| `[(1, 2)]` | `[(2, 3)]` | `[(1, 3)]` | They share the endpoint 2. |
| `[(4, 4)]` | `[(1, 2)]` | `[(1, 2), (4, 4)]` | `(4, 4)` is a single point. |
| `[]` | `[(1, 2)]` | `[(1, 2)]` | One list is empty. |

## Constraints

- The source gives no size limits. I use up to $10^5$ intervals per list as a working size.
- Let the lists have $m$ and $n$ intervals. Aim for $O(m + n)$ time. This target is mine.
- The same report lists this as the second of two coding questions, after a minimum round-trip cost question. Plan to finish it in about 15 to 20 minutes, which is my estimate.

## Variants

The source gives no variants. These four are mine.

1. **Touching stays separate:** Write `merge_keep_touching(first, second)`. Intervals that share only an endpoint stay separate. For `[(1, 3)]` and `[(3, 5), (6, 7)]`, the result is `[(1, 3), (3, 5), (6, 7)]`.
2. **One result at a time:** Write `iter_merged_intervals(first, second)`. The inputs are iterables that may be too long to store. Yield each merged interval as soon as it can no longer change.
3. **Many lists:** Write `merge_many_interval_lists(lists)`, which applies the base rules to any number of lists. For `[[(1, 2), (9, 10)], [(2, 4)], [(4, 5), (7, 8)]]`, the result is `[(1, 5), (7, 8), (9, 10)]`.
4. **Common part:** Write `intersect_interval_lists(first, second)`, which returns the parts covered by both lists. For `[(1, 5), (8, 10)]` and `[(3, 9)]`, the result is `[(3, 5), (8, 9)]`.

## Follow-ups

The source gives no follow-ups. These six are mine.

1. How do you prove that every interval in your result is final and correct?
2. What changes if the intervals are half-open, or if `(1, 2)` and `(3, 4)` should join because they cover neighboring integers?
3. What would you do if one list is far shorter than the other?
4. Suppose the first list is an array with enough empty slots at its end for the second list. Can you merge without a second array?
5. New intervals keep arriving after the merge. How would you keep the result up to date?
6. Which tests would you propose?

## Assumptions

- **Meaning of merge:** Overlapping intervals from different lists become one interval. The source says only "merge", so confirm that a plain interleaving is not wanted.
- **Touching rule:** Intervals that share an endpoint are joined, except in variant 1. The integers 2 and 3 are not a shared endpoint, so `(1, 2)` and `(3, 4)` stay separate.
- **Touching inside one input:** One list may hold `(1, 2)` and then `(2, 3)`. This is valid input, and the base result joins them.
- **Zero-length rule:** `(4, 4)` is a valid single point. Variant 1 rejects such points with `ValueError`, because an interval with no length cannot overlap by a positive length.
- **Common part rule:** Both ends count, so `(1, 2)` and `(2, 3)` have the common part `(2, 2)`. Parts that touch are joined, so `[(1, 2), (2, 3)]` and `[(1, 3)]` give `[(1, 3)]`.
- **Endpoints:** Endpoints are plain integers and may be negative. Any other type raises `ValueError`, and so do `True` and `False`.
- **Bad input:** An item that is not a list or tuple of length two raises `ValueError`. A start greater than its end also raises it. So does an interval that starts before the previous interval in the same list ends.
- **Timing of errors:** Variant 2 raises the error when it reads the bad interval, so earlier results may already have been yielded.
- **Input lists:** No function changes the caller's lists. Results are always tuples, even when the input pairs are lists.
