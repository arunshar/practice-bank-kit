# h013 solution: Configurable retry wrapper

**Clarifying questions:**

- Does `max_attempts` include the first run? I assume that it does.
- Should the caller see the original exception or a wrapper? The task says the last exception, so I raise the same object.
- Which exceptions deserve another attempt by default? I assume every `Exception`, and the caller can narrow it.
- Is the function safe to run twice? The wrapper cannot know this, so I ask early.
- Does the breaker count failed attempts or failed calls, and when may it try again? The task leaves both open. I count attempts and allow one trial after a timeout.
- Will several threads share one object? I assume yes.

**Brute force:** Write one function with the loop, the wait formula, an `if` for each policy, the logging and the breaker counter inside it. It makes the same number of attempts, so its running time is the same: $O(m)$ steps of our own for $m$ attempts. Its weakness is change. Each new wait rule needs another branch in the loop, and a test of the loop needs real waiting.

**Optimal approach:** Split the work by the reason that it changes.

- `Retryer` owns only the loop. It counts attempts, catches errors, sleeps and raises.
- A wait policy is an object with one method, `delay(attempt)`. It returns a number and never sleeps.
- The filter is a function from an error to a yes or no.
- A hook only watches. It cannot change the result.
- The breaker is a separate object with its own lock, because it is the only part that remembers anything between calls.

The key insight is that deciding and waiting are different jobs. The method `failed` makes the whole decision and returns either a delay or `None`. The loop is then the only place that sleeps. Tests pass a fake `sleep` and a fake clock, so they finish at once. The async version reuses every decision and changes only two lines, which are the call and the sleep.

The base answer fits in a few lines, and I would write it first:

```python
def call(self, func, /, *args, **kwargs):
    for attempt in range(1, self._max_attempts + 1):
        try:
            return func(*args, **kwargs)
        except Exception as error:
            if attempt == self._max_attempts or not self._is_retryable(error):
                raise
            delay = self._backoff.delay(attempt)
        self._sleep(delay)
```

**Why it is optimal:** Take the case with no breaker, and suppose every failure is one that the filter accepts. The wrapper cannot return a result before some attempt succeeds, and it may not give up before attempt $m$. So any correct wrapper runs the function exactly until the first success, or $m$ times if there is none. Ours does exactly that. Our own work for each attempt is constant, apart from the hooks and the caller's own policy code, so no correct wrapper makes fewer runs or grows more slowly in $m$.

**Complexity:** Let $m$ be the number of attempts made and $h$ the number of hooks.

- **Time:** Our own work is $O(m \cdot (1 + h))$, plus the time of the function and the waits.
- **Space:** It is $O(1)$ for each call. The loop does not use recursion, so 5,000 attempts do not reach Python's recursion limit.
- **Total wait:** Without a breaker, a call that makes $m$ attempts waits $m - 1$ times. The sum is $(m-1)s$ for a fixed wait $s$, $s \cdot m(m-1)/2$ for the linear rule, and $b(2^{m-1} - 1)$ for the exponential rule while the cap $c$ is not reached. With the cap, the sum without jitter is at most $(m-1)c$.

**Variants:**

1. **Wait policies:** Each one is a small class. Jitter wraps the exponential class and multiplies by $0.5 + r$ with $0 \le r < 1$. The average factor is 1, so the average wait does not change, but clients that failed together no longer return together. The source's formula can pass the cap by almost 50%. If the cap must be strict, apply `min(cap, ...)` after the jitter. Another common choice is full jitter, a random wait between 0 and the capped value, which spreads clients more but can wait almost nothing.
2. **Error filter:** `retry_on(ConnectionError, TimeoutError)` covers the usual case, and a function can also read a status code from the error. A good service filter accepts timeouts and 5xx codes and rejects most 4xx codes, because a bad request stays bad.
3. **Circuit breaker:** It has three states. Closed lets attempts through and counts failures in a row. Open refuses them. Half open lets one trial through. Every state change raises a generation number, and an attempt reports with the number that it was given. A slow attempt from an earlier state is then ignored. The `finally` block gives back a trial that ended without a verdict. Without it, one `KeyboardInterrupt` during a trial would leave the breaker refusing every later call.
4. **Hooks:** The base class has empty methods, so a subclass writes only what it needs. Hook errors are logged and swallowed, because a broken metrics client must not fail a booking.
5. **Async:** `AsyncRetryer` awaits the function and awaits the sleep. It builds a new coroutine for each attempt, because a coroutine can be awaited only once.
6. **Idempotency key:** `call_with_key` makes the key once, before the first attempt, and sends the same key each time.
7. **AI-assisted round:** See the answer to follow-up 7.

