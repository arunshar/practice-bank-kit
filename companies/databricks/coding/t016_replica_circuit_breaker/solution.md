# Solution t016: Circuit breaker with primary and replica failover

**Clarifying questions:**

- Does "failures" mean failures in a row or failures in some period? The base form counts them in a row.
- How many trial calls may run in HALF_OPEN? The statement says one, so I must enforce it when threads race.
- What happens at exactly the timeout? I allow the trial.
- What does the caller see when all servers fail? I raise one exception that holds the cause for each server.
- Are the operations reads, or can they also be writes? Sending a write to a replica needs more than a breaker, as follow-up 6 below explains.
- Does the callback have its own timeout? A breaker sees a slow call only after it ends.

**Brute force:** Keep a log of every finished call with its time and outcome. Rebuild the state from the full log before each call, and hold one lock during the whole call, including the operation. With $n$ past calls, each decision costs $O(n)$ time and the log needs $O(n)$ memory. The lock also makes all threads wait for one slow operation, and a sick service is often slow. The randomized tests use this replay as the reference.

**Optimal approach:** The future of the breaker depends on very little: the state, the number of failures in a row, the time it opened, and whether a trial is running. The key insight is to split each call into three steps and to lock only the first and the last.

1. **Admit:** Take the lock and decide. CLOSED admits the call. OPEN moves to HALF_OPEN if the timeout has ended. HALF_OPEN admits the call only if no trial is running, and it marks the trial as running in the same locked step.
2. **Run:** Release the lock and run the operation. Healthy calls can overlap.
3. **Record:** Take the lock again and apply the outcome.

The second insight concerns calls that finish late. The state may change between steps 1 and 3. I keep a generation number that grows by one at every state change. Each call remembers the generation that admitted it. If the number has changed by step 3, the outcome belongs to an older period, and the breaker ignores it. Without this check, an old success could close the circuit while the real trial is still running.

The router is then a short loop. It holds the server order and one breaker per name. It runs `operation(name)` through that server's breaker and returns the first success. The router knows nothing about states, and the breaker knows nothing about servers.

Here is one server with threshold 2 and timeout 10:

| Time | Event | State | Failures in a row | Generation |
|---|---|---|---|---|
| 0 | call fails | CLOSED | 1 | 0 |
| 1 | call fails | OPEN | 0 (cleared) | 1 |
| 5 | call is rejected | OPEN | 0 | 1 |
| 11 | trial is admitted | HALF_OPEN | 0 | 2 |
| 11 | trial succeeds | CLOSED | 0 | 3 |

**Why it is optimal:** Each breaker step does a fixed number of operations, and no method can do less than constant work per call. The memory is also constant. For the router, take a request where every breaker admits the attempt and the first $s-1$ servers fail. The fixed order forces it to try all $s$ servers, so $O(s)$ is needed. For the window rule, results leave in the order they came. Whether the circuit opens after the next results depends on when each old failure leaves, so the code keeps the individual results. I do not claim that $O(M)$ memory is the smallest possible for every pair of settings.

**Complexity:** These costs leave out the operation itself. $s$ is the number of servers and $M$ is the window size.

| Part | Time per call | Memory |
|---|---|---|
| `CircuitBreaker` | $O(1)$ | $O(1)$ |
| `SlidingWindowCircuitBreaker` | $O(1)$ amortized | $O(M)$ |
| `ReplicaRouter` | $O(s)$, which is constant for 3 servers | $O(s)$ |
| `CountingMetrics` | $O(1)$ amortized per event | grows by one entry per state change |

**Variants:**

- **Failures among the last $M$ requests:** Keep the last $M$ outcomes in a queue, plus the number of failures in it. A new result enters, the oldest one leaves, and the count changes by at most one each time. The page's version scans the whole window on every failure, which costs $O(M)$. The base class handles states and threads, and the subclass replaces only the opening rule.
- **What the page's window code misses:** It does not clear the window when the circuit closes, so one new failure can reopen it because of old results. After a failed trial it reopens only if the window still has enough failures. I clear the window on every state change, and a failed trial always reopens the circuit.
- **Replica routing:** This is `ReplicaRouter`.

**Follow-ups:**

