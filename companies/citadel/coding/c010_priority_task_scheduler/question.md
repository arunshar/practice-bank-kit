# c010: Scheduler that runs the highest-priority task and allows cancel

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE intern | **Level:** intern | **Round:** onsite round 4, 60 min | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Citadel interview (Jul 2026). A page with requirements and notes was available. It gave no sample input or output.

## Problem

Write an in-memory scheduler for tasks. Each task has an id and a priority, and a larger number means more urgent. The scheduler supports three calls.

- `insert(task_id, priority)` adds a task.
- `delete(task_id)` cancels a task. A cancelled task must never be returned by a later `execute` call.
- `execute()` removes the active task with the highest priority and returns its id.

You decide what `execute` does when no active task is left. It could return a sentinel, raise an exception or block. State your choice before you write code.

The practice file puts these calls in the class `TaskScheduler`. `len(scheduler)` returns the number of active tasks. The same class also holds two calls that the variants and follow-ups below need, `peek` and `change_priority`.

## Examples

The source shows no examples. All three examples below are mine, and they use the choices in the Assumptions section.

**Example 1:** a cancelled task is skipped.

```text
insert("a", 5)
insert("b", 9)
insert("c", 7)
delete("b")     -> True
execute()       -> "c"
execute()       -> "a"
execute()       -> None
```

**Example 2:** equal priorities run in insertion order, and an unknown id is ignored.

```text
insert("x", 4)
insert("y", 4)
delete("zzz")   -> False
execute()       -> "x"
execute()       -> "y"
```

**Example 3:** an id comes back after it was cancelled.

```text
insert("a", 9)
insert("b", 5)
delete("a")     -> True
insert("a", 1)
execute()       -> "b"
execute()       -> "a"
execute()       -> None
```

## Constraints

- The source gives no limits on the number of calls or on the priority range.
- The source says that the interviewer wants a good amortized cost. A strict $O(\log n)$ limit on every single call is not required in the base problem.
- My target for practice is 40,000 inserts, 20,000 deletes and a full drain in less than 4 seconds of Python. The tests check this limit.

## Variants

1. **Tasks with arguments (from the source):** A 90-minute C++ round in the GQS onsite uses the same family of problem. Callers add a task together with its arguments, and the scheduler runs it. The order is left open, so ask whether tasks run by priority, first in first out, or at a set time. The practice file has a Python version called `CallScheduler`, and its method details are mine. The bank keeps the C++ round as its own question, c025.

## Follow-ups

1. **Change a priority (from the source):** Support changing the priority of a task that is already waiting. The practice file calls this `change_priority(task_id, priority)`.
2. **Stricter bounds (from the source):** Give a design with a better worst-case limit for each single call. The practice file calls this class `StrictTaskScheduler`, and it has the same methods as `TaskScheduler`.
3. **Memory (from the source notes):** The scheduler runs for months, and most tasks are cancelled before they run. What happens to memory, and how do you limit it?
4. **Cost argument (from the source notes):** Explain the amortized cost of each call out loud, and describe the most expensive single call.
5. **Threads (mine):** Several threads insert and cancel tasks while worker threads execute them. What changes, and how would a blocking `execute` work?

## Assumptions

The source leaves these points open, so each choice below is mine.

- **Empty scheduler:** `execute` and `peek` return `None` when no task is active. This includes the case where every task was cancelled.
- **Task ids:** An id is any hashable value except `None`. `None` raises `ValueError`, because it already means "no task". Two ids that compare equal are the same id.
- **Priorities:** A priority is an integer, and it may be zero or negative. A bool, a float or any other type raises `ValueError`.
- **Ties:** Among equal priorities, the task that was inserted first runs first.
- **Unknown id in delete:** The call changes nothing and returns `False`. It returns `True` when it cancelled an active task. A task that already ran counts as unknown.
- **Duplicate insert:** Inserting an id that is still active raises `ValueError` and leaves the first task unchanged.
- **Reused id:** An id may be inserted again after it was cancelled or executed. It is then a new task with the new priority and a new place in the tie order.
- **Changing a priority:** An unknown id returns `False`. A real change puts the task behind every task that already has the new priority. A change to the same priority keeps its place. Both of these return `True`.
- **Call scheduler policy:** The policy is `"priority"`, `"fifo"` or `"time"`, and any other value raises `ValueError`. Values that the policy does not use are ignored, but they must still be integers.
- **Call scheduler time:** The caller passes the current time as an integer. A task with `run_at` equal to `now` is due. The earliest `run_at` runs first, and ties run in the order they were added.
- **Failing function:** The task counts as run and is removed before its function is called. An exception then passes through to the caller.
- **Threads:** The base classes are for a single thread.
