# c043: Round-robin task scheduler

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** NXT third round with live coding, 60 min | **Reported month:** not stated | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Citadel interview (month not stated). Only a title and a two-sentence summary were available. The summary says that the task was a round-robin task scheduler, that few details came out, and that several NXT loops pair one hour of coding with one hour of systems design. Everything more specific below is this bank's version, and it follows the textbook form.

## Problem

One processor has to run several tasks. Each task has a name, an arrival time and a burst, which is the total processor time that it needs. The processor runs one task at a time and gives out time in turns.

- A turn lasts at most `quantum` time units.
- A task that finishes early gives up the rest of its turn, and the next turn starts at once.
- A task that is not finished after its turn goes back to the end of the line and waits for another turn.
- The processor is idle only when no task that has arrived still needs time.

Write these two functions. `Task`, `Slice` and `Metrics` are small named tuples in the practice file.

- `round_robin(tasks, quantum)` returns the turns in the order they ran. Each turn is a `Slice(name, start, end)`.
- `task_metrics(tasks, quantum)` returns a dictionary from each name to `Metrics(completion, turnaround, waiting, response)`.
  - Completion is the time when the task finishes.
  - Turnaround is completion minus arrival.
  - Waiting is turnaround minus burst.
  - Response is the start of the first turn minus arrival.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** a task arrives at the exact moment that a turn ends.

```text
quantum = 2
tasks   = [Task("A", 0, 5), Task("B", 1, 3), Task("C", 2, 1)]     # name, arrival, burst

round_robin  -> A 0-2, B 2-4, C 4-5, A 5-7, B 7-8, A 8-9
```

C arrives at time 2, which is when A's first turn ends. C joins the line ahead of A.

| Task | Completion | Turnaround | Waiting | Response |
|---|---|---|---|---|
| A | 9 | 9 | 4 | 0 |
| B | 8 | 7 | 4 | 1 |
| C | 5 | 3 | 2 | 2 |

**Example 2:** the processor is idle for a while, and one task gets two turns in a row.

```text
quantum = 3
tasks   = [Task("A", 0, 2), Task("B", 5, 4)]

round_robin  -> A 0-2, B 5-8, B 8-9
```

**Example 3:** `round_robin([], 1)` returns `[]`, and `task_metrics([], 1)` returns `{}`.

## Constraints

The source states no limits. This bank uses the following ones.

- There are 0 to 100,000 tasks, and they may be listed in any order.
- Arrival times are integers of at least 0. Bursts and the quantum are integers of at least 1.
- Names are strings, and no two tasks share a name.
- For the base problem, the total number of turns is at most 1,000,000. Arrival times and idle gaps can be as large as $10^{15}$.

## Variants

The source shows no variants. These four were written for this bank, and the tests cover them.

- **Switch cost:** `round_robin_with_switch_cost(tasks, quantum, switch_cost)` returns the turns when the processor needs `switch_cost` time units to change from one task to a different one. With quantum 2, cost 1 and the tasks `A(0, 3)` and `B(0, 2)`, the turns are A 0-2, B 3-5, A 6-7.
- **Weights:** `weighted_round_robin(tasks, quantum, weights)` lets a task with weight $w$ use up to $w$ times `quantum` in one turn. With quantum 1, weights A = 2 and B = 1, and the tasks `A(0, 4)` and `B(0, 2)`, the turns are A 0-2, B 2-3, A 3-5, B 5-6.
- **Live scheduler:** `RoundRobinScheduler(quantum)` does not know the tasks in advance. It has `submit(name, burst)`, `cancel(name)`, `run_slice()`, the property `now`, and `len()`. A cancel must stay fast when many tasks wait.
- **Very long tasks:** `completion_times(bursts, quantum)` returns only the completion time of each task, when all of them arrive at time 0 in list order. The running time must not grow with the size of the bursts. With bursts `[5, 3, 1]` and quantum 2, the result is `[9, 8, 5]`.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. How do you choose the quantum?
2. How long can a waiting task go without a turn?
3. How does the design change with several processors?
4. A task stops in the middle of its turn to wait for a disk or the network. What do you do?
5. Some tasks are more urgent than others. How do you add priorities so that no task starves?
6. Submitters and workers are real threads. How do you make the live scheduler safe?
7. The next hour is systems design. How would you turn this into a scheduler for many users on many machines?

## Assumptions

1. **Tie at the end of a turn:** A task that arrives at the exact time a turn ends joins the line before the task whose turn just ended.
2. **Equal arrival times:** Tasks that arrive together join in input order.
3. **A new arrival never interrupts:** The current turn runs to its end.
4. **Turns are not merged:** When one task gets two turns in a row, the result has two entries. They touch, so one ends at the time the next one starts.
5. **Idle time:** An idle gap has no entry of its own.
6. **Zero-length values:** A burst or quantum of 0 raises `ValueError`, so no turn has zero length. An arrival time of 0 and a switch cost of 0 are allowed.
7. **Switch cost:** The very first turn is free. Two turns in a row for one task cost nothing. A different task pays the cost even after an idle gap, because the switch starts only when that task arrives. The next task is chosen before the switch starts, so an arrival during the switch does not change the choice. The cost has no entry in the result.
8. **Weights:** Weights are integers of at least 1. Every task needs exactly one weight, and an unknown or missing name raises `ValueError`.
9. **Live scheduler:** The clock starts at 0 and moves only inside `run_slice`. A submit happens between two turns, so the new task goes behind every waiting task, including the one whose turn just ended. `cancel` returns `False` for a name that is not waiting. A name can be used again after its task finishes or is cancelled. `run_slice` returns `None` when nothing waits.
10. **Bad input:** A number that is not an integer or is out of range, a name that is not a string, and a repeated name raise `ValueError`. A `bool` does not count as an integer.
11. **Input is not changed:** The functions do not modify their arguments.
