# d004: Solution

**Clarifying questions:**

1. Which fields does the caller need, and are failed parts null or left out? I propose one block per service, null on failure, plus `partial` and `errors`.
2. Which failures are fatal? The base rule keeps status 200 for all of them. A consumer failure may be a 500 in some versions.
3. Which statuses can a mock return on failure, and can it ever raise?
4. Is there a time limit for the whole request?
5. Do you want retries now, or after the basic version runs?

**Brute force:** Call the three services one after another, and write a separate retry loop and failure check around each one. The result is correct, but the same logic exists three times, and a fix in one copy is easy to miss in the others. With at most $k$ attempts per service it makes at most $3k$ calls. Without retries its latency is $T_C + T_P + T_A$, where the terms are the consumer, payments and address times.

**Optimal approach:** The key insight is that the three calls form a small dependency graph. Payments and address both wait for the `consumer_id`, and they do not depend on each other. All three calls also need the same failure rule.

1. `safe_call` holds the whole failure rule. It runs a call, retries statuses that may clear up, and returns the data or `None`.
2. `bootstrap` reads as a straight line: call the consumer, stop early if there is no `consumer_id`, call the other two, and build the response.
3. `_respond` is the only place that builds the base 200 body, so the 8 failure combinations share one layout.
4. `bootstrap_within` starts payments and address together after the consumer returns, and it stops waiting at a shared deadline.

I write the sequential version first in the interview. The overlapping version changes only how the calls start and finish.

**Why it is optimal:** Assume that nothing is cached and that a full response is required. The `consumer_id` comes only from the consumer reply, so neither of the other calls can start before time $T_C$. The slower of the two then needs $\max(T_P, T_A)$ more time. Every correct solution therefore takes at least $T_C + \max(T_P, T_A)$, and the overlapping version reaches this bound up to the small cost of starting threads. Three calls are also needed, because each service holds data that the others do not.

**Complexity:**

- **Calls:** There are 3 without failures and at most $3k$ with $k$ attempts per service. The default $k = 3$ gives at most 9.
- **Latency without retries:** It is $T_C + T_P + T_A$ for `bootstrap` and $T_C + \max(T_P, T_A)$ for `bootstrap_within`.
- **Added wait:** With the default policy, one service adds less than $0.05 + 0.1 = 0.15$ seconds of sleep.
- **Work and memory:** Both are constant apart from the size of the replies. The gift card sum is $O(g)$ for $g$ cards.

**Variants:**

1. **Fatal consumer failure:** One flag changes one branch. `_consumer_failed` returns status 500 with no body. Payments and address behave as before.
2. **Different fields:** `bootstrap_summary` reshapes the base response, so it adds no new failure logic. A failed payments call gives a null credit. A credit of 0 would wrongly tell the user that the money is gone. The names come from the consumer, so they survive an address failure.
3. **Two stages:** Write the three calls and the merge, and run the success case. Then add `safe_call` and run the failure cases. The code structure already leaves room for it.

**Follow-ups:**

