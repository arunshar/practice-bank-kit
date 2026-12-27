# c025: Scheduler that runs submitted functions with their arguments

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** Master's, full-time | **Round:** onsite round 1 (GQS), C++, 90 min | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Citadel interview (Jul 2026). The candidate's own account is very short. It says only that the round asked for a task scheduler in C++, and that users can add tasks and pass parameters. The detailed interface below comes from the expanded problem on the source page, so the real round may have differed.

## Problem

Write a thread-safe class `TaskScheduler`. A caller hands it any function together with the arguments for that function. The call returns at once with a handle, and a background worker thread runs the function later.

- **Construction:** `TaskScheduler(worker_count)` starts that many worker threads.
- **Submitting:** `submit(f, args...)` records the function and its arguments as one task. In C++ it returns a `std::future` whose type matches the result of calling `f` with those arguments.
- **Handle:** The handle gives the caller the function's result. If the function raised an exception, reading the handle raises that exception in the caller.
- **Many callers:** Several threads may call `submit` at the same time.
- **Idle workers:** A worker with nothing to do must sleep. It must not loop and burn CPU.
- **Stopping:** `shutdown()` refuses new tasks, lets every task that was already accepted finish, and then joins the worker threads.

The reported round was in C++. The practice file models the same class in Python:

- `submit(fn, *args, **kwargs)` returns a `TaskHandle`.
- `TaskHandle.result(timeout=None)` waits for the outcome, and `TaskHandle.done()` reports whether the task has finished.
- `with TaskScheduler(2) as scheduler:` calls `shutdown()` at the end of the block. This plays the role of the C++ destructor.

## Examples

**Example 1 (from the source):** one task returns a value, and one has only a side effect.

```text
scheduler = TaskScheduler(2)
f1 = submit(add two integers, 3, 4)
f2 = submit(a function that returns nothing)
f1.get() -> 7
f2.get() -> returns with no value (None in Python)
shutdown()
```

**Example 2 (mine):** an error reaches only the caller of the failing task.

```text
scheduler = TaskScheduler(1)
bad  = submit(int, "x7")
good = submit(int, "7")
bad.result()  -> raises ValueError
good.result() -> 7
```

**Example 3 (mine):** shutdown finishes the waiting work.

```text
scheduler = TaskScheduler(1)
the only worker is busy, and three more tasks are waiting
shutdown()       -> returns after all four tasks have finished
submit(add,1,2)  -> raises RuntimeError
```

## Constraints

- The source asks for $O(1)$ extra work for each submission, not counting the task itself.
- The source asks for $O(1)$ scheduling work to pick up a task and start it.
- The source gives no limit on the number of workers, tasks or callers.

## Variants

The source page shows no variants. The candidate's account does not say in which order tasks run, so both variants below are mine. They cover the two other likely answers.

1. **Priority (mine):** `PriorityTaskScheduler.submit_with_priority(priority, fn, *args, **kwargs)` gives a task a priority. When a worker becomes free, it starts the waiting task with the largest priority.
2. **Set time (mine):** `TimedTaskScheduler.submit_at(run_at, fn, *args, **kwargs)` gives a task a start time, as a reading of `time.monotonic()`. The task must not start before that time.

## Follow-ups

1. **Destructor (from the source):** What should happen when the scheduler is destroyed while tasks are waiting or running?
2. **Exception safety (from the source):** What can throw, and what state is the scheduler in afterwards? Cover the constructor, `submit` and the task itself.
3. **Tasks that return nothing (from the source):** Does a `void` function need special code?
4. **Race between shutdown and submit (from the source):** One thread calls `shutdown()` while others call `submit()`. What can go wrong, and what do you guarantee?
5. **Tasks that wait for tasks (mine):** A task submits another task to the same scheduler and waits for its result. When does this deadlock?
6. **Low latency (mine, prompted by a source note):** The source says its design is a baseline and is not meant for very low latency. Where does the time go, and what would you change?
7. **Overload (mine):** Callers submit faster than the workers can run. What happens, and what are the choices?

## Assumptions

The source leaves these points open, so each choice below is mine unless it says otherwise.

- **Order:** Waiting tasks start in the order they were accepted. With several workers, they may finish in another order. The source page uses this order too.
- **Worker count:** It must be a positive integer. Zero, a negative number, a bool or another type raises `ValueError`. In C++, zero throws `std::invalid_argument`, as on the source page.
- **Not callable:** Submitting something that cannot be called raises `TypeError` at once. A call with the wrong arguments fails inside the task, so the handle reports it. C++ rejects both at compile time.
- **Submit after shutdown:** It raises `RuntimeError`, or `std::runtime_error` in C++, as on the source page. The rule also holds for a task that calls `submit` while the scheduler is draining.
- **Exceptions:** The handle carries every exception, including `SystemExit`. The worker survives and takes the next task.
- **Reading a handle:** `result` may be called many times. It raises `TimeoutError` when the timeout passes first, and a timeout of 0 only checks. A C++ `std::future` allows one `get()`.
- **Arguments:** C++ copies or moves them into the task, and `std::ref` asks for sharing. Python passes the same objects, so a later change to a list is visible to the task.
- **Repeated shutdown:** It is allowed. When several threads call it together, each call returns only after the workers have ended.
- **Shutdown from inside a task:** It raises `RuntimeError` and changes nothing, because a worker cannot join itself. C++ throws `std::logic_error`.
- **Forgotten shutdown in Python:** The workers are daemon threads, so unfinished work is lost when the program exits. Callers must use `with` or call `shutdown()`.
- **Priority rules:** A larger integer is more urgent, and negative values are allowed. Equal priorities start in arrival order. Plain `submit` uses priority 0. A running task is never interrupted. A bool or a non-integer raises `ValueError`.
- **Time rules:** A task may start exactly at `run_at` or later. The earliest `run_at` starts first, and equal times start in arrival order. A past time means "now". A bool, a non-number, an infinity or a NaN raises `ValueError`.
- **Timed shutdown:** Accepted tasks still wait for their set time, and `shutdown()` waits for them.
