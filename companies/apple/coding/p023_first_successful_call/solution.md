# Solution to p023: First successful result from concurrent backend calls

**Clarifying questions:**

- Are the client calls awaitable, or do they block a thread? This decides the tool.
- Does "fail" mean only an exception, or can a normal response also be a failure?
- Does one timeout cover the whole group? The source says yes.
- If every call fails early, may I return at once? I assume yes.
- Must the losing calls be stopped, or may I ignore their results? The source allows both.
- Are the calls safe to repeat? Running all of them is risky if they write data.

**Brute force:** Run the calls one after another and stop at the first success. The time is the sum of the delays, and a slow first backend can use the whole timeout while a fast one waits. This also breaks the rule that all calls start together. A second simple version starts everything and waits for all calls with `gather`. It takes as long as the slowest call, up to the timeout, even when the first success came early.

**Optimal approach:** Start one task per call and create one shared future named `decision`. Every task runs a small callback when it ends.

1. The first success puts its task into `decision`.
2. A failure only lowers the count of unfinished calls.
3. When the count reaches zero with no success, the callback puts `None` into `decision`.
4. The main coroutine waits for `decision` alone, with the time left until one fixed deadline.
5. A `finally` block cancels every task and waits for the cleanup.

The key insight is that the caller needs one event, which is "the race is decided". It does not need to wake up for each failure.

The page's suggested code calls `asyncio.wait` on the whole pending set in a loop with `FIRST_COMPLETED`. That code is short and fine for a few backends. However, each call to `asyncio.wait` adds a callback to every pending task and removes it again. If failures arrive one at a time, the work grows to $O(n^2)$. I timed that loop against this solution on a virtual clock, with $n - 1$ failures at different times and then one success.

| n | Loop over the pending set | One shared future |
|---|---|---|
| 1,000 | 0.16 s | 0.01 s |
| 4,000 | 2.8 s | 0.04 s |
| 10,000 | 18.7 s | 0.10 s |

These numbers come from one run on one laptop with Python 3.14, so only the growth matters.

`predict_first_success` gives the expected answer without waiting. It returns the result with the smallest delay among successes with $delay \le timeout$. It is a good check for the race, but it does not replace the race, because real delays are unknown in advance.

**Why it is optimal:** Let $d^*$ be the smallest delay of a successful call. No value exists before $d^*$, so no correct method can return one earlier. The race returns at $d^*$ plus the scheduling overhead. If every call fails, the answer is not known until the last failure or the timeout, and the race stops at the earlier of the two.

For the work, suppose an algorithm skips one call, and every call it reads has a delay of at least 1. The skipped call could be a success at delay 0 with a new value, which would change the answer. So the algorithm must look at all $n$ calls in the worst case, and $O(n)$ is the best possible growth for `predict_first_success`.

**Complexity:**

- `predict_first_success` takes $O(n)$ time and $O(1)$ extra space.
- `first_success_async` runs $O(1)$ bookkeeping per call, so that part is $O(n)$ time and $O(n)$ space. The event loop keeps its timers in a heap, so simulated sleeps add $O(n \log n)$.
- `first_success_blocking` does $O(n)$ bookkeeping and uses $n$ threads.

**Variants:**

- **General form:** `first_success_async` takes functions that return awaitables. A wrapper coroutine calls each one, so an exception raised before the first `await` also counts as a failure.
- **Blocking calls:** `first_success_blocking` starts one daemon thread per call. Each thread puts its finish time and outcome into a queue. The caller reads the queue until a success, the last failure or the deadline. Python has no safe way to kill a thread, so each call receives a shared stop event. This version suits a small group of backends. For thousands of calls I would use the awaitable version.
- **Java:** `ExecutorService.invokeAny(tasks, timeout, unit)` provides this behavior. It returns one successful result, cancels the unfinished tasks, and throws `TimeoutException` or `ExecutionException` otherwise. Know the library call, and still be ready to build it by hand.

**Follow-ups:**

1. **All failed or timed out:** The code raises `AllCallsFailed`, which carries every error in call order, or `CallsTimedOut`. Both share a base class, so a caller who does not care can catch one type. The first case suggests an outage, and the second suggests slow backends or a short timeout.
2. **Losing calls:** Cancellation in `asyncio` raises `CancelledError` inside the call at its current `await`. I wait for the cleanup so that no task or connection leaks. The cost is that a call that swallows cancellation can hold up the return beyond the deadline. If latency matters more, I would hand the cancelled tasks to a background set and return at once. Cancelling the client side does not prove that the server stopped its work.
3. **Limit on running calls:** Put an `asyncio.Semaphore(k)` inside the wrapper, around `await call()`. Calls that wait for a slot still use up the global timeout. With the limit, a slow group can block a fast backend, so I would put the most reliable backends first.
4. **Fewer requests:** Send a hedged request. Start one call, and start the next one only when the first fails or passes a chosen delay, such as its usual 95th percentile latency. This adds little load in the normal case and still protects against a slow backend.
5. **Calls that write data:** Several backends may finish the write, even after a cancel. Each request then needs an idempotency key, which lets the server detect repeats. Otherwise I would not race the writes at all.
6. **Testing:** The tests run the event loop on a virtual clock that jumps to the next timer. Therefore they check exact finish times and need no real waiting. A few tests use real threads with wide time gaps.

**Pitfalls:**

- A new timeout for each wait lets a series of failures extend the total. Compute one deadline and use the time left.
- The deadline needs a monotonic clock, because the wall clock can jump. Inside `asyncio`, `loop.time()` is the clock that the timers use.
- `asyncio.wait_for(asyncio.gather(...))` is wrong here, because `gather` passes on the first exception. `FIRST_COMPLETED` alone is also wrong, because the first call to finish may be a failure.
- `except Exception` does not catch `CancelledError`, which derives from `BaseException`. Check `task.cancelled()` before `task.exception()`.
- A truth test such as `if value:` drops valid results like `0`. The problem allows a result of 0.
- `with ThreadPoolExecutor()` waits for the running calls when the block ends, so the function can return long after the winner. The default worker count can also stop all calls from starting together.
- Lambdas in a loop need default arguments, such as `lambda d=d, r=r: ...`. Without them every call uses the last pair.
- Losing tasks that failed must have their exceptions read. Otherwise `asyncio` logs "Task exception was never retrieved".
- If a call blocks the event loop with `time.sleep` or heavy computation, no other call can progress and the timeout cannot fire on time. The call can even end late and look like a winner, because its callback runs before the timer. My wrapper compares the clock with the deadline after each call, so a late value is rejected.

**How to say it in the interview:**

1. "I want the first success, so a failure must not end the race. One deadline covers the group."
2. "I will ask whether the clients are awaitable or blocking. I will write the awaitable version first."
3. "I start all tasks, and each one reports to a single shared future. The first success decides it, and so does the last failure."
4. "The caller waits on that future with the time left. A `finally` block then cancels the rest, so nothing leaks on success, timeout or outside cancellation."
5. "I will run it on four cases, which are a failure before a success, a success after the timeout, all failures, and a result of 0."
6. "In production I would add hedging to cut the load, and I would check that the calls are safe to repeat."
