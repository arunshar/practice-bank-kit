# w023: Nearby indices with nearby values

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: SWE | level: not stated | round: phone screen, 45 minutes | reported month: May 2026 | mentions: 1 | difficulty: medium

**Source:** This is a reported Waymo interview (May 2026). The source gives a short specification with limits and names the known problem, LeetCode 220. It shows no sample inputs or outputs.

## Problem

You are given an array of integers `nums` and two integers that are zero or larger. The first one, `index_diff`, limits how far apart two positions may be. The second one, `value_diff`, limits how far apart two values may be.

Decide whether the array holds two different positions `i` and `j` that satisfy both conditions:

- $|i - j| \le$ `index_diff`
- $|nums[i] - nums[j]| \le$ `value_diff`

Return `True` when at least one such pair exists, and return `False` otherwise.

**Function to write:** `has_nearby_similar_pair(nums, index_diff, value_diff) -> bool`

## Examples

The source shows no examples. All five examples below were written for this bank.

| # | `nums` | `index_diff` | `value_diff` | Answer | Reason |
|---|---|---|---|---|---|
| 1 | `[10, 4, 17, 6, 30]` | 2 | 2 | `True` | Positions 1 and 3 hold 4 and 6. Both limits are met exactly. |
| 2 | `[2, 8, 14, 2, 8, 14]` | 2 | 5 | `False` | Equal values are 3 positions apart, and all closer pairs differ by at least 6. |
| 3 | `[-1, 1]` | 1 | 1 | `False` | The two values differ by 2. |
| 4 | `[5, 5]` | 0 | 100 | `False` | Two different positions are at least 1 apart. |
| 5 | `[7, 3, 7]` | 2 | 0 | `True` | Positions 0 and 2 hold the same value. |

## Constraints

- The array length is at most $10^5$. This limit comes from the source.
- Each value is between $-10^9$ and $10^9$. This limit comes from the source.
- Both limits are integers that are zero or larger. The source gives no upper bound for them.
- Aim for a solution that is clearly faster than checking every pair of positions within the index limit.

## Variants

The first variant comes from the source. The other two were added for this bank.

1. **No assumptions about the values:** The interviewer does not let you rely on the range or the type of the values, so they may be real numbers. Write `has_nearby_similar_reals(nums, index_diff, value_diff)`. For `[0.0, 0.75]` with limits 1 and 0.5, the answer is `False`. With limits 1 and 0.75, the answer is `True`.
2. **Return the pair:** Write `find_nearby_similar_pair(nums, index_diff, value_diff)`. It returns the positions `(i, j)` with `i < j`, or `None`. It picks the smallest `j` first and then the largest `i`. Example 1 gives `(1, 3)`. For `[0, 4, 2]` with limits 2 and 2, the answer is `(1, 2)`.
3. **No index limit:** Write `has_similar_pair(nums, value_diff)`, where any two different positions may form a pair. For `[2, 8, 14, 2]` with limit 0, the answer is `True`.

## Follow-ups

The first two follow-ups come from the source. The other three were added for this bank.

1. Which part of the input limits the memory of your method, and what happens to your method when the index limit is removed?
2. What can go wrong with negative values when you move your code from Python to C++?
3. Does your method still work when `value_diff` is 0, and when it is very large?
4. The numbers arrive as an endless stream, and you must answer after each number whether it matches a recent one. What changes after the first match?
5. How would you test this function?

## Assumptions

1. **Ties:** Both limits are inclusive. A pair that sits exactly on both limits counts.
2. **Different positions:** A position never pairs with itself, so `index_diff = 0` gives `False` for every array.
3. **Short arrays:** An empty array or an array with one element gives `False`, or `None` for the pair version.
4. **Large limits:** `index_diff` may be larger than the array. Then every pair of positions is allowed.
5. **Invalid limits:** A negative limit raises `ValueError`. A limit that is not an integer also raises it, except that `value_diff` may be a finite real number in `has_nearby_similar_reals`.
6. **Invalid values:** The integer functions raise `ValueError` for any value that is not an `int`. Booleans are rejected too.
7. **Real inputs:** In `has_nearby_similar_reals`, the array holds only `int` values or only finite `float` values. A mixed array, a NaN or an infinity raises `ValueError`. The difference is the ordinary Python subtraction, so float results follow normal rounding.
8. **Input safety:** No function changes the input array.
