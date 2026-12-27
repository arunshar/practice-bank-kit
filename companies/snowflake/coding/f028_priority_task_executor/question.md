# f028: Priority task executor with duplicate task IDs

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Snowflake interview (Aug 2026). The full page was available, with requirements and notes. It gave no sample input or output.

## Problem

Design a small in-memory object that stores requests to run tasks and hands them out one at a time. It has two methods.

- `addTask(task_id, priority, timestamp)` records one request to run a task. Repeated calls with one task ID are legal, and each request may carry its own priority and timestamp.
- `executeTask()` takes the next request in priority order and executes its task. A task ID may execute only once. If the chosen request belongs to a task ID that already executed, the method skips that request and moves on to the next one.

The prompt leaves four details open on purpose: which priority value goes first, how timestamps break ties, what `executeTask` returns, and what it does when nothing is left. Settle these with the interviewer before you write code.

The practice file puts both methods in the class `TaskExecutor`.

The report adds two points about how the round was judged. The interviewer wanted an efficient design quickly, without hints, and with clear communication. Code that was finished but never tested counted as a serious miss, so plan time to run tests.

## Examples

The source shows no examples. All three examples below are mine, and they use the choices in the Assumptions section. The source does suggest tracing two requests for one task next to a competing task, then ties and an empty executor.

**Example 1:** one task is requested twice, next to a competing task.

```text
addTask("a", 5, 10)
addTask("b", 7, 20)
addTask("a", 9, 30)
executeTask()    -> "a"      the request with priority 9 wins
executeTask()    -> "b"
executeTask()    -> None     the request ("a", 5, 10) is skipped
```

**Example 2:** priorities are equal, and two timestamps are equal as well.

```text
addTask("x", 4, 50)
addTask("y", 4, 40)
addTask("z", 4, 40)
executeTask()    -> "y"
executeTask()    -> "z"
executeTask()    -> "x"
```

**Example 3:** a task is added again after it executed.

```text
executeTask()    -> None
addTask("a", 1, 1)
executeTask()    -> "a"
addTask("a", 100, 2)
addTask("b", 1, 3)
executeTask()    -> "b"
executeTask()    -> None
```

## Constraints

- The source gives no limits on the number of calls or on the values.
- The source expects an efficient design. I read this to mean that a scan of all requests on every call is too slow.
- My target for practice is 100,000 `addTask` calls and a full drain in less than 4 seconds of Python. The tests check this limit.

## Variants

The source reports no variants. Both of these are mine.

1. **Configurable directions:** The interviewer may choose the opposite direction for priority or timestamp. `TaskExecutor(larger_first=True, earlier_first=True)` takes both choices as keyword arguments. The third tie-break stays the same in every setting.
2. **Limited storage:** One client adds the same task ID a million times before it runs. `CompactTaskExecutor` has the same two methods and returns the same answers as a default `TaskExecutor`. After every call, `recordCount()` must equal the number of distinct task IDs that are still waiting. No single call may be slow because of repeated requests.

## Follow-ups

1. **Failed runs (from the source):** Suppose `executeTask` performs the work itself. Does a failed run still use up the task ID? The practice file has `TaskRunner(work, consume_on_failure)`, which supports both answers. Its method `runTask()` calls `work(task_id)`.
2. **Cost (from the source notes):** Give the cost of each method, including a call that skips many requests, and the total cost of a full run.
3. **Memory over months (mine):** The service runs for months and sees new task IDs all the time. What happens to memory, and what can you do about it?
4. **Threads (mine):** Several threads add tasks while several workers execute them. What must change?
5. **Crash after the return (mine):** `executeTask` returns an ID, and then the worker crashes before it does the work. How do you recover?
6. **Timestamp as a start time (mine):** A request must not run before its timestamp. What changes?

## Assumptions

The source leaves these points open, so each choice below is mine.

1. **Priority direction:** A larger number runs first.
2. **Timestamp tie-break:** Among equal priorities, the smaller (earlier) timestamp runs first. The timestamp only orders requests. It does not delay them.
3. **Full tie:** When priority and timestamp are both equal, the request that was added first runs first.
4. **Return value:** `executeTask` returns the task ID and marks it as executed. The caller does the work.
5. **Nothing left:** `executeTask` returns `None`. This includes the case where every remaining request was skipped. The object stays usable, so later calls to `addTask` work.
6. **Adding after execution:** The call is accepted and has no effect, because that task ID may not run again.
7. **Identical requests:** Two requests with the same ID, priority and timestamp are allowed, and the task still runs once.
8. **Task IDs:** An ID is any hashable value except `None`. `None` raises `ValueError`, because it already means "nothing left". An unhashable ID raises `TypeError`. IDs that compare equal are the same ID.
9. **Numbers:** Priority and timestamp are integers, and they may be zero or negative. A bool, a float or any other type raises `ValueError`.
10. **Failed calls:** A call to `addTask` that raises an error changes nothing.
11. **What failure means in `TaskRunner`:** A run fails when `work` raises an exception. The exception passes through to the caller of `runTask`.
12. **Failure uses up the ID (`consume_on_failure=True`):** The task ID never runs again.
13. **Failure does not use up the ID (`consume_on_failure=False`):** The failed request is gone, but the ID may still run through another waiting request or a later `addTask`. This avoids an endless loop on one broken request.
14. **Result of `runTask`:** It returns the pair `(task_id, result of work)`, or `None` when nothing is left. It uses the default order.
15. **Calls from inside `work`:** `work` may call `addTask`. A call to `runTask` from inside `work` raises `RuntimeError`.
16. **Threads:** All classes are for a single thread.
