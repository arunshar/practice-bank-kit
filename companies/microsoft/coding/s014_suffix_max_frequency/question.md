# s014: Count of the maximum value in each queried suffix

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** MLE, SWE | **Level:** untagged (Microsoft AI teams) | **Round:** phone screen and onsite coding | **Reported month:** Aug 2026 | **Frequency:** low | **Mentions:** 2

**Source:** a reported Microsoft interview (Aug 2026). The full question write-up was available. It says that two separate Microsoft AI interviews used the same example and the same contract. The source rates the question easy.

## Problem

You get a list of integers `nums` and a list of positions `query`. Each position `idx` in `query` selects the part of `nums` that starts at `idx` and runs to the end. Find the largest value in that part, and report how many times it occurs there.

Write `count_suffix_max(nums, query)`. It returns one count per query, in the same order as `query`.

## Examples

This example comes from the source.

| nums | query | output |
|---|---|---|
| `[7, 5, 7, 2, 7]` | `[0, 1, 2, 3, 4]` | `[3, 2, 2, 1, 1]` |

These examples are mine.

| nums | query | output | What it shows |
|---|---|---|---|
| `[1, 2, 3]` | `[0, 1, 2]` | `[1, 1, 1]` | The last value is the largest in every part. |
| `[3, 2, 1]` | `[0, 1, 2]` | `[1, 1, 1]` | The first value is the largest in every part. |
| `[4, 4, 4]` | `[2, 0, 0]` | `[1, 3, 3]` | Queries can repeat and can come in any order. |
| `[-5, -2, -2, -9]` | `[0, 2, 3]` | `[2, 1, 1]` | All values can be negative. |
| `[9, 1, 1]` | `[0, 1]` | `[1, 2]` | A large early value does not affect later parts. |

## Constraints

- The source gives no size limits. Plan for `nums` and `query` with up to about $10^5$ entries each, which is my choice.
- Values can be negative, zero or positive, and they can repeat.
- Queries can repeat and need not be sorted.
- The source leaves two cases open: an empty `nums`, and a query position outside the list.

## Variants

1. **Invalid positions (raised by the source as a point to clarify):** The interviewer may want a bad position rejected, ignored, or answered with a special value. Write `count_suffix_max_with_policy(nums, query, on_invalid, sentinel)`, where `on_invalid` is `"raise"`, `"skip"` or `"sentinel"`.

The source lists no other variant. The next two are my own practice extensions.

2. **The list grows:** Values arrive one at a time at the end of the list, and queries come between arrivals. Write `GrowingSuffixMax` with `append(value)` and `query(idx)`. The constructor may receive starting values, and `len()` gives the current length.
3. **Any range, with changes:** A query gives both ends of a range, and single values can change between queries. Write `RangeMaxCounter(nums)` with `query(left, right)` and `update(idx, value)`. The range includes `left` and excludes `right`.

## Follow-ups

The source has no separate follow-up list. Its notes ask for the first three points below, and the last two are mine.

1. State the cost of the work done before the first query, and the cost of each query.
2. Compare your answer with a fresh scan of the list for every query.
3. Which test cases would you write?
4. How can you use less memory when `nums` is very long and there are few queries?
5. How would you also return the maximum value and the positions where it occurs?

## Assumptions

1. Positions start at 0. A valid position satisfies `0 <= idx < len(nums)`.
2. An invalid position raises `ValueError` in the base problem. A negative position is invalid, and it never counts from the end of the list.
3. The position `idx == len(nums)` selects an empty part. An empty part has no maximum, so the position is invalid.
4. An empty `query` returns `[]`, even when `nums` is empty. Every position is invalid when `nums` is empty.
5. Equal values tie, and every tied position counts.
6. The function does not change `nums` or `query`.
7. Under `"skip"`, a bad position gives no output entry, so the result can be shorter than `query`. Under `"sentinel"`, it gives `sentinel`, which is `-1` by default. A real count is at least 1, so `-1` cannot be confused with one.
8. An unknown `on_invalid` value raises `ValueError`.
9. In variant 3, `left < right` must hold and both ends must fit the list. An empty range raises `ValueError`.
