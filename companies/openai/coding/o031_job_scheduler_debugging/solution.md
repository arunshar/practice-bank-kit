# o031: solution

The source showed no code, so this answer explains the drill files in this folder. The source page itself states the root cause of Part 1. It does not confirm the cause of Part 2.

**Clarifying questions:**

- Which status should a job have after its function raised? I use `FAILED` and keep the exception.
- Should a failed job be retried? I assume no.
- Is `run_at` wall-clock time or monotonic time? I let the caller pass the clock.
- May I change the public API, for example to add an `error` field?
- How does the repository run its tests, and is there a test that already covers a successful job?

**Brute force:** Two things can be slow here.

- **Slow debugging:** You can add prints and guess. This is weak for concurrent code, because a print changes the timing and leaves no test behind.
- **Slow scheduling:** An unsorted list works in place of the heap. Each pop scans all $n$ jobs, so $n$ jobs cost $O(n^2)$ time. The random tests use this scan as the reference.

**Optimal approach:** Treat each report as a small experiment, and follow the life of one job through the code.

1. Read the repository layout, then `Job`, then the path submit, heap, pop, execute, status update.
2. Write the smallest test that shows the report. It uses a test clock, a wait with a timeout and a check of the final status.
3. Watch the test fail for the reason in the report.
4. Find the first step in the life of the job that does not happen. That step holds the root cause.
5. Fix the cause, run the new test, then run the whole suite.

The key insight for Part 1 is that a status update placed after a call runs only when the call returns. The key insight for Part 2 is that calling an `async def` function runs none of its body. The call only builds a coroutine object, and the body runs when something awaits it or wraps it in a task.

**Bugs in `starter_buggy.py`:**

| Report | Root cause | Fix |
|---|---|---|
| Part 1 | `InMemoryScheduler._execute` calls the function without exception handling, so the line that sets the status never runs | catch the exception, store it and set `FAILED` |
| Part 2, first cause | `AsyncScheduler.start` calls `self._run(...)` and stores the coroutine, but no task ever runs it | wrap it with `loop.create_task(...)` |
| Part 2, second cause | `AsyncScheduler._execute` calls the job function and never awaits the result | await the result when it is awaitable |

A test that relies on `start()` sees the second cause of Part 2 only after the first one is fixed. A test that calls `run_pending()` sees it at once, because that path does not use the worker. In both cases the job then says `COMPLETED`, but its result is a coroutine object and its body never ran. This is why the regression test checks a side effect and not only the status.

**Bugs in `starter_buggy_2.py`:**

| Report | Root cause | Fix |
|---|---|---|
| 1 | The heap entry is `(run_at, job)`. On a tie, Python compares two `Job` objects, which have no order | add a counter: `(run_at, number, job)` |
| 2 | `InMemoryScheduler.submit` does not notify the condition, so the dispatcher finishes its old sleep first | call `notify_all()` after the push |
| 3 | The job function runs while the scheduler lock is held | hold the lock only to change shared state |
| 4 | `AsyncScheduler.submit` does not set the event, so a worker that sleeps on an empty heap never wakes | set the event after the push |

**Why it is optimal:** The scheduler must hand out jobs in order of run time. Submit $n$ jobs that are all due and then take them out. The output is the $n$ run times in sorted order. Any scheduler that learns about run times only by comparing them therefore sorts $n$ numbers, and that needs $\Omega(n \log n)$ comparisons in the worst case. The heap uses $O(n \log n)$, so it matches the bound up to a constant factor. The background thread also sleeps until the next run time, so it uses no processor time while nothing is due.

**Complexity:** With $n$ waiting jobs, `submit` takes $O(\log n)$ time. `run_pending` takes $O((k + 1) \log n)$ time when $k$ jobs are due, plus the time to start $k$ threads or tasks. The memory is $O(n + r)$, where $r$ jobs are running.

In the thread version, each finished job wakes every thread that is blocked in `wait`. That is fine for a few waiters. One event per job, as in the async version, avoids it.

