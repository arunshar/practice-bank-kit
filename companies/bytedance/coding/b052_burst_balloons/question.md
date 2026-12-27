# b052: Best order for bursting a row of balloons

**Kind:** coding. **Topic:** dynamic programming on sequences, knapsack and intervals. **Roles:** SWE (TikTok infrastructure). **Level:** untagged. **Round:** second coding question of a four-round loop. **Reported month:** Oct 2026. **Mentions:** 1. **Difficulty:** hard.

**Source:** a reported ByteDance interview (Oct 2026). The candidate's report named this question only by a sound-alike code. The source read that code as LeetCode 312, and a trend table row also names LeetCode 312. The hints and test cases were not available. The rules, the limits and the one source example below therefore come from that standard problem. The report does not confirm that the interviewer used the same wording.

## Problem

You have `n` balloons in a row, and each balloon has a number on it. You burst them one at a time until none are left, and you choose the order.

A burst pays coins. The payment is the balloon's own number multiplied by the numbers on its closest unburst neighbors, one on the left and one on the right. If one side has no balloon left, use 1 for that side. After the burst the row closes up, so the two neighbors are now next to each other.

Return the largest total number of coins that any order can earn.

**Input:** The first line has `n`. The second line has the `n` numbers from left to right.

**Output:** Print the largest total.

Write `max_coins(nums)`, which returns the total, and `solve_text(text)`, which handles the text form.

## Examples

This example comes from the source:

| Numbers | Output |
|---|---|
| `[3, 1, 5, 8]` | `167` |

I worked out one order that reaches it. Burst 1, then 5, then 3, then 8. The payments are 3 x 1 x 5 = 15, then 3 x 5 x 8 = 120, then 1 x 3 x 8 = 24, then 1 x 8 x 1 = 8.

I wrote these examples:

| Numbers | Output | Reason |
|---|---|---|
| `[1, 5]` | `10` | Burst 1 first for 1 x 1 x 5 = 5, and then 5 for 5. |
| `[7]` | `7` | Both sides are missing, so the payment is 1 x 7 x 1. |
| `[2, 3, 2]` | `18` | Burst the middle balloon first for 12, and then the others for 4 and 2. |
| `[1, 2, 3]` | `12` | Burst 2 for 6, then 1 for 3, then 3 for 3. |
| `[4, 0, 5]` | `25` | Burst 0 for nothing, then 4 for 20, then 5 for 5. |
| `[0, 0, 0]` | `0` | Every payment has a factor of 0. |

## Constraints

- `1 <= n <= 300`
- `0 <= nums[i] <= 100`

The source took both limits from the standard problem.

## Variants

The source shows no variant, and I did not add one.

## Follow-ups

The source shows no follow-up. I wrote all of these for practice.

1. Return one order that earns the most coins, in addition to the total. Write `best_burst_order(nums) -> (total, order)`. Also write `coins_for_order(nums, order)`, which plays a given order and returns the coins that it earns.
2. Why is it hard to split the problem on the balloon that bursts first?
3. Does a greedy rule work, such as smallest number first or most coins now?
4. Would you write this top-down with recursion or bottom-up with a table?
5. What can you do with balloons that show 0, and what changes if numbers can be negative?
6. Can you make it faster than cubic time for a much longer row?

## Assumptions

1. **The question itself:** I use the rules of LeetCode 312, because the source made that match. In the interview, confirm the payment rule first.
2. **All balloons must burst:** Stopping early is not offered. With non-negative numbers it would never earn more, because every payment is at least 0.
3. **Neighbors:** A neighbor is the closest unburst balloon on that side, so burst balloons do not count. The missing side counts as 1, and that 1 cannot be burst.
4. **Payment:** The product includes the number on the burst balloon itself, along with its two neighbors.
5. **Zeros:** A balloon with 0 is a real balloon. It pays 0, and it makes its neighbors' payments 0 while it is still there.
6. **Empty row:** `max_coins([])` returns 0. The constraints exclude this case, but the text reader also accepts `n = 0`.
7. **Ties:** Several orders can earn the same total. Follow-up 1 may return any of them, and the tests accept each one.
8. **Positions:** An order lists 0-based positions in the original row. It must hold each position exactly once. A negative, repeated, missing or too large position raises `ValueError`.
9. **Input checks:** A negative number, a float, a boolean or a string raises `ValueError`. The text reader accepts only the digits 0 to 9, and the number of values must equal `n`. It treats spaces and line breaks alike.
10. **Upper limits:** The code does not enforce 300 or 100, because it gives correct answers above them. It does not change its input.
