# a130: Task Scheduler with a cooldown

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: untagged | level: untagged | round: untagged | reported month: untagged | mentions: 1 (a default count) | difficulty: untagged

**Source:** a reported Amazon interview (undated). Only the title "Task Scheduler" was available. The statement below follows the standard form of the well-known problem with that name, and the source does not confirm any detail of it. The version with run times and cancellation is a separate question, a078.

## Problem

One processor must run a list of tasks. Each task is given by a label, such as `"X"`, and tasks with the same label are the same kind of work. Every task takes exactly one time unit. You may run the tasks in any order.

After the processor runs a task, it must wait before it runs that label again. At least `n` full time units must lie between two runs of the same label. The processor can run other labels during those units, or it can stay idle.

Return the smallest number of time units in which all tasks can finish. Idle units before the last task count toward the total.

Write this function:

```text
least_time(tasks: Sequence[str], n: int) -> int
```

## Examples

The source shows no examples. All of these are mine. In the timelines, `_` is an idle unit.

| `tasks` | `n` | Result | One best timeline |
|---|---|---|---|
| `X X X Y Y` | 2 | `7` | `X Y _ X Y _ X` |
| `X X Y Y Z Z` | 2 | `6` | `X Y Z X Y Z` |
| `P P Q R S T` | 2 | `6` | `P Q R P S T` |
| `X X X X` | 3 | `13` | `X _ _ _ X _ _ _ X _ _ _ X` |
| `X X X` | 0 | `3` | `X X X` |
| `X` | 100 | `1` | `X` |
| no tasks | 5 | `0` | empty |

## Constraints

The source gives no limits. These are my working limits:

- There are between 0 and 200,000 tasks.
- `n` is between 0 and 1,000,000,000.
- A label is any non-empty string, and the number of different labels is not fixed.
- The input list is only read and never changed.

## Variants

The source shows no variants. These three are mine, and all are common extensions of the problem.

1. **Return the timeline:** Write `build_schedule(tasks: Sequence[str], n: int) -> list[str | None]`. Entry `t` is the label that runs in unit `t`, or `None` when the processor is idle. The list must have the smallest possible length. Any best timeline is accepted.
2. **Fixed order:** Write `least_time_in_order(tasks: Sequence[str], n: int) -> int`. The tasks must now run in the given order, and only idle units may be added. For example, `X Y Y X` with `n = 2` gives `6`, from `X Y _ _ Y X`. The free order needs only `5`.
3. **Several workers:** Write `least_time_with_workers(tasks: Sequence[str], n: int, workers: int) -> int`. Up to `workers` tasks can run in the same unit. The cooldown is shared, so it applies to a label on all workers together. For example, `X X Y Y Z Z` with `n = 2` and 2 workers gives `5`.

## Follow-ups

The source shows no follow-ups. These are mine, and an interviewer could reasonably ask them.

1. Can you find the answer without walking through the timeline unit by unit?
2. How do you tell whether the tasks can run with no idle unit at all?
3. What changes if each label has its own cooldown?
4. What changes if tasks arrive while the processor is running?
5. What changes if tasks take different amounts of time?
6. How would you test this function?

## Assumptions

- **Meaning of the gap:** `n` counts the units strictly between two runs. If a label runs in unit `t`, it can run again in unit `t + n + 1` or later. A gap of exactly `n` units is allowed.
- **Zero cooldown:** With `n = 0`, the same label may run in neighboring units.
- **End of the timeline:** The clock stops when the last task finishes. No cooldown is added after it.
- **Order:** The base problem allows any order. Only the second variant fixes the order.
- **Labels:** Labels are compared exactly, so `x` and `X` differ. A plain string such as `"XXY"` also works as input, and each character is one label.
- **Empty input:** No tasks need `0` units, and the timeline is an empty list.
- **Ties:** Several best timelines can exist, and any of them is correct.
- **Workers:** One label can never run on two workers in the same unit, even with `n = 0`. Two runs of a label are always at least `n + 1` units apart.
- **Bad input:** A label that is not a non-empty string raises `ValueError`. So does an `n` that is negative or not an integer, and so does a `workers` value that is below 1 or not an integer. Booleans do not count as integers.
- **Timeline size:** `build_schedule` returns one entry per unit, so I use it only when the answer itself fits in memory.
