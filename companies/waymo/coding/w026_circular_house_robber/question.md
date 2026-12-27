# w026: House robber on a circle

**Metadata:** kind: coding | topic: dynamic programming on 1-D arrays and grids | roles: SWE | level: not stated | round: phone screen in the report summary, onsite in the trend guide | reported month: Jul 2026 | mentions: 1 | difficulty: medium

**Source:** This is a reported Waymo interview (Jul 2026). Only a short summary was available, so the interviewer's exact wording is unknown. The summary says that the problem was LeetCode 213 with no stated change. It was the only technical problem on the phone screen, and a virtual onsite came next.

**Round conflict:** The report summary (Jul 2026) places this problem on the phone screen. The Q4 2026 trend guide (dated 3 Nov 2026) says that one July onsite ran it back to back with w006 and w029. The source does not settle which is right.

## Problem

Houses stand around a closed ring. House `i` holds `nums[i]` units of money. Each house is next to the one before it and the one after it, and the last house is also next to house `0`.

You may collect the money from any set of houses, as long as no two of them are next to each other. A house gives all of its money or none of it.

**Base task:** Return the largest total that you can collect.

**Function to write:** `max_loot_circle(nums) -> int`

## Examples

Examples 1 to 3 come from the source. The reasons and the other examples were written for this bank.

| Example | nums | Answer | Reason |
|---|---|---|---|
| 1 (source) | `[2, 3, 2]` | `3` | Houses 0 and 2 are neighbors on the ring, so only one house can be used. |
| 2 (source) | `[1, 2, 3, 1]` | `4` | Houses 0 and 2 give 1 + 3. |
| 3 (source) | `[1, 2, 3]` | `3` | Every pair of houses is adjacent, so the richest house wins. |
| 4 | `[7]` | `7` | A single house has no other house next to it. |
| 5 | `[4, 9]` | `9` | The two houses are neighbors. |
| 6 | `[5, 1, 1, 5, 1, 1]` | `10` | Houses 0 and 3 give 5 + 5. |
| 7 | `[3, 4, 3, 0]` | `6` | Houses 0 and 2 beat the richest house. |

## Constraints

The source shows no limits. This bank uses the following limits, which are a choice.

- `0 <= len(nums) <= 100000`
- Every `nums[i]` is an integer with `nums[i] >= 0`.

## Variants

The source reports no variants. These three were added for practice.

1. **Straight street:** The first and last houses are no longer neighbors. Write `max_loot_row(nums) -> int`. For `[2, 3, 2]` the answer is `4`.
2. **Report the houses:** Return the chosen house indices on the ring in increasing order. Write `choose_houses_circle(nums) -> list[int]`. For `[1, 2, 3, 1]` the answer is `[0, 2]`.
3. **Wider spacing:** Two chosen houses must be more than `gap` steps apart, counted along the shorter way around the ring. Write `max_loot_circle_with_gap(nums, gap) -> int`. For `[5, 1, 1, 5, 1, 1]`, the answer is `10` with `gap = 2` and `5` with `gap = 3`.

## Follow-ups

The source reports no follow-up questions. It advises candidates to practice a spoken correctness argument and a complexity analysis, which is follow-up 1. The others were added for practice.

1. Argue aloud that your method is correct, and state its time and memory cost.
2. What changes if a house can hold a negative amount?
3. The houses arrive one at a time, and you do not know how many will come. How do you report the ring answer after each arrival?
4. The amount in one house changes often, and you need the new answer after each change. What do you store?
5. The houses now form a tree, and two houses are neighbors when an edge joins them. How does the method change?

## Assumptions

- **Empty input:** The total is `0`, and the list of chosen houses is empty.
- **One house:** The house is not its own neighbor, so it can be used.
- **Two houses:** They are neighbors, so at most one can be used.
- **Zero amounts:** A house with `0` may be chosen or skipped. Both choices are accepted in variant 2.
- **Ties:** Totals do not depend on ties. In variant 2, any valid set with the largest total is accepted.
- **Spacing rule:** The distance between houses `i` and `j` is `min(|i - j|, n - |i - j|)`. A distance equal to `gap` is not allowed, and `gap + 1` is allowed. So `gap = 1` is the base task and `gap = 0` allows every house.
- **Invalid input:** A negative amount, a negative `gap`, a boolean or any other non-integer raises `ValueError`.
- **Input safety:** The functions do not change the input list.
- **Round length:** The source does not state the length of the round. Its practice advice mentions a 45 minute limit, so use 45 minutes for a drill.
