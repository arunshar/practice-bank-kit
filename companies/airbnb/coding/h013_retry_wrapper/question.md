# h013: Configurable retry wrapper

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged on the page, mid level in one report | difficulty medium | frequency low | round tech screen, phone screen or onsite coding, 45 minutes, and also the AI-assisted onsite round | reported Aug 2026 (last on 19 Aug 2026) | mentions 2

**Source:** This is a reported Airbnb interview (Aug 2026). The source gave a list of requirements and coaching notes. It gave no examples and no constraints. The listing counts two related discussions, and the trend report counts one. The one interview report that we have says only that the AI coding round was a retry wrapper with Claude Code available.

## Problem

Some function calls fail for a short time and then work again, such as a call to another service. Write a class `Retryer` that runs a function for the caller and tries it again after a failure.

The default form is `Retryer(max_attempts, backoff)`. It must do the following:

- It runs the function that the caller gives it.
- When the function raises an exception, it waits for as long as `backoff` says, counts the attempt, and runs the function again.
- It stops when `max_attempts` attempts have been made, and it then raises the last exception.

The source names only the constructor. This bank adds the rest of the interface:

- `Retryer(...).call(func, *args, **kwargs)` runs `func` under the policy and returns its result.
- `Retryer(...).wrap(func)` returns a function that does the same on every call.
- `backoff.delay(attempt)` returns the seconds to wait after failed attempt number `attempt`. The first attempt is number 1.
- `Retryer` takes an optional keyword `sleep`, a function of one number, which is `time.sleep` by default. Tests pass a fake one.

The design must leave room for the extensions in the Variants section without a rewrite of the class.

## Examples

The source shows no examples. All six below are ours.

**Example 1:** `Retryer(3, FixedBackoff(2))` runs a function that raises, raises, and then returns `"ok"`. The result is `"ok"`, the function ran 3 times, and the waits were `[2, 2]`.

**Example 2:** `Retryer(3, LinearBackoff(1))` runs a function that raises `ConnectionError("a")`, `TimeoutError("b")` and `ConnectionError("c")`. The caller gets the same `ConnectionError("c")` object. The function ran 3 times and the waits were `[1, 2]`.

**Example 3:** These are the waits after failed attempts 1 to 5.

| Policy | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `FixedBackoff(3)` | 3 | 3 | 3 | 3 | 3 |
| `LinearBackoff(3)` | 3 | 6 | 9 | 12 | 15 |
| `ExponentialBackoff(1, cap=10)` | 1 | 2 | 4 | 8 | 10 |

**Example 4 (error filter):** Only `ConnectionError` and `TimeoutError` deserve another attempt, and `max_attempts` is 5. The function raises `ConnectionResetError` and then `ValueError("bad request")`. The caller gets the `ValueError` after 2 attempts and one wait.

**Example 5 (hooks):** `max_attempts` is 2 and the wait is 4. The function raises `e1` and then returns `"ok"`. The hook sees `on_attempt(1)`, `on_failure(1, e1, 4)`, `on_attempt(2)` and `on_success(2, "ok")`. When the second attempt raises `e2` as well, the last event is `on_failure(2, e2, None)`.

**Example 6 (circuit breaker):** The breaker opens after 3 failed attempts in a row and resets after 10 seconds. `max_attempts` is 2 and the wait is 1.

| Clock | Call | Result |
|---|---|---|
| 0 | fails twice | The error is raised after 2 attempts, and the breaker is still closed. |
| 1 | fails once | This is the third failure in a row. The breaker opens and the error is raised after 1 attempt. |
| 10 | any | `CircuitOpenError` is raised and the function does not run. |
| 11 | returns `"ok"` | The result is `"ok"` and the breaker is closed again. |

## Constraints

The source shows no constraints. These are ours:

- `max_attempts` is an integer of at least 1. Any other value raises `ValueError`.
- A wait is a finite number of seconds that is at least 0. Any other value raises `ValueError`.
- One `Retryer` can be used by many calls and many threads at the same time.

## Variants

The first four come from the source as extensions that the design must allow. The class names in them are the source's or this bank's.

