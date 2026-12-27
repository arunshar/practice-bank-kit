# q052: Phone batteries used in a fixed cycle until a usage target

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Difficulty:** medium. **Roles:** SWE. **Level:** not tagged. **Round:** online assessment, the first of two coding tasks in 50 minutes (the stage tag says phone screen). **Reported month:** Aug 2025. **Mentions:** 1.

This is a reported Roblox interview (Aug 2025).

## Problem

A phone has no charge, and you need it to be in use for `t` minutes in total. You have `n` spare batteries, numbered `0` to `n-1`. All of them are full at the start.

- Battery `i` powers the phone for `capacity[i]` minutes.
- After battery `i` is completely empty, it needs `recharge[i]` minutes of real time before it is full again.
- You must use the batteries in the repeating order `0, 1, ..., n-1, 0, 1, ...`. You may not skip one.
- If the next battery in the order is not ready, the phone stays off until it is.
- Usage time does not grow while the phone is off. Real time does, so the other batteries keep recharging.
- A battery stays in the phone until it is empty or the phone reaches `t` minutes of usage. You may not swap it out early.

Return the indices of the batteries that were completely emptied during the `t` minutes of usage, in the order they emptied. An index can appear more than once. A battery that is only partly used when the target is reached is left out.

Signature used here: `full_drains(t, capacity, recharge) -> list[int]`.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

| # | From | t | capacity | recharge | Output |
|---|---|---|---|---|---|
| 1 | source | 10 | [3,4,2] | [5,6,8] | [0,1,2] |
| 2 | source | 10 | [5] | [5] | [0,0] |
| 3 | source | 4 | [5] | [10] | [] |
| 4 | mine | 6 | [1,1] | [0,5] | [0,1,0,1,0,1] |
| 5 | mine | 7 | [3] | [0] | [0,0] |

1. Battery 0 runs from real time 0 to 3, battery 1 from 3 to 7, and battery 2 from 7 to 9. Battery 0 has been ready since time 8. It runs for 1 more minute, which reaches the target, so that last use does not count.
2. Battery 0 runs from 0 to 5 and is ready again at 10. The phone is off from 5 to 10. The battery then runs for 5 more minutes and empties exactly at the target.
3. The phone uses only 4 of the 5 minutes, so the battery never empties.
4. The phone waits for battery 1 twice, and the target is reached at real time 14.
5. The third use lasts only 1 minute, so it does not count.

## Constraints

- `1 <= t <= 10^4`
- `1 <= len(capacity) == len(recharge) <= 10^3`
- `1 <= capacity[i] <= 10^4`
- `0 <= recharge[i] <= 10^4`

## Variants

The one-line summary of the source speaks of a looser family: choose or schedule phone activities under battery limits to get the most usable time or finished work. It gives no rules, so there is nothing exact to implement. The full statement above is the task in this bank.

## Follow-ups

The source shows no follow-ups. These two are my own practice additions.

1. Return the real time at which the phone reaches `t` minutes of usage. Signature: `finish_time(t, capacity, recharge) -> int`.
2. Now `t` can be as large as `10^15`, so the full list is too long to return. Return the number of times a battery was completely emptied, and the finish time. Signature: `drain_count_and_finish_time(t, capacity, recharge) -> tuple[int, int]`.

## Assumptions

- **Clock:** Real time starts at 0, and swapping a battery takes no time.
- **Recharge start:** A battery starts recharging at the moment it empties.
- **Ready tie:** A battery whose recharge ends exactly when its turn arrives is used at once.
- **Target tie:** A battery that empties exactly when usage reaches `t` counts as emptied.
- **Zero recharge:** A battery with `recharge[i] = 0` is ready the moment it empties.
- **Indices:** Batteries are numbered from 0.
- **Invalid input:** The functions raise `ValueError` for `t < 1`, empty lists, unequal lengths, a capacity below 1 or a negative recharge time.
- **Upper limits:** The code does not reject values above the stated limits, because follow-up 2 raises the limit on `t`.
- **Inputs:** The functions do not change the input lists.
- **Round and date:** The source text says online assessment in Aug 2025. Its header fields say phone screen and a last-asked date of 9 May 2026. This entry follows the text and records both.
