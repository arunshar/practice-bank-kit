# c001: Best pay after changing at most k days off into workdays

**Kind:** coding (topic heaps, top-k, intervals and sweep line). **Roles:** SWE, quant SWE and SDE. **Level:** new grad and intern. **Round:** online assessment on HackerRank, 75 minutes shared with c002. **Reported month:** Aug and Sep 2026. **Mentions:** 6. **Source:** a reported Citadel interview (Aug 2026, Sep 2026).

## Problem

An employee has a plan for the next `n` days. The plan is a string of `n` characters, where `1` is a workday and `0` is a day off.

- Each workday pays a fixed `wage`.
- A workday also pays a fixed `bonus` when the day right before it is a workday.
- You may change at most `k` days off into workdays.
- You may not change a workday into a day off.

Return the largest total pay that the employee can reach.

Write `max_earnings(schedule, k, wage, bonus)`, which returns that number.

Candidates said that the problem is not very hard, but the hidden tests were strict about running time.

## Examples

The first two examples come from the source. The other three are additions for this bank.

| # | schedule | k | wage | bonus | answer | origin |
|---|---|---|---|---|---|---|
| 1 | `10101` | 1 | 10 | 5 | 50 | source |
| 2 | `10001` | 1 | 10 | 5 | 35 | source |
| 3 | `000` | 2 | 10 | 5 | 25 | added |
| 4 | `1101` | 0 | 10 | 5 | 35 | added |
| 5 | `11110011110101` | 2 | 10 | 5 | 170 | added |

In example 1, changing either day off gives 4 workdays, and 2 of them follow a workday. The pay is 4 * 10 + 2 * 5 = 50.

In example 2, one change gives 3 workdays, and at most 1 of them follows a workday. The pay is 3 * 10 + 1 * 5 = 35.

## Constraints

- `1 <= n <= 200000`
- `0 <= k <= n`
- `0 <= wage, bonus <= 10^9`
- `schedule` has length `n` and holds only `0` and `1`.

## Variants

1. **Input layout A (source):** The test gives three lines, which are `n k`, then `wage bonus`, then the schedule. Example 1 arrives as `5 1`, `10 5` and `10101`.
2. **Input layout B (source):** The test gives two lines, which are `n k daily_pay bonus`, then the schedule. Example 2 arrives as `5 1 10 5` and `10001`. Here `daily_pay` is another name for the wage.

Write `solve(text)`, which reads one test in either layout and returns the answer.

## Follow-ups

The source shows no follow-ups. These are additions for practice.

1. **Show the plan:** Return one changed schedule that reaches the largest pay. Write `best_schedule(schedule, k)`.
2. **Every k:** Return the answers for all `k` from 0 to `n` for one schedule. Write `earnings_for_every_k(schedule, wage, bonus)`.
3. **Different wages:** Day `i` now pays `wages[i]`. Write `max_earnings_varied_wages(schedule, k, wages, bonus)`. Inputs are small enough here for `n * k` steps.
4. **C++:** Which integer type do you need, and why?
5. **Negative bonus:** What changes if two workdays in a row lower the pay?

## Assumptions

- **Source detail:** Two full reports gave the statement. The other mentions came from a trend summary and from titles, so they add no rules. The hints and hidden tests were not visible.
- **At most k:** Using fewer than `k` changes is legal. When `k` is larger than the number of days off, the extra changes go unused.
- **First day:** Day 1 has no day before it in the plan, so it never pays a bonus.
- **Bonus test:** The bonus looks at the final schedule, so a changed day counts as a workday for itself and for the next day.
- **Edges:** The plan does not wrap around. The last day and the first day are not neighbors.
- **Ties:** Several schedules can reach the same pay. `max_earnings` returns only the number, and `best_schedule` may return any of them. That schedule must be best for every non-negative wage and bonus.
- **No workdays:** The pay is 0 when the final schedule has no workday.
- **Bad input:** An empty schedule, a character other than ASCII `0` and `1`, a `k` outside `0..n`, or a negative wage or bonus raises `ValueError`. In `max_earnings_varied_wages`, `wages` must have exactly one entry per day, and any other length or a negative entry raises `ValueError`. The upper limits on `n`, `wage` and `bonus` are not checked.
- **Bad text:** `solve` raises `ValueError` when the field count is not five, when a number has a character other than the ASCII digits, or when `n` differs from the schedule length. Any whitespace may separate the fields, so the two layouts read the same way.
