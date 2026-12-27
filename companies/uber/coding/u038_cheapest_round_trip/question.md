# u038: Cheapest round trip with a minimum stay

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium or lower, according to the report
- **Roles:** SWE
- **Level:** not given
- **Round:** onsite round 4 with the hiring manager, in the coding half
- **Reported month:** Aug 2026
- **Mentions:** 1 between May and Oct 2026
- **Source:** a reported Uber interview (Aug 2026)

**What the source holds:** One experience report describes the question and its two follow-ups. A question page adds the general form with a minimum stay, the input layout, the limits, one worked example and a solution. The source gave no test cases.

## Problem

You have two lists of daily ticket prices that cover the same $n$ days, numbered from 0. `outbound[i]` is the price of flying out on day $i$. `inbound[j]` is the price of flying home on day $j$.

A trip uses one outbound ticket and one return ticket. The return day must come strictly after the departure day. In the general form, a whole number `gap` of at least 1 sets the minimum stay, so a trip is legal only when $j \ge i + gap$. The basic question is the case `gap = 1`.

Write `cheapest_round_trip(outbound, inbound, gap=1)`. It returns the lowest value of `outbound[i] + inbound[j]` over all legal trips, or `-1` when no legal trip exists.

Also write `cheapest_round_trip_baseline` with the same contract. This is the simple first version, and any running time is accepted.

The question page also gives a text layout. The first line holds `n gap`, the second holds the $n$ outbound prices, and the third holds the $n$ return prices. Write `solve_text(text)`, which reads this layout and returns the answer as text.

## Examples

The first row comes from the source. The other rows are mine.

| `outbound` | `inbound` | `gap` | Result | Reason |
|---|---|---|---|---|
| `[5, 4, 8, 3, 7]` | `[6, 8, 9, 7, 9]` | 1 | 11 | Leave on day 1 for 4 and return on day 3 for 7. |
| `[5, 4, 8, 3, 7]` | `[6, 8, 9, 7, 9]` | 3 | 12 | Leave on day 0 for 5 and return on day 3 for 7. |
| `[5, 4, 8, 3, 7]` | `[6, 8, 9, 7, 9]` | 4 | 14 | Only days 0 and 4 are far enough apart. |
| `[5, 4, 8, 3, 7]` | `[6, 8, 9, 7, 9]` | 5 | -1 | No two days are 5 days apart. |
| `[8, 6, 1]` | `[2, 9, 7]` | 1 | 13 | The two lowest prices, 1 and 2, are in the wrong order. |
| `[9, 1, 9]` | `[9, 1, 9]` | 1 | 10 | Both prices of 1 fall on the same day, so they cannot be combined. |

## Constraints

These limits come from the source.

- $2 \le n \le 2 \cdot 10^5$
- $1 \le gap < n$
- $1 \le$ every price $\le 10^9$

## Variants

1. **Stay of at least 3 days:** The interviewer asked for this change. It is the general form with `gap = 3`.
2. **Return the days, with an optional longest stay:** This variant is mine. Write `cheapest_trip_days(outbound, inbound, min_stay=1, max_stay=None)`. It returns the day pair `(i, j)` of a cheapest trip whose stay `j - i` lies from `min_stay` to `max_stay`, with both ends included. `None` for `max_stay` means no upper limit. Ties go to the earliest departure, and then to the latest return for that departure. It returns `None` when no trip is legal. For the source lists, the default limits give `(1, 3)`, and a stay of exactly 1 day gives `(3, 4)`.

The question page also names Best Sightseeing Pair as a related problem.

## Follow-ups

These two come from the source:

1. Your double loop takes $O(n^2)$ time. How do you improve it?
2. What changes if the two dates must be at least 3 days apart?

These are mine:

3. Can you avoid an extra array?
4. What changes if the prices arrive one day at a time?
5. What would you do if single prices change often and the answer is needed after each change?
6. How is this related to Best Sightseeing Pair?

## Assumptions

- **Same-day return:** It is not allowed. The report describes a departure day that is earlier than the return day, and the question page says $i < j$. The candidate's own explanation once wrote $j \ge i$, and I treat that as a slip.
- **Touching rule:** A stay of exactly `gap` days is legal.
- **Zero-length stay:** A `gap` or `min_stay` of 0 raises `ValueError`, because the source requires at least 1.
- **No legal trip:** `cheapest_round_trip` returns `-1`. The stated limits rule this case out, but the statement still defines it. A `gap` of $n$ or more, a single day and empty lists all give `-1`.
- **Prices:** Every price is a plain integer of at least 1, so `-1` can never be a real total. A lower price, a float or a boolean raises `ValueError`. The code does not enforce the upper limits on $n$ and on the prices.
- **Length rule:** Lists of different lengths raise `ValueError`.
- **Ties:** Ties do not affect the lowest total. They matter only in the second variant, which states its own rule.
- **Text layout:** Any whitespace separates numbers, so line breaks are not checked. A number may use only the digits 0 to 9. A wrong count of prices raises `ValueError`.
- **Input lists:** No function changes the caller's lists.