1. **Wait policies:** Support fixed, linear, exponential, and exponential with jitter. The names here are `FixedBackoff(seconds)`, `LinearBackoff(step)`, `ExponentialBackoff(base, cap=60.0)` and `ExponentialJitterBackoff(base, cap=60.0, rand=random.random)`. The source gives the jitter rule `min(cap, base * 2**attempt) * (0.5 + random())`.
2. **Error filter:** An optional `is_retryable(error)` decides which exceptions deserve another attempt. `retry_on(*types)` builds one from exception types.
3. **Circuit breaker:** An optional `breaker` gives up after many failures in a row across calls. The names here are `CircuitBreaker(failure_threshold, reset_timeout, clock=time.monotonic)`, its property `state` (`"closed"`, `"open"` or `"half_open"`), and the exception `CircuitOpenError`.
4. **Hooks:** An optional list `hooks` holds `Hook` objects with `on_attempt(attempt)`, `on_success(attempt, result)` and `on_failure(attempt, error, delay)`, for logging or metrics.
5. **Async:** The source suggests preparing this one. `AsyncRetryer` takes the same arguments, and `await AsyncRetryer(...).call(func, ...)` runs a coroutine function. Its default `sleep` is `asyncio.sleep`.
6. **Idempotency key:** The source says that the API should show the need for an idempotency contract. This bank does it with `Retryer(...).call_with_key(func, ...)`, which passes the keyword `idempotency_key` to `func`.
7. **AI-assisted onsite round:** The task is the same, and Claude Code is available. You must still explain, test and correct what it writes. The source does not say how the round is organized.

## Follow-ups

The first four come from the source, and the last three are ours.

1. How does a new wait policy plug in without an edit to `Retryer`?
2. How do you handle async functions?
3. What happens with `KeyboardInterrupt`?
4. What happens when the operation is not idempotent, so that running it twice does harm?
5. How do you limit the total time of one call?
6. What goes wrong when several layers of a system all retry?
7. What do you check in a retry wrapper that an AI tool wrote?

## Assumptions

- **Attempt count:** `max_attempts` counts every run of the function, including the first one. The value 1 means that there is no retry.
- **Waits:** There is no wait after the last attempt. A wait of 0 is allowed, and `sleep(0)` is still called.
- **Raised error:** The caller gets the same exception object that the last attempt raised, with no wrapper around it.
- **Default filter:** Every `Exception` is retried when no filter is given. `KeyboardInterrupt`, `SystemExit` and `asyncio.CancelledError` are not subclasses of `Exception`, so they end the call at once. The hooks see no failure event for them.
- **Exponent:** The attempt number in the source's formula starts at 0. Our `delay` starts at 1, so it uses `2 ** (attempt - 1)` and the first wait is `base` before jitter.
- **Jitter and cap:** We keep the source's formula as given. The random factor is at least 0.5 and less than 1.5, so a wait can be longer than `cap`.
- **What the breaker counts:** Each failed attempt adds one, and not each failed call. A success sets the count to zero. An error that the filter rejects leaves the count unchanged, because the other side did answer.
- **Opening in the middle of a call:** When the breaker is not closed after a failed attempt, the call stops at once, does not wait, and raises the real error. When another call opens the breaker during the wait, the wait still runs to its end, and the real error is then raised if the breaker still refuses attempts. `CircuitOpenError` appears only when a call is refused before its first attempt.
- **Reset rule:** The breaker opens when the count reaches `failure_threshold`. It refuses calls while less than `reset_timeout` seconds have passed, and at exactly `reset_timeout` it lets one trial attempt through. Other calls are refused while the trial runs. A success closes the breaker. A failure that passes the filter opens it for another full `reset_timeout`.
- **Trial with no verdict:** If the trial ends with a rejected error or an interrupt, the breaker goes back to open and the next call may be the new trial.
- **State:** `state` changes only when an attempt is admitted or reported. It still says `"open"` after `reset_timeout` until the next call arrives.
- **Late results:** An attempt that began before the last state change does not affect the breaker when it ends.
- **Hook errors:** An `Exception` raised by a hook is logged and ignored, and the other hooks still run.
- **Async functions given to `Retryer`:** `call` raises `TypeError` for a coroutine function.
- **Idempotency key:** All attempts of one call get the same key, and each call gets a new key. A key that the caller passes is kept. A function that cannot accept the keyword, or whose signature Python cannot read, is refused with `TypeError` before it runs.
