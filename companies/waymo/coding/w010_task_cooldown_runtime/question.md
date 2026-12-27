# w010: Total run time with a cooldown per task type

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not stated | round phone screen, 45 min | reported month Oct 2026 | mentions 1 | difficulty easy

**Source:** a reported Waymo interview (Oct 2026). The source held a short problem statement and one sample input without an output. Its approach panel and its follow-up panel were collapsed.

## Problem

You receive a string that lists tasks in the order in which they must run. Each character names the type of one task, so `"ABBCC"` holds one A task, two B tasks and two C tasks.

One worker runs the tasks. After a task of some type runs, the worker must respect a cooldown before it runs another task of that same type. The cooldown was 3 seconds in the interview. Tasks of other types are not affected by it.

You may not change the order. A task that has to wait therefore delays every task behind it. Return the total time from the start of the first task to the end of the last one.

The report does not say how long one task takes, and it does not say where the cooldown starts. A candidate should ask both questions before coding. This entry uses a task time of 1 second and a cooldown that begins when the earlier task ends.

Implement these functions:

- `fixed_order_runtime(tasks, cooldown=3, task_time=1, *, measured_from_start=False)` returns the total time.
- `fixed_order_starts(...)` takes the same arguments and returns the start time of every task.
- `min_runtime_any_order(tasks, cooldown=3, *, measured_from_start=False)` answers the reported follow-up.
- `best_order(...)` takes the same arguments as the follow-up function and returns one order that reaches its answer.

## Examples

The source gives only the input `"ABBCC"` with cooldown 3. Every output below was worked out for this bank.

| Input | Cooldown | Output | Start times |
|---|---|---|---|
| `"ABBCC"` (source input) | 3 | 11 | 0, 1, 5, 6, 10 |
| `"ABC"` | 3 | 3 | 0, 1, 2 |
| `"AAA"` | 3 | 9 | 0, 4, 8 |
| `"ABA"` | 3 | 5 | 0, 1, 4 |
| `"ABCDA"` | 3 | 5 | 0, 1, 2, 3, 4 |
| `"ABBA"` | 3 | 7 | 0, 1, 5, 6 |
| `"AAB"` | 0 | 3 | 0, 1, 2 |
| `""` | 3 | 0 | none |

## Constraints

The source gives no limits. This entry uses the following ones.

- The string may be empty, and a solution should handle about one million tasks.
- `cooldown` is an integer of at least 0.
- `task_time` is an integer of at least 1.

## Variants

The source reports no variants. These two cover the open time model, and both were added for this bank.

1. **Cooldown measured from the start:** Two tasks of the same type must have start times at least `cooldown` seconds apart. Tasks still cannot overlap. The answer for `"ABBCC"` with cooldown 3 becomes 9, with start times 0, 1, 4, 5 and 8.
2. **Longer tasks:** Every task takes `task_time` seconds. With `task_time` 2 and cooldown 3, `"ABBCC"` takes 16 seconds under the default time model.

## Follow-ups

The first follow-up comes from the source. The other three were added for this bank.

1. **Any order (reported):** The tasks may now be reordered. What is the smallest possible total run time? The candidate recognized a well-known practice problem here. For `"ABBCC"` with cooldown 3 the answer is 6 under the default time model, and it is 5 when the cooldown is measured from the start. These two values were worked out for this bank.
2. **Show an order (added):** Return one order that reaches that smallest time.
3. **Endless input (added):** The fixed-order tasks arrive as a stream with a very large number of types. How do you limit memory?
4. **Different cooldowns (added):** Each type now has its own cooldown. Which of your two answers still works?

## Assumptions

1. One task takes 1 second unless `task_time` says otherwise.
2. The cooldown starts when the earlier task ends. The variant flag `measured_from_start` switches to start times.
3. A task may start at the exact second when the cooldown expires. With cooldown 3, a task that ends at second 2 allows the next one of its type at second 5.
4. There is one worker, so tasks never overlap. A task may start at the exact second when the previous task ends.
5. The clock starts at 0 with the first task. No cooldown is pending at that time, and no cooldown is added after the last task.
6. An empty string takes 0 seconds.
7. A cooldown of 0 adds no wait. In the variant measured from the start, a cooldown no longer than `task_time` also adds no wait.
8. Every distinct character is its own type. Upper case and lower case differ, and a space, a digit or a non-ASCII letter is also a type.
9. A negative or non-integer `cooldown` raises `ValueError`. A `task_time` below 1 or a non-integer one does too. `True` and `False` do not count as integers.
10. The functions that reorder tasks use 1-second tasks only.
11. Several orders can be equally good, and `best_order` may return any one of them.
