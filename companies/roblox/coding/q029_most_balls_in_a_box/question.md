# q029: Most balls in one box by digit sum

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not reported | **Round:** not reported | **Reported month:** not reported | **Difficulty:** easy | **Mentions:** 1

**Source:** a reported Roblox interview (month not reported). Only a one-line listing summary was available. The summary says that it matches LeetCode 1742. The range, the signature and the limits below follow the standard form of that problem. The source also carries technique tags, and `solution.md` states them.

## Problem

A factory numbers its balls with consecutive integers from `low` to `high`, and both ends are included. Every ball goes into a numbered box. The box number is the sum of the decimal digits of the ball number. For example, ball 321 goes into box 6, because 3 + 2 + 1 = 6.

Write `count_balls(low, high) -> int`. It returns the number of balls in the box that holds the most balls.

## Examples

The source shows no examples, so all of these are mine:

| low | high | result | reason |
|---|---|---|---|
| 1 | 9 | 1 | Every ball has its own box. |
| 1 | 10 | 2 | Balls 1 and 10 share box 1. |
| 8 | 21 | 2 | Several boxes hold two balls, such as box 2 with balls 11 and 20. |
| 95 | 114 | 2 | Balls 101 and 110 share box 2, and other boxes tie with it. |
| 1 | 100 | 10 | Box 9 holds 9, 18, 27, 36, 45, 54, 63, 72, 81 and 90. |
| 777 | 777 | 1 | The only ball goes into box 21. |
| 99 | 100 | 1 | The balls go into boxes 18 and 1. |
| 0 | 0 | 1 | Ball 0 goes into box 0. |
| 1 | 100000 | 6000 | This is the full range of the standard form. |

## Constraints

- The source shows no limits.
- The standard form uses `1 <= low <= high <= 100000`.
- This entry also accepts ball 0.

## Variants

The source shows no variant. These three are mine, for extra practice:

1. **Name the box:** Write `fullest_box(low, high) -> tuple[int, int]`. It returns the box number and its ball count. If several boxes tie, it returns the smallest box number. The range 1 to 10 gives `(1, 2)`, and the range 1 to 100000 gives `(22, 6000)`.
2. **Another number base:** Write `count_balls_in_base(low, high, base) -> int`. The digits are now read in the given base, which is at least 2. The range 1 to 7 in base 2 gives `3`, because balls 1, 2 and 4 share box 1.
3. **A huge range:** Write `count_balls_wide_range(low, high) -> int`. The result is the same as in the base problem, but the range can hold $10^{18}$ balls or more. Visiting every ball is too slow.

## Follow-ups

The source shows no follow-up question. These are mine:

1. How many boxes can be in use, and what does that say about memory?
2. How would you answer many different ranges when every ball number is at most 100000?
3. How would you split a wide range across several workers?
4. What can overflow in a language with 32-bit integers?
5. Which cases would you test before you submit?

## Assumptions

- **Range:** Both `low` and `high` are included. A range with `low == high` holds one ball.
- **Empty range:** `low > high` raises `ValueError`.
- **Zero:** Ball 0 is allowed and goes into box 0.
- **Negative numbers:** A negative ball number raises `ValueError`.
- **Input types:** A value that is not an integer raises `ValueError`. A boolean counts as a non-integer here.
- **Ties:** A tie does not change the base answer, because only the count is returned. Variant 1 returns the smallest tied box number.
- **Digit sum:** The digits are added once. The sum is not reduced again to a single digit, so ball 99 goes into box 18.
- **Base:** In variant 2, a base that is not an integer or is below 2 raises `ValueError`. A digit may be larger than 9, so digit 15 in base 16 adds 15.
