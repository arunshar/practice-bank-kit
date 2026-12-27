# s054: Task lock that orders gen and score tasks by id

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles MLE, Infra Eng | level not stated | round 60 min stage, coding | reported month not stated | mentions 1 | difficulty hard

**Source:** a reported Microsoft interview (month not shown). Only a short listing summary was available. It gave the name `TaskLock`, the two task kinds, the rule that a score waits for the gen with the same id, and the limit to plain Python threading. The signatures, the examples, the variants and the follow-ups below were written for this bank.

## Problem

An evaluation job has two kinds of work. A `gen` task generates a model answer for one id, and a `score` task grades the answer for one id. A pool of threads runs all the tasks in parallel. A `score` task may start only after the `gen` task with the same id has completed. Tasks with different ids place no limits on each other.

**Part 1:** Write the class `TaskLock`, which many threads share.

- `acquire(kind, task_id, timeout=None) -> bool` returns `True` when the calling thread may start that task. A `gen` task may start at once. A `score` task blocks until its `gen` task has completed. The call returns `False` when `timeout` seconds pass first.
- `release(kind, task_id, ok=True) -> None` reports that the task has ended. The flag `ok` says whether it succeeded.
- A `score` task whose `gen` task failed must not run and must not wait forever. Its `acquire` call raises `GenFailedError`.

**Part 2:** Write `run_pool(tasks, workers) -> list[TaskResult]`. It runs a fixed list of tasks on `workers` threads, uses `TaskLock` for the order rule, and returns one result per task in input order. It must finish for every worker count from 1 up and for every input order, provided that each action ends by itself.

A `Task` holds `kind`, `task_id` and `action`, where `action` is a function without arguments. A `TaskResult` holds `status`, `value` and `error`. The status is `"ok"`, `"failed"` (the action raised) or `"skipped"` (the action never ran).

## Examples

The source shows no examples. These three were written for this bank.

**Example 1:** The table shows calls on one `TaskLock`, in time order.

| Thread | Call | Outcome |
|---|---|---|
| A | `acquire("score", 7)` | blocks |
| B | `acquire("gen", 7)` | returns `True` |
| C | `acquire("gen", 8)` | returns `True`, because id 8 is separate |
| B | `release("gen", 7)` | thread A now returns `True` |

**Example 2:** `run_pool` gets the list `[score 1, score 2, gen 1, gen 2]` and `workers = 2`. All four results have status `"ok"`, although both scores come first in the list.

**Example 3:** `run_pool` gets `[gen 1, score 1, gen 2, score 2]`, and the action of `gen 1` raises an error. The statuses are `["failed", "skipped", "ok", "ok"]`.

## Constraints

- Use only the Python standard library and its `threading` module. The source asks for plain Python threading.
- A waiting thread must sleep. It must not spin in a loop.
- The source gives no size limits. Plan for up to $10^5$ tasks and up to 64 workers.

## Variants

The source lists none. This one was written for this bank.

1. **Tasks that arrive over time:** Write `TaskPool(workers)` with `submit(task) -> int` and `close() -> list[TaskResult]`. A score may arrive before its gen. A score that is not allowed to start yet must not occupy a worker, so other tasks that may start keep running. `close` stops new submissions, waits for the accepted tasks, and returns the results in submission order.

## Follow-ups

The source lists none. These were written for this bank.

1. What goes wrong if each worker takes the next task from a first-in, first-out queue and then blocks in `acquire`?
2. Why not use one global lock, or one lock per id that each task holds while it runs?
3. How do threads behave here under the global interpreter lock (GIL)?
4. How would you add retries for a failed gen task?
5. How do you stop the per-id state from growing forever in a long-lived service?
6. How would you extend the design to a general graph of dependencies?
7. How would the design change if gen and score ran on different machines?
8. How would you test this code?

## Assumptions

- The two kinds are exactly the strings `"gen"` and `"score"`. Any other kind raises `ValueError`.
- A task id is any hashable value. Ids are only compared for equality, so their size sets no order.
- Each id has at most one gen task per `TaskLock`, per `run_pool` call and per `TaskPool`. A second one raises `ValueError`, even after the first one failed.
- Each id may have any number of score tasks, including zero. They may run at the same time as each other.
- "Completed" means that `release("gen", id)` was called with `ok=True`. The end of the action alone does not count.
- A failed gen fails its scores fast. Waiting scores and later scores both raise `GenFailedError`. In a pool their status is `"skipped"`, and `error` holds a `GenFailedError`.
- A failed score affects no other task.
- `acquire("score", id)` may come before any gen call for that id, and then it waits.
- `timeout=None` waits without a limit. A timeout of 0 checks once and does not wait. If the task may already start, the answer is `True` for every valid timeout. A negative timeout raises `ValueError`.
- A `release` without a matching successful `acquire` raises `RuntimeError`. The lock does not check which thread releases.
- `run_pool` gets the full list up front, so a score without a gen in the list raises `ValueError` before any action runs. An empty list returns an empty list.
- `TaskPool` learns about a missing gen only at `close`. Such a score is `"skipped"`, and `error` holds a `MissingGenError`.
- After `close`, `submit` raises `RuntimeError`, and a second `close` returns the same results. A call to `close` from inside an action raises `RuntimeError`, because it would wait for itself.
- The worker count must be an integer of at least 1. Otherwise the call raises `ValueError`.
- Any exception from an action, including `SystemExit`, becomes a `"failed"` result.