**Follow-ups:**

1. **A new wait policy:** I write a class with `delay(attempt)` and pass an instance. `Retryer` calls only that method, so it does not change. The tests do this with a Fibonacci policy. `Backoff` is a `Protocol`, so the new class does not even need to inherit from it.
2. **Async functions:** I use a separate class. A sync wrapper around a coroutine function would get a coroutine object back, see no exception and never retry, so `Retryer.call` refuses it with `TypeError`. `time.sleep` inside async code would also block every other task. `asyncio.CancelledError` is not an `Exception`, so a cancelled task stops at once. It was a subclass of `Exception` before Python 3.8, so older code must exclude it by hand.
3. **KeyboardInterrupt:** I catch `Exception` and not `BaseException`. `KeyboardInterrupt` and `SystemExit` then pass straight through, and the user can stop the program. An interrupt during the wait also ends the call, because the sleep is outside the `try`.
4. **Not idempotent:** A timeout does not tell us whether the work was done. A retried payment can charge twice. The wrapper cannot fix this alone, because the receiver has to spot the duplicate. The caller sends one key per logical operation, and the receiver stores the key with the result and returns the stored result for a repeat. `call_with_key` makes that contract visible and refuses a function that has no place for the key. If the receiver cannot remove duplicates, I retry only errors that prove the work never started, such as a refused connection, or I do not retry.
5. **Total time:** I add a deadline that uses a monotonic clock. Before each wait, I give up if the wait would end after the deadline. The wrapper cannot stop a function that hangs, so each attempt also needs its own timeout, such as a socket timeout. If the server sends a `Retry-After` value, I wait at least that long.
6. **Several layers that retry:** The attempts multiply. Three layers with 3 attempts each can send $3^3 = 27$ requests to the lowest service, at the moment when it is weakest. I retry in one layer, usually the one closest to the failure. I also add a retry budget, for example a limit on retries as a share of normal requests, and the breaker stops the rest.
7. **Reviewing AI code:** I read the diff for these points and write a failing test for each problem before I fix it.
   - The code catches `Exception`, and it has no bare `except`.
   - `max_attempts=3` runs the function 3 times, not 4.
   - It does not sleep after the last attempt or before the first one.
   - It raises the original error, and it does not return `None` at the end of the loop.
   - A new call starts a new count, so no counter lives on the shared object.
   - Jitter is applied, the exponent starts at the right number, and a large attempt number does not overflow.
   - The tests use a fake sleep and include the failure path.

**Pitfalls:**

- `2.0 ** 1024` raises `OverflowError` in Python. The code returns the cap in that case.
- `raise last_error or CircuitOpenError()` hides the real error when its class defines `__len__` and the length is 0. Compare with `None`.
- `bool` is a kind of `int`, so `max_attempts=True` would pass a careless check.
- A success handler inside the `try` block can have its own error caught and retried. The code puts it in `else`.
- `time.time()` can jump when the system clock is corrected. The breaker uses `time.monotonic`.
- A lock must not be held while the function runs or while the thread sleeps. The breaker holds its lock only for a few assignments.
- A retry of every `Exception` also retries bugs such as `TypeError`. That is the default the task asks for, so I tell the caller to pass a filter in real use.

**How to say it in the interview:**

The source's practice target is a sync version with a pluggable wait and an error filter in less than 25 minutes.

1. "I will confirm two rules first. `max_attempts` includes the first run, and the caller gets the original last exception."
2. "I will write the loop with a wait policy object and an injected sleep, so my tests never wait." Write the base version and run three tests: success after failures, all attempts fail, and one attempt only.
3. "Next I add the filter and the exponential policy with jitter. Jitter matters because clients that fail together would otherwise come back together."
4. "Hooks only observe, so I log their errors and go on."
5. "The breaker is the only part with memory across calls, so it gets its own class and lock. I will count failed attempts and allow one trial after a timeout. Does that match what you want?"
6. "The last risk is an operation that is not idempotent. The wrapper can carry a key, but the receiver has to remove the duplicates."
