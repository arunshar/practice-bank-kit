# d055: Solution

**Clarifying questions:**

- Is the answer always two orders, or should the count be an argument?
- What breaks a tie between equal ETAs?
- Is an order with a failed lookup dropped silently, or reported to the caller?
- Is there a batch ETA endpoint, and what are its rate limit and latency?
- What is the latency budget of the whole request?
- Can the same order ID appear twice?

**Brute force:** Collect the usable `(eta, order_id)` pairs, sort them, and take the first two. This costs $O(n \log n)$ time and $O(n)$ space. It is correct and it is a fine first draft for $n \le 10^5$.

**Optimal approach:** Only two orders are needed, so the rest never have to be sorted. Read the orders once and keep the two best seen so far. `heapq.nsmallest(2, pairs)` does this. The pair `(eta, order_id)` compares by ETA first and then by ID, which is exactly the ranking rule. Failed lookups are skipped before they enter the comparison, because `-1` would otherwise rank first.

**Why it is optimal:** Any correct method must look at every order's ETA. Suppose a method never reads one order. That order could have ETA 0 and the smallest ID, and then the answer would be wrong. So the time is at least proportional to $n$, and one pass meets that bound.

**Complexity:**

- Selection takes $O(n \log k)$ time for $k$ results. With $k = 2$ this is $O(n)$.
- Selection itself holds $O(k)$ pairs. The code also keeps a set of IDs to reject repeats, so its total extra space is $O(n)$. Drop the check when the source guarantees unique IDs.
- In the service form, the lookups dominate. Serial time is the sum of $n$ latencies. With $c$ lookups in flight it is about $n / c$ rounds, and never more than the deadline for the lookup phase.

**Variants:**

- **Standard input:** `solve` parses the text and calls `pack_first`. It checks ASCII digits itself, because `int()` also accepts `+3`, `1_0` and non-ASCII digits.
- **Serial service form:** `pack_first_serial` catches errors per order and reports unknown IDs.
- **Concurrent service form:** `pack_first_within_deadline` hands at most `max_in_flight` lookups to a shared pool, waits for the first one to finish, and submits the next. It stops at the deadline.

**Follow-ups:**

1. **Failed lookups:** Catch errors per order so that one failure does not fail the request. Retry only errors that may pass, such as a timeout or a 503, at most once or twice, with a short random delay and inside the same deadline. Return the unknown IDs and count them in a metric. Excluding an order is risky, because its courier may be at the door. A better product rule can use the last known ETA with a marker, or send long-waiting unknown orders to a person. If most lookups fail, return an error or a marked partial result, because a top two from a small sample misleads.

2. **Speed and caching:** The biggest gains usually come from a batch ETA call and from querying only orders that still need packing. A cache with a short time to live also cuts calls. The risks are these:
   - A stale ETA packs the wrong order first, for example after a courier is reassigned. Invalidate on assignment events.
   - Many entries can expire together and flood the ETA service. Add random jitter to the time to live, and let one caller refresh a key while the others wait.
   - A cached failure can hide an order for the whole time to live. Do not cache errors, or cache them very briefly.
   - A stored ETA of "12 minutes" grows wrong as time passes. Store the predicted arrival timestamp instead.

   Another option is to move the work off the request path. ETA update events can keep a sorted set per warehouse, and the API then reads its first two entries.

3. **Thread pool and timeouts:** Lookups wait on the network, so threads help even with Python's global interpreter lock. Use one long-lived pool per process and do not build one per request. Size it with Little's law: threads in use are about the call rate times the call latency. For example, 200 calls per second at 50 ms keep about 10 threads busy. Then add headroom and respect the ETA service's rate limit. Cap the lookups in flight per request so that one large warehouse cannot fill the queue. Set a connect timeout and a read timeout inside `fetch_eta`, and set a deadline for the whole request. Python cannot stop a running thread, so `future.cancel()` only drops work that has not started. The client timeout is what frees a stuck worker.

4. **P99 and P99.9:** With many calls per request, a slow call is likely. If each call is slow 1% of the time and calls are independent, a request with 100 calls meets at least one slow call with probability $1 - 0.99^{100} \approx 63\%$. Useful steps are these:
   - Make fewer calls with batching or precomputed ETAs.
   - Send a hedged request, which is a second copy of a lookup that is still unanswered at about the P95 latency. Use the first reply. Lookups are reads, so a duplicate is safe. Cap hedges at a few percent of traffic so that they cannot double the load during an outage.
   - Return at the deadline with a partial result and say that it is partial.
   - Add a circuit breaker that stops calling a failing service for a short time.
   - Keep connections open and watch queue wait time apart from call time.

5. **Concurrent rewrite:** This is `pack_first_within_deadline` in `solution.py`. With `asyncio` the same shape uses a semaphore and `asyncio.wait` with a timeout, and it can cancel calls that are already running. Note the order of the steps: fetch side by side, then rank once in the calling thread. No shared structure needs a lock.

**Pitfalls:**

- Letting `-1` rank as the earliest ETA.
- Sorting by ETA only, which leaves ties in input order.
- Reading `eta == 0` as missing with a test such as `if not eta`.
- Using a max-heap of size two and negating the ETA but not the ID, which reverses the tie rule.
- Calling `future.result()` without handling its exception, so one failure loses every answer.
- Using `with ThreadPoolExecutor() as pool:` with a deadline. Leaving the block waits for every running call, so the deadline is not kept.
- Treating `result(timeout=...)` in a loop as a request deadline. Each call starts a new timeout.

**Similar practice problems:** The source names LeetCode 973 (K Closest Points to Origin) and LeetCode 215 (Kth Largest Element in an Array).

**How to say it in the interview:**

1. Restate the task: two orders with the smallest ETA, ties by ID, failed lookups left out, an empty line if none remain.
2. Confirm the failure rule and ask whether the caller should see the failed IDs.
3. State the sort baseline, then say that keeping only two candidates gives one pass.
4. Code the parser and the selection, and run the source example, a tie and an all-failed case.
5. Turn to the service form: write the serial loop first, then run the lookups in a shared pool with a per-request limit and a deadline.
6. Close with the production points: retries inside the deadline, the cache risks, and hedging for tail latency.
