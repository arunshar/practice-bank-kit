# f021: Maximum profit in job scheduling

**Metadata:** kind coding | topic dynamic programming on sequences, knapsack and intervals | difficulty not stated | roles SWE | level not stated | round not stated | reported month not stated, counted in the May 2026 trend guide | mentions 2

**Source:** a reported Snowflake interview. Only a title, a one-line summary and a trend-guide entry were available. The summary says only that $n$ jobs come as three arrays named `startTime`, `endTime` and `profit`. The guide matches the question to the public problem LC 1235, so the rules and limits below follow the standard form of that problem. The function names are my choices.

## Problem

You run one machine and you receive a list of $n$ job offers. Offer `i` occupies the machine from `start_time[i]` to `end_time[i]` and pays `profit[i]` when you accept it. An accepted job runs for its whole time range, and the machine runs one job at a time. You may decline any offer.

Write `max_profit(start_time, end_time, profit)`. It returns the largest total pay of any set of accepted jobs in which no two jobs overlap. A job may start at the exact moment when another job ends. The offers arrive in no particular order.

## Examples

The source shows no examples. All of these are mine.

| start_time | end_time | profit | Result | Reason |
|---|---|---|---|---|
| `[1, 2, 4, 6]` | `[4, 5, 6, 8]` | `[30, 60, 40, 20]` | `90` | Jobs 0, 2 and 3 touch at times 4 and 6, and they pay 30 + 40 + 20. |
| `[1, 1, 4, 7]` | `[10, 4, 7, 10]` | `[100, 40, 40, 40]` | `120` | Three small jobs beat the single best paid job. |
| `[1, 1, 1]` | `[2, 3, 4]` | `[5, 6, 4]` | `6` | All jobs overlap, so you accept the best one. |
| `[5]` | `[9]` | `[7]` | `7` | There is only one job. |
| `[]` | `[]` | `[]` | `0` | There are no jobs. |

## Constraints

These limits come from the standard form. The source page does not show them.

- $1 \le n \le 50{,}000$
- $1 \le$ `start_time[i]` $<$ `end_time[i]` $\le 10^9$
- $1 \le$ `profit[i]` $\le 10^4$
- The three arrays have the same length, and all values are integers.

## Variants

The source shows no variants for this question. Variant 3 comes from a related question in this bank, and the others are mine.

1. **Return the jobs:** Write `chosen_jobs(start_time, end_time, profit)`. It returns the input indices of one best set, in order of start time. The first example gives `[0, 2, 3]`.
2. **Rest time between jobs:** Write `max_profit_with_rest(start_time, end_time, profit, rest)`. The machine must stay idle for at least `rest` time units after each accepted job before the next one starts. The first example with `rest = 1` gives `80`. With integer times, `rest = 1` is the same as forbidding jobs that touch.
3. **At most K jobs:** Write `max_profit_with_limit(start_time, end_time, profit, limit)`. You may accept at most `limit` jobs. The first example gives `60` for `limit = 1` and `80` for `limit = 2`. Question f019 reports this version, and its page warns that the interviewer may remove the limit during the round, which gives the base problem.
4. **Jobs that arrive one at a time:** Write a class `JobStream` with a method `add(start, end, profit)`. Jobs arrive in order of end time, with ties allowed. Each call returns the best total for all jobs seen so far. The first example gives `30`, `60`, `70`, `90`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Why does accepting jobs greedily by pay, or by pay per unit of time, fail?
2. What changes when every job pays the same amount?
3. What changes when all times are small integers, for example at most $10^6$?
4. What do you do when the job list is too large for memory?
5. What changes when you have $m$ identical machines?
6. What happens when a job may have a negative profit?

## Assumptions

- **Touching jobs:** A job that starts exactly when another one ends does not overlap it. The source does not state this, so confirm it with the interviewer.
- **Zero-length jobs:** A job must have `start < end`. A job with `start >= end` raises `ValueError`.
- **Empty input:** Three empty arrays return `0`, or `[]` for `chosen_jobs`.
- **Array lengths:** Arrays of different lengths raise `ValueError`.
- **Profit range:** A negative profit raises `ValueError`. A profit of zero is accepted, although the standard limits start at 1.
- **Upper limits:** The code does not enforce the upper limits on $n$, times or profits. It also accepts start times below 1, because nothing depends on them being positive.
- **Ties between best sets:** `chosen_jobs` may return any best set. A test must check that the set is valid and has the best total.
- **Rest time:** `rest` is an integer of at least 0, and a negative value raises `ValueError`. A next job may start exactly at `end + rest`.
- **Limit:** `limit` is an integer of at least 0. A limit of 0 returns `0`, a limit above $n$ has no effect, and a negative limit raises `ValueError`.
- **Stream order:** `add` raises `ValueError` when a job ends earlier than the previous job did. A rejected job leaves the stream unchanged.
