# n040: Assign jobs to the fewest workers with fixed tie rules

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** not tagged on the question page (one linked report is a full-time software engineer) | **Level:** not stated | **Round:** not tagged on the question page (the linked report is an onsite) | **Reported month:** Jul 2026 | **Mentions:** 1

**Source:** a reported Anthropic interview (Jul 2026). The full problem statement was available. The page showed no variant and no follow-up, and its hint and solution panels were closed.

## Problem

You receive `n` jobs. Job `i` runs for the half-open time span `[start[i], start[i] + duration[i])`. Give every job to a worker, and use as few workers as possible.

A worker runs at most one job at a time. A worker whose job ends at time `t` may take a job that starts at `t`.

Workers are numbered from 1. The assignment must follow these rules, so there is exactly one correct answer:

1. Handle jobs in order of increasing start time. Jobs with the same start keep their input order.
2. Before you place a job, mark as free every worker whose job ends at or before that job's start.
3. If several workers are free, pick the one with the smallest ID.
4. If no worker is free, add a new worker with the next ID.

**Input text:** The first line holds `n`. Each of the next `n` lines holds `start duration`.

**Output text:** The first line holds the number of workers. The next `n` lines hold the worker ID of each job, in input order.

Write these two functions. `jobs` is a list of `(start, duration)` pairs. The function signatures are my choice, because the source asks for a program that reads and prints text.

```python
def assign_jobs(jobs) -> tuple[int, list[int]]: ...   # (worker count, worker ID per job)
def solve(text: str) -> str: ...                      # input text to output text
```

## Examples

Both examples come from the source.

Example 1:

```
Input
4
1030 30
1040 20
1060 10
1060 20

Output
2
1
2
1
2
```

Example 2:

```
Input
1
1030 30

Output
1
1
```

I wrote these examples for this bank.

| `jobs` | Result | Reason |
|---|---|---|
| `[(5, 5), (0, 5)]` | `(1, [1, 1])` | The second job runs first, and it ends exactly when the first job starts. |
| `[(0, 10), (0, 3), (3, 1)]` | `(2, [1, 2, 2])` | Equal starts keep input order. Worker 2 is free at time 3. |
| `[(0, 9), (1, 1), (2, 1), (10, 1)]` | `(2, [1, 2, 2, 1])` | At time 10 both workers are free, so the smaller ID wins. |

## Constraints

These limits come from the source.

- $1 \le n \le 200{,}000$
- $0 \le start[i] \le 10^9$
- $1 \le duration[i] \le 10^9$

## Variants

The source shows no variant. The page only names two similar public problems, LeetCode 253 and LeetCode 2402. I added these variants.

1. **Count only:** Return just the smallest number of workers. Write `min_workers(jobs)`.
2. **Jobs arrive one at a time:** Jobs reach you in order of start time, and each one needs a worker ID at once. Write a class `WorkerPool` with `assign(start, duration)` and a `worker_count` property.
3. **Fixed number of workers:** You have `num_workers` workers. If all are busy, the job waits for the first one to finish and keeps its duration. If several finish then, it takes the smallest ID. Waiting jobs go in order of original start, then input order. Return the ID of the worker that ran the most jobs, with the smallest ID on a tie. Write `busiest_worker(jobs, num_workers)`.

## Follow-ups

The source shows no follow-up. I added these.

1. Why can no assignment use fewer workers than yours?
2. What changes if a worker needs `cooldown` time units after each job?
3. What changes if a job also occupies its end moment?
4. Can you avoid a comparison sort when start times are bounded?
5. The job file does not fit in memory. What do you do?

## Assumptions

- **Plain integers:** Times are plain integers. The value `1030 + 30` is `1060`, and it is not read as a clock time.
- **Touching jobs:** A job that ends at `t` and a job that starts at `t` can share a worker. The source states this.
- **Zero length:** A duration below 1 raises `ValueError`, and so does a negative start. The source limits require both.
- **Upper limits:** The code does not reject values above the source limits.
- **Types:** Each job must be a pair of integers. `True` and `1.0` raise `ValueError`.
- **No jobs:** The source requires $n \ge 1$. The code still accepts an empty list and returns `(0, [])`, and the text `0` gives `0`.
- **Text format:** Tokens may be separated by any whitespace. Each token must use only the digits `0` to `9`. A wrong token count or empty text raises `ValueError`.
- **Output text:** Lines are joined with a newline, and there is no trailing newline.
- **Arrival order:** In `WorkerPool`, a start earlier than the previous accepted start raises `ValueError`. A rejected call changes nothing.
- **Number of workers:** `num_workers` must be an integer of at least 1. With no jobs, `busiest_worker` returns 1.