1. **Metrics:** Count successes, failures, rejections and state changes, and measure latency. `CountingMetrics` shows the four hooks. The rates alone do not show whether the breaker works well, so I would check three things. The caller's latency should drop soon after the circuit opens. The circuit should not switch often between OPEN and HALF_OPEN, because that suggests a timeout that is too short. Rejections should be rare while the server is healthy by its own health check. I would label each metric by server and alert on time spent in OPEN. The hooks run outside the lock, so two threads may report events in a slightly different order from the real one. A production sink should also cap the stored list of transitions.
2. **Only certain errors count:** Pass a function that looks at the error. Timeouts, refused connections and HTTP 5xx count. A validation error or a wrong password does not, because the server answered correctly. An uncounted error during a trial needs care. The page's code records nothing, so a design with one trial slot would stay in HALF_OPEN forever. My `finally` block always frees the slot. Another fair choice is to treat such an error as a success, because the server did respond.
3. **N out of the last M:** Use Variant 1. It catches a server that fails half of its calls, which a count in a row can miss for a long time. It costs $O(M)$ memory. It also reacts late on low traffic, because the window must fill first. A time-based window with a minimum number of calls is the usual next step.
4. **Fallback while open:** Choose it by what the data means. A cached profile with a note about its age is fine, and an empty recommendation list is fine. A made-up account balance is not, so that call should fail clearly. `call_with_fallback` tries each source in order. Count fallback use as a metric, or an outage can stay hidden. A fallback service needs its own breaker and timeout.
5. **Atomics or a lock:** The page recommends atomics for speed. A lock around the whole call is indeed slow, but my lock covers only a few assignments. It is easier to prove correct, because state, count, time and trial flag change together. With separate atomic variables, a thread can see a new state with an old count. In Java I would put all fields in one immutable snapshot and swap it with compare-and-set, as shown below. I would measure contention before I switched.
6. **Writes and stale reads (my addition):** A replica may lag behind the primary, so a read after failover can be old. Send writes only to a server that accepts writes. A timeout does not tell you whether the write happened, so a retry needs an idempotency key. Promoting a replica to primary is the job of the database's failover system, and a client-side breaker must not do it.
7. **Many clients (my addition):** Each process has its own breaker, so 500 processes can send up to 500 trials at about the same time. Add random jitter to the timeout, and let it grow after each failed trial. Sharing breaker state in a central store adds a new dependency, so I would avoid it at first.

**Problems in the page's sample code:**

- Examples 2 and 3 call failing operations without a try block. As written, the first exception ends the program. The intended results are correct, and the tests catch those errors.
- HALF_OPEN is not limited to one trial. Only calls that read OPEN take part in the compare-and-set race. A call that reads HALF_OPEN goes straight to the service.
- A late failure refreshes the last failure time while the circuit is OPEN, which extends the wait. A late success in HALF_OPEN closes the circuit.
- The tests sleep for real time. A clock passed in as a function makes them fast and repeatable.

**Java sketch without locks:** I did not compile or run this code, because this machine has no Java runtime. It covers the base rules only.

```java
record Snap(State state, int failures, long openedAt, long generation) {}
private final AtomicReference<Snap> ref =
    new AtomicReference<>(new Snap(State.CLOSED, 0, 0L, 0L));

public T call(Supplier<T> op) {
    Snap seen = ref.get();
    if (seen.state() != State.CLOSED) {
        Snap trial = new Snap(State.HALF_OPEN, 0, 0L, seen.generation() + 1);
        boolean mayTry = seen.state() == State.OPEN
            && System.nanoTime() - seen.openedAt() >= timeoutNanos
            && ref.compareAndSet(seen, trial);   // one winner runs the trial
        if (!mayTry) throw new IllegalStateException("Circuit is OPEN. Request blocked.");
        seen = trial;
    }
    long generation = seen.generation();
    try {
        T result = op.get();
        ref.updateAndGet(s -> next(s, generation, true, System.nanoTime()));
        return result;
    } catch (Throwable e) {
        ref.updateAndGet(s -> next(s, generation, false, System.nanoTime()));
        throw e;
    }
}

private Snap next(Snap s, long generation, boolean ok, long now) {
    if (s.generation() != generation) return s;          // late result
    if (ok) return s.state() == State.HALF_OPEN
        ? new Snap(State.CLOSED, 0, 0L, generation + 1)
        : new Snap(State.CLOSED, 0, 0L, generation);
    if (s.state() == State.HALF_OPEN || s.failures() + 1 >= threshold)
        return new Snap(State.OPEN, 0, now, generation + 1);
    return new Snap(State.CLOSED, s.failures() + 1, 0L, generation);
}
```

**Where breakers are used:** The page names calls between microservices, databases under too much load, external APIs with call limits, and consumers of a message queue whose target system is down.

**Pitfalls:**

- Holding the lock while the operation runs makes every caller wait for the slowest call.
- Checking for HALF_OPEN and claiming the trial in two separate steps lets two threads win.
- Forgetting to free the trial slot after an unusual error blocks the service forever.
- One breaker for all three servers would block healthy replicas when only the primary fails.
- Treating a None result as a failure sends good requests to a replica.
- Using wall-clock time lets a clock correction shorten or lengthen the wait. Use a monotonic clock.
- A breaker does not replace a timeout. A call that hangs never reports a failure.
- Trying three servers in turn can triple the latency. Give the whole request one deadline.

**How to say it in the interview:**

1. "I will draw the state table for one server first, and then build the router on top." Confirm failures in a row, the timeout edge and the single trial.
2. "Each call has three steps: admit, run and record. I hold the lock only for admit and record." Explain why the operation must run outside the lock.
3. Write the breaker with an injected clock. Trace two failures, a rejected call and a trial that succeeds.
4. "A call can finish after the state has changed, so I tag it with a generation number." Give the example of the late success during a trial.
5. Write the router loop. Test primary success, fallback, failure of all servers and separate counters with fake callbacks.
6. State $O(1)$ per breaker step. Then offer the error filter, the window rule, metrics and fallbacks, and mention that writes need more care than reads.
