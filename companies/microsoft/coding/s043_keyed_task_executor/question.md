# s043: Thread-safe multi-key bounded task executor

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Infra Eng, SWE | **Level:** untagged (the trend guide names it as an example of a Senior or Principal implementation question) | **Round:** phone screen (60 min) | **Reported month:** Aug 2026 | **Difficulty:** hard | **Mentions:** 1

**Source:** a reported Microsoft interview (Aug 2026). The source gives the two method signatures, the rules and some advice. It gives no examples, no variants and no list of follow-ups. The candidate had about 25 minutes for the whole implementation, because a long resume talk came first.

## Problem

Write an executor that runs tasks on background threads. Every task arrives with a string key, and the key decides which tasks must wait for each other.

You also define what a `Task` is. The source gives these two signatures:

```text
boolean submit(String key, Task task)
shutdown(int timeout)
```

The executor must follow these rules:

- **Order within a key:** Tasks with the same key execute in the order in which they were submitted.
- **Different keys:** Tasks with different keys may execute at the same time.
- **Running limit:** At most 4 tasks run at any moment.
- **Total bound:** The number of waiting tasks plus running tasks never goes above 1,000.
- **Result of `submit`:** It returns `false` once shutdown has begun, and also when one more task would break the total bound. In every other case it returns `true`.
- **`shutdown(timeout)`:** It gives the running tasks until the timeout to finish. It cancels every task that has not started. Then it returns.

Any number of threads may call these methods at the same time.

The practice file uses this Python interface:

- `Task` has `run()`, which does the work, and `cancel()`, which is called when the task is dropped before it starts.
- `KeyedTaskExecutor(max_running=4, capacity=1000, on_error=None)` makes the two limits adjustable, so that small tests are possible.
- `submit(key, task)` returns `True` or `False`.
- `shutdown(timeout_ms)` also returns a bool. It is `True` when no task is still running.
- `counts()` returns the number of waiting tasks and the number of running tasks.

## Examples

The source shows no examples. All four below are mine.

**Example 1:** two keys and the default limits.

```text
submit("A", a1) -> true     a1 runs for a long time
submit("A", a2) -> true
submit("B", b1) -> true
b1 may start and finish while a1 is running
a2 starts only after a1 has ended
```

**Example 2:** the total bound, with max_running = 1 and capacity = 3.

```text
submit("a", t1) -> true     t1 is running
submit("a", t2) -> true
submit("b", t3) -> true     1 running + 2 waiting = 3
submit("c", t4) -> false    4 would break the bound
t1 ends                     1 running + 1 waiting = 2
submit("c", t5) -> true
submit("c", t6) -> false
```

**Example 3:** a failing task, with max_running = 1.

```text
submit("a", bad)  -> true   bad raises an error
submit("a", good) -> true
on_error receives ("a", bad, the error), and then good runs normally
```

**Example 4:** shutdown with mixed work, with max_running = 1.

```text
submit a1, a2 (key "a"), b1 (key "b"), a3 (key "a")
a1 is running and needs 50 ms more
shutdown(4000) -> cancels a2, a3 and b1, waits for a1, and returns true after about 50 ms
submit("a", late) -> false
```

## Constraints

- At most 4 tasks run at once.
- At most 1,000 tasks are waiting or running.
- The source sets no limit on the number of keys, the number of callers or the length of a task.

## Variants

The source shows none. The one below is mine.

1. **Wait for room (mine):** `WaitingKeyedTaskExecutor.submit_wait(key, task, timeout_ms)` waits for a free place when the executor is full. It returns `False` when the time runs out first, or when shutdown has begun or begins during the wait.

## Follow-ups

The source lists no follow-ups. Numbers 1 to 4 turn its advice into questions, and the rest are mine.

1. **Cancellation (from the source's advice):** What does it mean to cancel a task, and what happens to a task that outlives the timeout?
2. **Task errors (from the source's advice):** How does an exception in one task affect later tasks with the same key?
3. **Invariants (from the source's advice):** Which statements about the state must hold every time the lock is free?
4. **Testing (from the source's advice):** How do you test order, the running limit, the exact bound and the three shutdown cases?
5. **Simpler design (mine):** Why not hash each key to one of four single-thread workers?
6. **Fairness (mine):** One key receives thousands of tasks. Do the other keys suffer?
7. **Lock contention (mine):** What changes when tasks are tiny and many threads submit?
8. **Results (mine):** How would a caller get a task's return value?
9. **Several machines (mine):** How do you keep the order per key when one process is not enough?

## Assumptions

The source leaves these points open. Each choice below is mine unless it says otherwise.

- **Timeout unit:** The timeout is an integer in milliseconds. The source says to ask about this. A negative number, a bool or another type raises `ValueError`. A timeout of 0 checks once and does not wait.
- **Bound at the edge:** `submit` refuses exactly when waiting plus running tasks already equal the capacity. The source says the rejection rule was worded inconsistently with "at most 1,000", and it says to confirm this reading.
- **Submission order:** When several threads submit with the same key at once, the order is the order in which the calls take effect inside the executor. If one call returns before another begins, the first call is earlier.
- **Order across keys:** The rules promise nothing. The practice code lets keys take turns, and one test checks this.
- **When a task has started:** A task counts as running from the moment a worker takes it. Shutdown does not cancel it after that moment.
- **When a task has ended:** Its place becomes free after `run()` has returned or raised, and after any error has been reported.
- **Cancel:** The executor calls `cancel()` once for each dropped submission, on the thread that called `shutdown`. Within one key, the calls follow submission order. A refused task gets no `cancel()` call, because the caller already knows from `False`.
- **Task that outlives the timeout:** `shutdown` returns `False` and the task keeps running in the background. Python cannot stop a thread safely.
- **Slow cancel hooks:** The timeout covers the wait for running tasks. A `cancel()` that takes a long time can make `shutdown` return later than the timeout.
- **Task errors:** An exception does not stop later tasks with the same key. It goes to `on_error(key, task, error)`, or to the log when no handler was given. An error raised by `cancel()` goes to the same place.
- **Repeated shutdown:** It is allowed. Each call waits up to its own timeout, and no task is cancelled twice.
- **Shutdown from inside a task:** It raises `RuntimeError` and changes nothing, because the task would wait for itself.
- **Submit from inside a task:** It is allowed. The running task still occupies its own place.
- **Bad arguments:** A key that is not a string, or a task that is not a `Task`, raises `TypeError`. The empty string is a valid key. A limit that is not a positive integer raises `ValueError`.
- **Same object twice:** Submitting one task object twice counts as two submissions.
- **Waiting for room (variant):** Several blocked callers may get in, in any order. A plain `submit` may take a free place before them.
