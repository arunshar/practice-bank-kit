# q020: Order of tasks on a single-threaded CPU

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Roblox interview (month untagged). Only a one-line summary was available, and it names LeetCode 1834. The summary gives the selection rule and the tie rule. The remaining details follow the standard form of that public problem. This bank wrote every example, variant and follow-up below.

## Problem

A computer has one CPU, and the CPU works on one task at a time. You get a list `tasks`. Entry `i` is a pair `[enqueue_time, processing_time]`. Task `i` becomes available at `enqueue_time`, and it needs `processing_time` units of CPU time.

The CPU follows these rules:

- When it is free and at least one task is available, it starts the available task with the smallest processing time.
- When several available tasks share that processing time, it starts the one with the smallest index in the original list.
- When it is free and no task is available, it stays idle until the next task arrives.
- When it has started a task, it runs that task to the end without a break.
- When it finishes a task, it can start the next one at the same moment.

Write `get_order(tasks)`. It returns the list of task indices in the order in which the CPU runs them.

## Examples

The source gives no example. All four examples were written for this bank.

**Example 1:** Shorter tasks wait for a long one, and two of them tie.

- Input: `tasks = [[0, 6], [1, 4], [2, 2], [3, 2]]`
- Output: `[0, 2, 3, 1]`
- Task 0 is alone at time 0, so it runs from 0 to 6. The other three are then available. Tasks 2 and 3 both need 2 units, so the smaller index goes first.

**Example 2:** The input is not in time order, and the CPU is idle twice.

- Input: `tasks = [[10, 3], [2, 5], [10, 1]]`
- Output: `[1, 2, 0]`
- The CPU is idle until time 2. Task 1 runs from 2 to 7. The CPU is idle again until time 10, and then the shorter of the two new tasks starts.

**Example 3:** A task arrives at the exact moment when another one finishes.

- Input: `tasks = [[0, 3], [1, 5], [3, 1]]`
- Output: `[0, 2, 1]`
- Task 0 finishes at time 3. Task 2 arrives at time 3, so it takes part in that choice and wins it.

**Example 4:** Every task is the same.

- Input: `tasks = [[4, 2], [4, 2], [4, 2]]`
- Output: `[0, 1, 2]`

## Constraints

The source gives no limits. This bank uses the limits of the standard form as a guide:

- There are up to $10^5$ tasks.
- An enqueue time is an integer from 0 to $10^9$. The code accepts larger values.
- A processing time is an integer from 1 to $10^9$. The code accepts larger values.

## Variants

The source describes no variant. This bank adds three.

1. **Timeline:** `get_schedule(tasks)` follows the same rules. It returns a list of `(index, start, finish)` in execution order. Example 1 gives `[(0, 0, 6), (2, 6, 8), (3, 8, 10), (1, 10, 14)]`.
2. **Interruption allowed:** `get_preemptive_segments(tasks)` lets a newly arrived task interrupt the running one. This happens only when the new task needs strictly less time than the running task still needs. The paused task keeps its progress and waits with the others. A free CPU picks the task with the least time left, and ties go to the smaller index. The function returns the uninterrupted runs as `(index, start, end)` in time order. Example 1 gives `[(0, 0, 1), (1, 1, 2), (2, 2, 4), (3, 4, 6), (1, 6, 9), (0, 9, 14)]`.
3. **Several CPUs:** `get_multi_cpu_schedule(tasks, cpu_count)` uses CPUs numbered from 0 that share one pool of available tasks. No task is interrupted. When several CPUs are free, the best task goes to the smallest CPU number, and then the next best task is placed. The function returns `(index, cpu, start, finish)` in the order of placement. Example 1 with two CPUs gives `[(0, 0, 0, 6), (1, 1, 1, 5), (2, 1, 5, 7), (3, 0, 6, 8)]`.

## Follow-ups

This bank wrote all of these.

1. The list of tasks is not known in advance, and tasks arrive while the CPU works. What changes?
2. Can a task wait forever? How would you prevent that?
3. Does this rule give the smallest average waiting time?
4. Does the order of the tasks change the time at which the CPU finishes all the work?
5. What could go wrong with the clock value in C++ or Java?
6. How would you test this?

## Assumptions

- **Idle time:** The source does not mention it. The CPU waits for the next arrival, as in the standard form.
- **No interruption:** The source does not mention it. A started task runs to its end in the base problem, as in the standard form.
- **Touching times:** A task that arrives at time `t` is available for a choice made at time `t`. This includes the moment when another task finishes.
- **Ties:** Equal processing times go to the smaller original index. The enqueue time does not break ties.
- **Zero length:** A processing time must be at least 1, so zero raises `ValueError`.
- **Bad input:** A negative time, a non-integer time, a Boolean, or an entry that is not a list or tuple of two values raises `ValueError`.
- **Empty input:** An empty list gives an empty result.
- **Input safety:** The functions do not change `tasks`.
- **Interruption tie:** In variant 2, the running task keeps the CPU when a new task needs exactly the time that is left. When a task finishes at the moment of an arrival, it counts as finished before the next choice.
- **CPU count:** In variant 3, `cpu_count` must be an integer of at least 1. Any other value raises `ValueError`. Every task that finishes at time `t` frees its CPU before any choice at time `t`.
