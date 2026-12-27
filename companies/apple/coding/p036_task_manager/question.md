# p036: Task manager with priorities

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** Software Engineer. **Level:** Senior in the report title. **Round:** second phone screen. **Reported month:** Jul 2026. **Mentions:** 1.

**Source:** a reported Apple interview (Jul 2026). The report names the task as LeetCode 3408. The source gave the full statement, one example and a worked solution. It gave no hint and no test cases, so they are not covered here. The candidate adds in a reply that you may code in any language.

## Problem

Several users own tasks in one shared system. A task has three integers: the id of its user, its own task id and its priority. No two existing tasks share a task id. Write a class `TaskManager` with these operations.

- `TaskManager(tasks)` loads a starting list, where each row is `[userId, taskId, priority]`.
- `add(userId, taskId, priority)` creates a task. The caller promises that no existing task has this task id.
- `edit(taskId, newPriority)` gives an existing task a new priority. Its user stays the same.
- `rmv(taskId)` deletes an existing task without running it.
- `execTop()` runs the task with the highest priority, deletes it and returns the id of its **user**. When several tasks share the highest priority, the one with the largest task id runs. When there are no tasks, the method returns `-1`.

## Examples

**Example 1 (from the source):**

```text
TaskManager([[1, 101, 10], [2, 102, 20]])
execTop()        -> 2      task 102 has priority 20
add(3, 103, 15)
edit(101, 30)
execTop()        -> 1      task 101 now has priority 30
execTop()        -> 3
execTop()        -> -1     no task is left
```

**Example 2 (written for this bank, a tie):**

```text
TaskManager([[7, 5, 10], [8, 6, 10]])
execTop()        -> 8      both have priority 10, and task 6 has the larger id
execTop()        -> 7
```

**Example 3 (written for this bank, a task id is used again):**

```text
TaskManager([[1, 5, 10], [2, 6, 7]])
rmv(5)
add(3, 5, 4)
execTop()        -> 2      task 5 now has priority 4, so task 6 runs first
execTop()        -> 3      task 5 now belongs to user 3
execTop()        -> -1
```

## Constraints

These limits come from the source page.

- The starting list has at most $10^5$ tasks.
- There are at most $10^5$ operations in total.
- Each operation should take $O(\log n)$ amortized time or better.

The source gives no ranges for the ids or the priorities. The Assumptions section states the ranges used here.

## Variants

The source reports no variants. These were written for this bank as likely extensions.

1. **Limited memory:** `CompactTaskManager` has the same operations, but the service runs for months and most calls are edits. After every call, the number of stored task records (`recordCount()`) must equal the number of existing tasks. No single call may be slow either, so $O(\log n)$ must hold for the worst call.
2. **Look ahead:** `TaskBoard` adds `peekTop(k)`. It returns the next `k` tasks as `(userId, taskId, priority)` in the order in which they would run, and it runs none of them.
3. **One user's queue:** `TaskBoard` also adds `execTopForUser(userId)`. It runs the best task of that one user under the same tie rule and returns its **task** id, or `-1` when the user has no task.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. How would you write this in Java or C++?
2. What changes when many worker threads call the class at once?
3. How would you break ties by age, so that the oldest task runs first?
4. Low-priority tasks may wait forever. How would you prevent that?
5. What happens if a worker crashes after `execTop` returns?

## Assumptions

1. **Tie rule:** Equal priorities go to the larger task id. The user id plays no part in the order.
2. **Range of ids:** User ids and task ids are integers of at least 0. Zero is valid. A negative id raises `ValueError`, which also keeps a user id from looking like the `-1` answer.
3. **Range of priorities:** A priority is any integer, including zero and negative values.
4. **Bad types:** A Boolean or a non-integer in any field raises `ValueError`. So does a starting row that does not have exactly three values.
5. **Broken promises:** The source promises valid calls. The code raises `ValueError` when `add` gets an existing task id, when `edit` or `rmv` gets a missing one, and when the starting list repeats a task id.
6. **Failed calls:** A call that raises an error changes nothing.
7. **Reused ids:** A task id may be added again after its task was removed or executed. The new task may have another user.
8. **Same priority again:** Editing a task to its current priority is valid and changes nothing.
9. **Empty start:** An empty starting list is valid.
10. **Input list:** The constructor does not change the caller's list, and later changes to that list have no effect.
11. **Look-ahead size:** `k` must be an integer of at least 0. Zero returns an empty list, and a large `k` returns every task.
12. **Unknown user:** `execTopForUser` returns `-1` for a valid user id that has no tasks.
