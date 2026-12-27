# t016: Circuit breaker with primary and replica failover

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** phone screen and onsite coding (length not shown) | **Difficulty:** medium | **Frequency:** single report | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Databricks interview (Aug 2026). The question page gives a full statement, sample code and tests. The page writes the interface in Java, and this bank uses Python.

## Problem

A service that keeps failing should not receive more traffic, because the extra calls slow everyone down and delay its recovery. A circuit breaker sits in front of the service and decides whether each call may run.

**Part 1, one breaker:** Write a generic, thread-safe class `CircuitBreaker(failure_threshold, recovery_timeout)`.

- `call(operation)` takes a function with no arguments. It runs the function through the breaker and returns its result.
- `get_state()` returns `"CLOSED"`, `"OPEN"` or `"HALF_OPEN"`.

| State | What a call does |
|---|---|
| CLOSED | The operation runs. |
| OPEN | The call is rejected at once, and the operation does not run. |
| HALF_OPEN | One trial call runs, to learn whether the service is back. |

| From | To | When |
|---|---|---|
| CLOSED | OPEN | `failure_threshold` calls in a row have failed |
| OPEN | HALF_OPEN | the recovery timeout has ended |
| HALF_OPEN | CLOSED | the trial succeeds |
| HALF_OPEN | OPEN | the trial fails |

**Part 2, the database servers:** This is the headline form of the question. A database has one primary and two secondary replicas. Write `ReplicaRouter()` with `execute(operation)`.

- Every server has its own breaker, and two failures in a row open it.
- A request tries `primary`, then `secondary_1`, then `secondary_2`. A server is skipped when its breaker rejects the attempt.
- The caller passes the database operation as a callback. In this bank it is `operation(server_name)`.
- The outcome changes only the breaker of the server that was tried.
- The first success is returned. If every server is skipped or fails, the caller learns that the database is unavailable.
- `get_state(server)` returns the state of one server's breaker. I added this method so that tests can see the state.

## Examples

Examples 1 to 5 come from the source. Example 6 is mine.

**Example 1:** The threshold is 3 and the timeout is 5 s. Three calls raise "Service down", and each error reaches the caller. The fourth operation would return "Success", but it does not run. The caller gets the error `Circuit is OPEN. Request blocked.`

**Example 2:** The threshold is 2 and the timeout is 2 s. Two calls fail, and the circuit opens. After 2100 ms, a call that returns 42 runs as the trial. The caller gets 42, and the state is CLOSED.

**Example 3:** The threshold is 1 and the timeout is 1 s. One call fails. After 1100 ms the trial raises "Still failing". The state is OPEN again.

**Example 4:** The threshold is 3. The outcomes are fail, fail, success, fail, fail. The state is still CLOSED.

**Example 5:** Ten threads with ids 0 to 9 share a breaker with threshold 5 and timeout 1 s. An id divisible by 3 fails, and the others return their id. All ten calls finish.

**Example 6:** The router uses a timeout of 10 s. The primary is down until time 9.

| Request | Time | Servers tried | Result from | Primary's breaker afterwards |
|---|---|---|---|---|
| 1 | 0 | primary, secondary_1 | secondary_1 | CLOSED, one failure |
| 2 | 0 | primary, secondary_1 | secondary_1 | OPEN |
| 3 | 9 | secondary_1 | secondary_1 | OPEN |
| 4 | 10 | primary | primary | CLOSED |

## Constraints

- `failure_threshold` is between 1 and 100.
- `recovery_timeout` is between 1 ms and 1 hour. This bank passes it in seconds.
- Many threads may use one breaker at the same time.
- The breaker works with any result type.
- An error raised by the service must reach the caller of `CircuitBreaker.call`.

## Variants

- **Variant 1, failures among recent requests:** Open the circuit on 5 failures among the last 10 requests, in place of 5 in a row. Write `SlidingWindowCircuitBreaker(window_size, failure_threshold, recovery_timeout)`. The source uses 10, 5 and 5 s.
- **Variant 2, replica routing:** The title list also shows the question under a name about database replica routing. Only that title was visible. I treat it as Part 2.

## Follow-ups

1. How do you measure in production whether the breaker works well? The coding form passes a `metrics` object with `record_success`, `record_failure`, `record_rejection` and `record_state_transition`. `CountingMetrics` keeps totals, and its `summary()` returns them.
2. What if only certain errors should count? Examples are only timeouts, everything except validation errors, or only HTTP 5xx errors. The coding form passes `counts_as_failure(error)`.
3. Can the rule be N failures out of the last M requests? This is Variant 1.
4. What should the caller do while the circuit is open? The coding form is `call_with_fallback(breaker, operation, fallbacks)`. Examples are a cached value, an empty list, or a chain of cache, second service and default.
5. Would you use atomic variables or a lock? The source discusses this choice in its solution.

## Assumptions

- **Exact timeout:** A trial is allowed when at least `recovery_timeout` seconds have passed since the circuit opened. The page's own code asks for strictly more than the timeout. The two differ only at one exact instant, and no example covers it.
- **Start of the wait:** The wait starts when the failure that opens the circuit is recorded. A failed trial starts a new full wait. Rejected calls do not extend it.
- **State between calls:** `get_state()` reports OPEN until a call is admitted as the trial, even if the timeout has passed. The source behaves this way too.
- **One trial:** HALF_OPEN runs one trial at a time. Other calls are rejected with the same message as in OPEN.
- **Calls that finish late:** A call may start in one state and finish after the breaker has changed state. Its result still reaches its caller, but it no longer affects the breaker.
- **Order in a row:** With several threads, "in a row" follows the order in which calls finish.
- **Rejection:** `call` raises `CircuitOpenError`, so a caller can tell it from a service error.
- **Unavailable:** The source does not say whether this is a value or an exception. `execute` raises `AllServersUnavailableError`, because a query may return None. Its `errors` dictionary holds one exception per server.
- **Router timeout:** The source gives no value for the three servers. The default is 5 s, and the caller can change it.
- **Errors that do not count:** They reach the caller, and they neither add to the failures nor reset them. If a trial ends this way, the state stays HALF_OPEN and the next call is the new trial. The router passes such an error to the caller at once and tries no other server.
- **Which errors are caught:** Failures are subclasses of `Exception`. A `KeyboardInterrupt` counts as nothing and frees the trial slot.
- **Window rules:** The window holds counted results from the CLOSED state only. The circuit opens only on a failure, when the window is full and has enough failures. The window starts empty after each recovery, and one failed trial reopens the circuit. The source leaves the last two points open.
- **Fallbacks:** They run after a rejection and after a service error. One that returns `NO_VALUE` or raises is passed over. None is a valid value. If none helps, `FallbackError` is raised.
- **Metrics:** Durations are in seconds. `record_failure` receives every `Exception` from an operation, even one that does not count for the breaker. An error inside a metrics method is ignored.
- **Settings:** A value outside its range raises `ValueError`. So do an empty or repeated server list, an unknown server name, and a threshold larger than the window. A boolean is not accepted as an integer.
- **Clock:** `clock()` returns seconds and never goes back. A test can pass its own clock.