1. **Fail open or fail closed:** Fail open means returning what we have. It fits data that only improves the screen, such as a saved address or a default card. Fail closed means refusing the request. It fits identity, permissions and any step that moves money. Here a missing card is safe to show as unavailable, but checkout must read payments again and must refuse if that read fails. The `roles` field needs care, because a caller must treat null roles as no permission.
2. **Retry or drop after a timeout:** All three calls are reads, so a retry is safe. I retry only when the time left covers the wait and a realistic reply time. Otherwise I drop the call and return a partial response. The code checks only the wait, so a stricter version would also subtract the expected reply time. For a write I would retry only with an idempotency key, because the first call may have succeeded.
3. **A p99 jump:** I give each call a timeout below the SLA of the endpoint. I can also send a hedged request, which is a second copy of a slow read, and take the first reply. The source suggests sending it once the elapsed time reaches the SLA minus the slack, so that the slack is left for the second copy. I would cap hedges at a small share of traffic, because they add load to a service that is already slow. If both copies are late, I serve the last good address or default card from a cache and mark it as stale.
4. **1000 calls per second:** This means about 3000 downstream calls per second without a cache. The source suggests a cache-aside read from Redis with a short TTL and the key `(user_id, version)`. I read `version` as the version of the response layout, so a new release does not read old entries. A payment method update event deletes the entry, and the TTL limits the damage when an event is lost. I would cache each service block separately, so a partial response is never stored as a full one. I would also let one request refill a missing key while the others wait for it.
5. **A service that stays unhealthy:** `ServiceGate` is a circuit breaker. It opens after a set number of failures in a row, and it then refuses calls without touching the service. After the cooldown it lets one trial call through. A 404 does not count as a failure, because the service answered correctly. The response metadata shows the missing block, and an alarm fires when the breaker stays open. `safe_call` asks the gate before each attempt, so retries stop as soon as it opens. This small gate has one limit. If an old call from before the opening replies while the trial call is running, the gate takes that reply as the trial's result. A production breaker gives each allowed call a token and ignores results with an old token.
6. **Testing:** I use a table of all 8 success and failure combinations. The four cases with a consumer failure give the same response. Fakes record the ids they receive, which catches a `user_id` sent in place of a `consumer_id`. A fake `sleep` and a fixed `draw` make retry tests fast and exact. One contract test per service checks that the mock and the real service agree on field names and statuses.
7. **Overlapping calls:** Payments and address can overlap once the consumer returns. The code gives each service its own thread pool, which is the bulkhead pattern, so one slow service cannot use up the threads of the others. Python cannot stop a running thread, so a timed-out call continues in the background. The real client therefore needs its own network timeout as well.
8. **Production signals:** I count successes, failures by status, retries and timeouts for each service, and I track p50 and p99 latency. I also track the share of partial responses against an error budget, because the endpoint can return 200 all day while payments is down. Adding a field is safe for old clients. Removing or renaming a field needs a new version. For partial results I prefer 200 with `partial=true`. HTTP 207 is defined for WebDAV multi-status bodies, and many clients treat it like any other success.
9. **The same bug elsewhere:** With one `safe_call`, a fix reaches all three services. I would still search for any other place that reads a reply without checking its status, and I would add a test that runs the same failure against each service.

**Pitfalls:**

- Passing `user_id` to payments or address gives wrong data without any error.
- Wrapping every call in try and except does not help here, because the mocks signal failure through the status. The code must check the status.
- Testing `if data` treats an empty but valid reply as a failure. The code tests for `None`.
- Retrying a 400 or 404 wastes time, because the same request will get the same answer.
- Sleeping after the last attempt adds delay and gives nothing back.
- Waiting for payments before starting address removes the overlap.
- Leaving a `with ThreadPoolExecutor` block waits for all its threads, so the time limit has no effect.
- Java needs several small response classes for the mocks. Copy only what you need, and leave time for the failure cases.

**Round notes from the source:**

- One Sep 2026 screen let the candidate look up an API after saying what the search was for. It also accepted retries after the base code ran.
- Several candidates finished early and spent 20 minutes or more on production topics.
- Weak Java concurrency can use up the coding time, so plan time for the failure cases.
- **Practice plan:** Write the basic version from memory in 30 minutes, and then refactor it around one `safe_call`. Practice naming the response for each of the 8 combinations.

**How to say it in the interview:**

1. "I will confirm the response fields, which failures are fatal, and whether failed parts are null."
2. "Payments and address need the consumer id, so the consumer goes first. If it fails, I skip the other two."
3. "I will write the straight-line version and run the success case before I add failure handling."
4. "Now I will move status checks and retries into one helper: three attempts, growing waits with random jitter, and only for errors that may clear up."
5. "I will run the 8 combinations and check the status, the remaining fields and the ids each service received."
6. "With the time left, I can overlap the last two calls under one deadline, and then discuss caching, circuit breakers and metrics."

**Note on the source examples:** The source names the cases but gives no data, so nothing in it conflicts with the code.
