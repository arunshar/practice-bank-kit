# h023: Maximum profit from non-overlapping jobs

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged, with a senior-staff follow-up | **Round:** onsite coding, 45 minutes (the source also names a phone screen warmup) | **Reported:** Feb 2026 (last asked) and Nov 2025 | **Mentions:** 2 | **Frequency:** low

**Source:** a reported Airbnb interview (Feb 2026). The source gives the job format, the touching rule, one worked input, the edge cases and the senior-staff follow-up. The function names, the limits and the parts marked as ours come from the bank. The source suggests a target of under 20 minutes for the base problem. It says that the question is often paired with the split stay question (h007) or the refund question (h020) in the same loop.

## Problem

You have a list of jobs. Each job is a tuple `(start, end, profit)`. You can work on only one job at a time, and a job pays its profit only when you do all of it. Choose a set of jobs in which no two overlap, so that the total profit is as large as possible. Return that total.

```python
def max_profit(jobs: Sequence[tuple[int, int, int]]) -> int
```

A job that starts at the exact moment when another one ends does not overlap it. The source states this rule, and it still expects you to ask about it.

## Examples

The first example comes from the source. The others are ours.

| Jobs | Result | Reason |
|---|---|---|
| `[(1, 3, 50), (2, 5, 20), (3, 10, 100), (6, 19, 200)]` | `250` | The first and last jobs pay 50 + 200. The first and third pay 150. |
| `[(1, 4, 30), (3, 6, 45), (4, 7, 25), (6, 9, 20)]` | `65` | The second and fourth jobs pay 45 + 20. The first and third pay only 55. |
| `[(0, 10, 90), (0, 4, 30), (4, 8, 40), (8, 10, 15)]` | `90` | The one long job beats the three short ones, which pay 85. |
| `[(5, 6, 3), (2, 5, 8)]` | `11` | The jobs touch at time 5, so both fit. The input is not sorted. |
| `[(1, 5, 10), (1, 5, 12)]` | `12` | Equal times overlap, so only one fits. |
| `[(2, 4, 7), (2, 4, 7), (2, 4, 7)]` | `7` | All jobs are identical, so only one of them fits. |
| `[]` | `0` | There is nothing to do. |

## Constraints

The source shows no limits. We plan for these:

- There are up to 100,000 jobs.
- Times and profits are integers, and times can be as large as $10^9$.
- `start < end` holds for every job.
- The input can be in any order.

## Variants

Variant 5 belongs to the reported senior-staff follow-up. The other variants are ours. Each one has code and tests.

1. **Return the schedule:** `best_schedule(jobs)` returns the best profit and the positions of the chosen jobs in the input list, ordered by start time.
2. **Break between jobs:** `max_profit_with_gap(jobs, gap)` needs at least `gap` time units between the end of one chosen job and the start of the next. A cleaning period between two stays is an example.
3. **At most k jobs:** `max_profit_at_most_k(jobs, k)` lets you choose no more than `k` jobs.
4. **Several workers:** `max_profit_with_workers(jobs, workers)` has `workers` identical people. Each person does one job at a time, and each job is done at most once. Return the best total profit.
5. **Small time range (reported):** `max_profit_in_horizon(jobs, horizon)` promises that every time is between 0 and `horizon`, and that `horizon` is not much larger than the number of jobs. Return the same answer as the base problem.
6. **Jobs that arrive one by one:** `ProfitTracker().add(start, end, profit)` receives jobs in order of end time and returns the best profit over all jobs so far.

## Follow-ups

The first follow-up is the reported one from the senior-staff round, and the source says that several candidates were pushed on it. The source also wants a one-sentence answer to the greedy question in number 6. The others are ours.

1. Can you beat the running time of your solution in general? Can you beat it under a stronger assumption about the input?
2. How do you return the chosen jobs, and what do you do when several schedules tie?
3. What changes when you have several workers? Does it help to run the one-worker solution again on the jobs that are left?
4. What changes when jobs arrive over time, first in order of end time and then in any order?
5. What do you do when the jobs do not fit in the memory of one machine?
6. Why does it fail to always take the job that ends first? Answer in one sentence. When does that choice work?
7. How would you test this code?

## Assumptions

1. **Touching jobs:** A job that ends at `t` and a job that starts at `t` do not overlap. The source states this rule.
2. **Zero-length jobs:** A job with `start >= end` raises `ValueError`.
3. **Empty choice:** Doing nothing is allowed and pays 0. The answer is therefore never negative.
4. **Profits of zero or less:** They are valid input. Such a job never raises the total. `best_schedule` never lists one.
5. **Types:** Times and profits must be integers, and `bool` is refused. A wrong type or a tuple of the wrong length raises `ValueError`. Negative times are allowed, except in Variant 5.
6. **Ties:** `best_schedule` may return any schedule with the best profit.
7. **Gap rule:** A break of exactly `gap` is long enough. `gap = 0` gives the base problem, and a negative `gap` raises `ValueError`.
8. **Limits:** `k = 0` and `workers = 0` give 0. Negative values raise `ValueError`.
9. **Time range:** In Variant 5, a time below 0 or above `horizon` raises `ValueError`.
10. **Arrival order:** In Variant 6, equal end times are allowed. An end time earlier than the previous one raises `ValueError`, and a refused job leaves the tracker unchanged.
