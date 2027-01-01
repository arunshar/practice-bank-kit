# o031: Debug a Python job scheduler and add regression tests

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported OpenAI interview (Oct 2026). The source gives a short summary of the repository and the two bug reports. It shows no code, no test and no example. The drill files, the names, the signatures and all the examples in this folder are mine.

## Problem

You receive a small Python repository that you have never seen. It schedules jobs, and users have reported bugs in it. For each report, read the code, find the root cause, fix it, and write a regression test. You may search the web.

**The repository:**

- A `Job` holds a callable, its `args` and `kwargs`, a run time `run_at` and a status.
- The scheduler keeps the jobs in a heap, with the earliest run time first.
- It pops the next job that is due and runs it on a thread.
- A second scheduler does the same work with `asyncio`.

**Part 1, the in-memory scheduler:** A job that runs normally ends as `COMPLETED`. A job whose function raises an exception stays `PENDING` forever.

**Part 2, the async scheduler:** Jobs that users submit seem never to run.

A fix without its own test does not count as finished.

**How to drill:**

1. Copy `starter_buggy.py` over `exercise.py`. It holds both reported bugs, and one report may have more than one cause.
2. Write your own regression test for a report, and watch it fail.
3. Repair the file until your test passes. Then run `practicebank test o031`.
4. Repeat with `starter_buggy_2.py` and the second set of reports under Variants.

The generated blank `exercise.py` asks for the whole module. Use it only when you want to write a scheduler from memory.

**API that the tests use:**

| Name | Meaning |
|---|---|
| `Job(func, args=(), kwargs={}, run_at=0.0)` | also has the fields `status`, `result` and `error` |
| `JobStatus` | `PENDING`, `COMPLETED` or `FAILED` |
| `InMemoryScheduler(clock=time.monotonic)` | runs each job on a thread |
| `AsyncScheduler(clock=time.monotonic)` | runs each job on the event loop of the caller |
| `submit(job)` | adds a job |
| `run_pending()` | starts every job that is due now, and returns those jobs in the order in which they start |
| `start()` and `stop()` | begin and end the automatic start of due jobs |
| `wait(job, timeout=None)` | returns `True` once the job has finished, or `False` after the timeout |

In `AsyncScheduler`, `stop` and `wait` are coroutines, and the other methods are plain functions.

## Examples

The source gives no example. These three are mine, and each one uses a test clock that reads 0.

**Example 1, a job that works:** Submit `Job(add, args=(2, 3))`, where `add` returns the sum. Call `run_pending()` and wait for the job. The status is `COMPLETED`, the result is `5` and the error is `None`.

**Example 2, a job that raises:** Submit a job whose function raises `RuntimeError("boom")`. Call `run_pending()` and wait. The status must be `FAILED`, and `error` must hold that exception. The buggy file leaves the status at `PENDING`.

**Example 3, an async job:** Submit a job to `AsyncScheduler` whose function is an `async def` that appends `"ran"` to a list. Call `run_pending()` and wait. The list must be `["ran"]`, and the status must be `COMPLETED`.

## Constraints

- The source states no numeric limits.
- A job with `run_at` equal to the clock reading is due.
- No job may start before its run time.
- Each test should give the same result on every run, and it should not hang when the scheduler is broken.

## Variants

The source reports no variants. I added a second set of four bug reports for practice. They belong to `starter_buggy_2.py`:

1. Submitting two jobs with the same run time sometimes raises a `TypeError`.
2. The in-memory scheduler is running and waits for a job that is due in one minute. A new job that is due now runs one minute late.
3. While one slow job runs, `submit` hangs and no other job makes progress.
4. A job that is submitted to the async scheduler before `start()` runs. A job that is submitted after a quiet moment never runs.

## Follow-ups

The first one comes from the source. The others are mine.

1. Diagnose why submitted async jobs never execute.
2. How do you write a test for threaded or async code that does not depend on lucky timing?
3. How do you limit the number of jobs that run at once?
4. How would you add retries and a time limit for each job?
5. What happens when another thread submits to the async scheduler?
6. What is lost when the process crashes, and how would you keep the jobs?

## Assumptions

- **Failed status:** The source does not name the status of a job that raised. I use `FAILED`, and I store the exception in `error`.
- **Cause of Part 2:** The source does not confirm the cause. The drill file plants causes that match the report, and the real repository may have had a different one.
- **While a job runs:** The status stays `PENDING` until the job ends, because the source names no running state.
- **Ties:** Jobs with equal run times start in the order of submission. Threads may still finish in any order.
- **Past run times:** A job whose run time has passed is due at once.
- **Clock:** `run_at` is a reading of the scheduler's own clock. The timeout of `wait` always counts real seconds. Use a test clock with `run_pending()`, because moving a test clock does not wake a started scheduler.
- **Exceptions:** Every exception marks the job as `FAILED`, including `SystemExit`. On the event loop, a cancellation or a `SystemExit` is recorded and then raised again. A job that is cancelled before its first step also becomes `FAILED`.
- **Validation:** `submit` raises `ValueError` when `run_at` is a Boolean, not a number, NaN, infinite or too large for a float. It raises `TypeError` when `func` is not callable.
- **One submission:** A job should be submitted once, to one scheduler. A second `submit` to the same scheduler raises `ValueError`, and so does a `submit` of a finished job. The code does not check whether another scheduler still holds an unfinished job. `wait` on a job that was never submitted also raises `ValueError`.
- **Stop:** `stop()` does not interrupt running jobs. Waiting jobs stay `PENDING`, and a later `start()` picks them up. A second `start()` does nothing.
- **Process exit:** The threads are daemon threads, so the end of the program ends them. A caller waits for the jobs that matter.
- **Plain functions in the async scheduler:** They run directly on the event loop, so they must be short.
- **Event loop:** One `AsyncScheduler` belongs to one event loop, and its methods are called from the thread of that loop.
