# m058: Peak and final rating from a list of changes

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE, MLE
- **Level:** not stated
- **Round:** online assessment
- **Reported month:** May 2026
- **Mentions:** 1
- **Difficulty:** easy
- **Source:** a reported Meta interview (May 2026). Only a one-line summary was available. It appears in a list of rotating assessment themes, in the source for the progressive banking question (m004). I filled in the details from the standard form of the problem.

## Problem

A player starts with a rating of 1500. You receive a list of integers called `diffs`. Each integer is the change after one game, and the changes apply in list order. A change may be positive, zero or negative.

Return two numbers: the highest rating that the player ever held, and the rating after the last change.

Write `rating_summary(diffs, start=1500)`, which returns the tuple `(peak, final)`.

## Examples

The source gives no worked examples. All of these are mine.

| `diffs` | Ratings over time | Result |
|---|---|---|
| `[100, -50, 200, -300]` | 1500, 1600, 1550, 1750, 1450 | `(1750, 1450)` |
| `[-10, -20, 5]` | 1500, 1490, 1470, 1475 | `(1500, 1475)` |
| `[50, -50, 50]` | 1500, 1550, 1500, 1550 | `(1550, 1550)` |
| `[10, -40, 60, -30, -30]` | 1500, 1510, 1470, 1530, 1500, 1470 | `(1530, 1470)` |
| `[-1600]` | 1500, -100 | `(1500, -100)` |
| `[]` | 1500 | `(1500, 1500)` |

## Constraints

- The source asks for a single pass over the changes.
- The source gives no limit on the length of the list or on the size of a change.

## Variants

The source reports no variants. These three are mine, for practice:

1. **The starting value does not count:** Write `peak_after_first_change(diffs, start=1500)`. It returns the highest rating held after at least one change. For `[-10, -20, 5]` the answer is 1490. An empty list raises `ValueError`.
2. **When the peak happened:** Write `peak_position(diffs, start=1500)`. It returns how many changes had been applied when the player first held the highest rating. The answer is 0 when the starting rating is the highest. For `[50, -50, 50]` the answer is 1.
3. **Largest drop:** Write `largest_drop(diffs, start=1500)`. It returns the largest fall from any rating to the same or a later rating, as a number that is at least 0. For `[100, -50, 200, -300]` the answer is 300. For `[10, -40, 60, -30, -30]` it is 60.

## Follow-ups

The source reports no follow-ups. These are mine:

1. The changes arrive one at a time, and the caller may ask for the peak at any moment. Write a class `RatingTracker(start=1500)` with a method `apply(diff)` that returns the new rating, and with read-only properties `current` and `peak`.
2. What changes in a language with 32-bit integers?
3. The list is split across many machines. How do you compute the same answer in parallel?
4. The rating may never fall below 0. What changes?
5. An old change is corrected, and you need the new peak and final rating quickly. What would you store?

## Assumptions

- **Starting value:** The source does not say whether the starting rating counts toward the peak. I count it, so the peak is never below `start`. Variant 1 covers the other reading.
- **Empty list:** The result is `(start, start)`.
- **Return order:** The peak comes first and the final rating second, as in the source summary.
- **Ties:** When the highest rating occurs several times, `peak_position` reports the earliest one. The value of the peak does not depend on ties.
- **Zero changes:** A change of 0 is valid. It counts as one change in `peak_position`, and it never moves the peak.
- **Negative ratings:** A rating may fall below 0, because the source states no floor.
- **Input types:** `diffs` is any iterable of integers, including a generator that can be read only once. `start` and every change must be plain integers. A float, a string or a boolean raises `ValueError`.
- **Rejected changes in the tracker:** When `apply` raises `ValueError`, the tracker keeps its earlier state.
- **No mutation:** The functions do not change the input list.
