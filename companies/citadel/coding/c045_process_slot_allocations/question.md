# c045: Count allocations with no process twice in a row

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE campus | **Level:** campus | **Round:** online assessment on HackerRank, 75 min | **Reported:** month not stated | **Mentions:** 1

**Source:** a reported Citadel interview (month not stated). Only a short summary was available, and its last sentence was cut off. The summary gave the task and the modulus. It showed no examples, input limits, variants or follow-ups. The source rates the question as easy.

## Problem

A machine has `n_intervals` time slots in a row. You also have `n_processes` different processes. Each slot must run exactly one process.

A process may run many times, but it may not run in two neighboring slots. Count the different schedules that follow this rule. The count can be very large, so return it modulo $10^9 + 7$.

## Examples

The source shows no examples. All of these are mine.

| `n_processes` | `n_intervals` | Result | Reason |
|---|---|---|---|
| 3 | 2 | 6 | The schedules are 12, 13, 21, 23, 31 and 32. |
| 3 | 3 | 12 | Two examples are 121 and 123. The schedule 112 is not valid. |
| 2 | 5 | 2 | Only 12121 and 21212 are valid. |
| 4 | 1 | 4 | One slot has no neighbor, so any process fits. |
| 1 | 2 | 0 | The only process would run twice in a row. |
| 5 | 1000000 | 640307626 | This is the count modulo $10^9 + 7$. |

## Constraints

The source does not show the input limits. These limits are my choice.

- **Base problem:** $0 \le$ `n_processes`, `n_intervals` $\le 10^{18}$.
- **Modulus:** The result is always from 0 to $10^9 + 6$.

The practice file asks for these functions.

- `count_allocations(n_processes, n_intervals)` solves the base problem.
- `count_circular_allocations(n_processes, n_intervals)` solves variant 1, with the same limits as the base problem.
- `count_with_run_limit(n_processes, n_intervals, max_run)` solves variant 2, with `n_intervals` up to $10^6$.
- `count_with_reserved(n_processes, reserved)` solves variant 3, with up to $10^6$ slots.

## Variants

The source shows no variants. All three are mine.

1. **Repeating cycle:** The schedule repeats forever, so the last slot is also a neighbor of the first slot. For 3 processes and 3 slots the answer is 6. For 2 processes and 3 slots it is 0.
2. **Run limit:** A process may hold up to `max_run` neighboring slots, but no more. For 2 processes, 3 slots and `max_run = 2`, the answer is 6, because only 111 and 222 fail.
3. **Reserved slots:** Some slots already have a process, and the original rule still holds. For 3 processes, `[1, None, 1]` gives 2, `[1, None, 2]` gives 1 and `[2, 2]` gives 0.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. How does your running time change when `n_intervals` grows to $10^{18}$?
2. What can go wrong with the arithmetic in C++ or Java, and how do you prevent it?
3. How does the count change when every process must run at least once?
4. How does the count change when a slot may also stay idle, and idle slots may be neighbors?
5. How would you print every valid schedule for small inputs?
6. How would you test this in an assessment that hides its test cases?

## Assumptions

- **Processes are distinct:** Swapping the names of two processes gives a different schedule unless neither of them runs.
- **Slots are full:** Every slot holds exactly one process. Idle slots appear only in follow-up 4.
- **Unused processes are fine:** A schedule does not need to use every process.
- **Zero slots:** There is one empty schedule, so the result is 1 for any `n_processes`, including 0. An assessment could expect 0 here, so ask.
- **Zero processes:** The result is 0 when there is at least one slot.
- **Bad input:** A negative count raises `ValueError`. So does a count, a `max_run` or a reserved label that is not an integer, and a Boolean is not accepted as an integer.
- **Neighbors:** Two slots are neighbors when their positions differ by exactly 1. The same process may run again after a gap of one slot.
- **Cycle of one slot:** One slot has no neighboring pair, so the result is `n_processes`. A cycle of two slots has one neighboring pair.
- **Run limit:** A run of exactly `max_run` slots is allowed. A `max_run` below 1 raises `ValueError`, even with zero slots. A `max_run` above `n_intervals` is legal.
- **Reserved labels:** Labels run from 1 to `n_processes`, and any other label raises `ValueError`. This check covers the whole list before counting starts. Two equal reservations in neighboring slots are legal input, and the result is 0.