**Variants:** The source reports none. The second drill file is my addition, and the table above explains it.

**Follow-ups:**

1. **Why async jobs never run:** Submit one job and check each step in turn. Turn on asyncio debug mode, and read the warnings, because a "coroutine was never awaited" warning names the function.

   | What you see | Likely cause |
   |---|---|
   | The worker loop never starts | nobody called `start()`, or the loop coroutine was never made into a task |
   | The job stays in the heap and the worker sleeps | `submit` does not wake the worker, or `run_at` uses a different clock from the scheduler |
   | The status is `COMPLETED`, but nothing happened | the job coroutine was never awaited |
   | Nothing on the event loop moves | a job makes a blocking call such as `time.sleep` |
   | The job starts and then vanishes | nobody holds a reference to its task, or `asyncio.run` ended and cancelled it |
   | It works only when something else wakes the loop | another thread called `submit` directly |

2. **Tests without lucky timing:** Pass in the clock, so the test decides when a job is due. Wait on a condition or an event with a timeout, and never sleep for a guessed time to see a result. To prove that two jobs overlap, let them meet at a barrier. A few tests of the sleeping dispatcher still need real time. A short sleep there only makes sure that the bug can appear, and a correct scheduler passes with any delay that fits the timeout.
3. **A limit on running jobs:** Replace the thread per job with a `ThreadPoolExecutor(max_workers=k)`. In the async version, use a semaphore of size $k$ inside `_execute`. Jobs then queue when all workers are busy, so I would also record how late each job starts.
4. **Retries and time limits:** On a failure, push the job again with a later `run_at`, a growing delay with some randomness, and an attempt limit. The job must be safe to run twice. In asyncio, `asyncio.wait_for` cancels a slow job at its next await. Python has no safe way to kill a thread, so a hard limit for blocking code needs a separate process.
5. **Submitting from another thread:** The async scheduler is not thread safe, and setting its event from another thread may not wake the loop. The caller should use `loop.call_soon_threadsafe(scheduler.submit, job)`. One test covers this. An error inside `submit` then goes to the loop's exception handler and not to the caller.
6. **A crash:** The heap is in memory, so all waiting jobs are lost. To keep them, write each job to a durable table before `submit` returns. A callable cannot be stored safely, so the table holds a registered function name and plain data. After a restart, a job may run a second time, so jobs need an idempotency key.

**Pitfalls:**

- `except Exception` misses `SystemExit`. A job that calls `sys.exit()` in a thread would still stay `PENDING`.
- Setting the status in a bare `finally` block marks failed jobs as `COMPLETED`. Success and failure need different branches.
- On the event loop, catching a cancellation and not raising it again hides it from asyncio. The code records it and raises it.
- A task that is cancelled before its first step runs none of its body, so the `except` inside `_execute` never sees the cancellation. The callback on the finished task marks that job `FAILED`.
- Setting the status before the result lets a waiting reader see `COMPLETED` with no result. The code changes both under the lock, and it sets the status last.
- A test that calls `wait` with no timeout hangs when the bug returns.
- A very long sleep raises `OverflowError` in `Condition.wait`. The code sleeps for at most one hour at a time and then checks again.
- The code does not handle an operating system that refuses to start another thread. A pool limits that risk.
- A stored exception keeps its traceback, and the traceback keeps local variables alive. A long-running service should store text.

**How to say it in the interview:**

1. "I will read the layout and trace one job from submit to its final status before I touch anything."
2. "Report one says that failures stay `PENDING`. I will write a test with a function that raises, and I expect it to time out."
3. "The status line comes after the call, so an exception skips it. I will catch the exception, store it and mark the job `FAILED`."
4. "For the async report, I ask which step is missing. Is the worker running, is it awake, and is the job coroutine awaited?"
5. "The worker coroutine was built but never scheduled. After that fix my test still fails, because the job's own coroutine is not awaited, so there were two causes."
6. "Each fix has a test that failed before it. I will now run the whole suite, and then I would mention thread limits and retries as next steps."
