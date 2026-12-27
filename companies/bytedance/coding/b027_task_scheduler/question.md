# b027: Task scheduler ordered by start time

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** phone screen (60 min) | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported ByteDance interview (Aug 2026). The report states the three operations and little else. It gives no example, no limit and no variant. This bank wrote all the examples, the size guide and the variants below.

## Problem

Write a class `TaskScheduler` that holds tasks, each with an ID and a start time. It has three operations.

- `addTask(taskID, timestamp)` stores the task with that start time.
- `removeTask(taskID)` deletes the task if it is stored. It returns `True` when it deleted a task.
- `popTask(num)` deletes the `num` tasks with the earliest start times. It returns their IDs in a list, with the earliest first.

`popTask` changes the scheduler, so a second call returns later tasks. `len(scheduler)` returns the number of stored tasks.

The report leaves four rules open, and a candidate should ask about each one before coding:

1. Which task comes first when two timestamps are equal?
2. What happens when `addTask` gets an ID that is already stored?
3. What does `removeTask` do with an ID that is not stored?
4. What does `popTask` return when fewer than `num` tasks are left?

In the reported one-hour screen, about 20 minutes of project and behavioral questions came before the coding.

## Examples

All three examples were written for this bank. They follow the rules under Assumptions.

**Example 1:** A task is removed before the pop.

| Step | Call | Returns |
|---|---|---|
| 1 | `addTask("a", 30)` | nothing |
| 2 | `addTask("b", 10)` | nothing |
| 3 | `addTask("c", 20)` | nothing |
| 4 | `removeTask("b")` | `True` |
| 5 | `popTask(2)` | `["c", "a"]` |
| 6 | `popTask(1)` | `[]` |

**Example 2:** Two tasks share a timestamp, and one pop asks for too many tasks.

| Step | Call | Returns |
|---|---|---|
| 1 | `addTask("x", 5)` | nothing |
| 2 | `addTask("y", 5)` | nothing |
| 3 | `addTask("z", 3)` | nothing |
| 4 | `popTask(2)` | `["z", "x"]` |
| 5 | `popTask(5)` | `["y"]` |
| 6 | `popTask(1)` | `[]` |

**Example 3:** An ID is added a second time with a later timestamp.

| Step | Call | Returns |
|---|---|---|
| 1 | `addTask("a", 10)` | nothing |
| 2 | `addTask("b", 20)` | nothing |
| 3 | `addTask("a", 30)` | nothing |
| 4 | `popTask(1)` | `["b"]` |
| 5 | `removeTask("b")` | `False` |
| 6 | `popTask(1)` | `["a"]` |

## Constraints

The report gives no limits. This bank uses the following guide for practice:

- There are up to $10^5$ calls, so a scan of all tasks in every call is too slow.
- A timestamp is an integer or a finite float. It can be zero or negative.
- A task ID is any hashable value, such as a string or an integer.

## Variants

The report describes no variant. This bank adds two designs with the same three operations, because the discussion asks for a comparison. Both also offer `stored_entries()`, which returns the number of records that the heap holds.

1. **Bounded memory:** `CompactingTaskScheduler` uses lazy deletion, but it limits the old records. After every call, `stored_entries()` must be at most twice the number of stored tasks.
2. **Direct deletion:** `IndexedTaskScheduler` never keeps an old record. After every call, `stored_entries()` must equal the number of stored tasks.

## Follow-ups

The first two come from the report. The third and the fourth turn its advice to candidates into questions. This bank added the fifth.

1. How does deletion by ID work together with retrieval in time order?
2. If your design leaves old entries behind, how does the code recognize them?
3. Compare at least two structures by the cost of ordered extraction and the cost of deletion by ID.
4. Which tests would you write?
5. How would you change the class so that worker threads wait until the next task is due?

## Assumptions

**The four open rules:**

- Equal timestamps leave in the order in which the tasks were added.
- Adding a stored ID replaces its timestamp. It also counts as a new addition, so the task moves behind every stored task with an equal timestamp. This holds even when the new timestamp equals the old one.
- Removing a missing ID returns `False` and changes nothing. A task that was already popped counts as missing, and its ID can be added again.
- `popTask` returns all remaining tasks when fewer than `num` are left. It returns an empty list when none are left.

**Other choices:**

- The report does not give the return values. This bank chose the Boolean from `removeTask` and the support for `len`. It also chose that `popTask` returns IDs only, without the timestamps.
- `popTask` ignores the current time. It can return a task whose start time is in the future.
- `popTask(0)` returns an empty list. A negative or non-integer `num` raises `ValueError`, and so does a Boolean.
- A timestamp that is NaN, infinite, a Boolean or not a number raises `ValueError`. The stored tasks stay as they were.
- An integer and a float with the same value, such as 2 and 2.0, are equal timestamps.
- IDs follow Python equality, so `1` and `1.0` are the same ID. An unhashable ID raises `TypeError` and changes nothing.
- The base problem uses one thread.
