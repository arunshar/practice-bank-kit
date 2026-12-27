# Solution for f011: Rate limiter that reports dropped requests

**Clarifying questions:**

- Do dropped requests count toward the limits? The main version says no, and the integer version may say yes.
- Is a request exactly 1 second after another one in the same window? I use $(t - w, t]$, so it is not.
- Does "per second" mean a rolling window or a calendar second?
- Are the times integers or real numbers? Can two be equal, and can they come out of order?
- Do I get the full list, or do requests arrive one at a time?

**Brute force:** Keep every accepted time. For each request and each rule, count the accepted times inside the window by scanning the whole list. With $n$ requests and $r$ rules this takes $O(r n^2)$ time and $O(n)$ space. The tests use this version as the reference.

**Optimal approach:** Requests arrive in time order, so accepted times also leave a window in the order in which they entered it. A queue per rule is enough.

1. For each rule, remove times from the front while `front <= t - window`.
2. Check that every queue holds fewer times than its limit.
3. If all checks pass, append $t$ to every queue. Otherwise record $t$ as dropped and append nothing.

Step 2 must finish for all rules before step 3 starts. Otherwise a request that one rule rejects could still use quota in another rule.

It is enough to look at windows that end at an arrival. Take any window of length $w$ and the last accepted request $t$ inside it. Every accepted request of that window also lies in $(t - w, t]$. The code checked that window when it accepted $t$, so the count is at most the limit.

**Why it is optimal:** Each time enters each queue at most once and leaves at most once. The total work is therefore $O(r n)$, which is $O(n)$ for two rules. The output can also be that long. When all $n$ requests arrive at one instant, any method must write $n - 3$ dropped times. So $\Omega(n)$ is a worst-case lower bound, and this method meets it for a fixed number of rules.

**Complexity:** Time is $O(r n)$. Extra space is $O(\sum_i k_i)$ for limits $k_i$, because a queue never holds more than its limit. That is at most 23 times for the default rules, plus the output. One `allow` call is $O(r)$ amortized.

**Variants:**

1. **Counting every arrival:** The input is sorted, so no queue is needed. Request $i$ breaks the rule $(k, w)$ exactly when request $i - k$ exists and `times[i - k] > times[i] - w`. In that case the $k$ requests before $i$ are all inside the window. One `any` over the rules and one append list a request once, even when both rules break. Time is $O(r n)$. Under steady overload this reading can drop every later request, because dropped requests keep the window full. With integer times and accepted-only counts, the base function already works.
2. **Online limiter:** `OnlineLimiter` keeps one first-in, first-out queue of waiting work and one ordered map per rule from a reservation id to its start time.
   - **Atomic step:** One lock covers the clock read, the eviction, the check of all rules and the reservation. Without it, two threads could both see one free slot and both take it.
   - **Handler outside the lock:** A slow handler must not block other threads. A handler can also call `submit` itself, and it would deadlock if the lock were held.
   - **Refund:** A failed handler removes its own reservation by id. Removing the newest or the oldest one would be wrong when handlers overlap. An ordered map gives an $O(1)$ refund, and a plain queue would need a scan.
   - **Recheck:** The thread that refunds runs the loop again, so waiting work can start at once.
   - **Wake time:** For each full rule, the next slot opens at `oldest + window`. The first waiting request needs all rules, so it may start at the maximum of these times. All rules are checked again at that time.
   - **Delayed queue:** Here every request has the same rules and the same cost, so all waiting requests share one next eligible time. With rules per user or per endpoint, use a heap keyed by the next eligible time of each key.

**Follow-ups:**

1. **Smoothed rate:** A token bucket stores a token count and the last update time. It adds `elapsed * rate` tokens up to the capacity, and a request takes one token. The state is $O(1)$ per rule. It is a different rule, because a window of length $w$ can admit up to `capacity + rate * w` requests. With capacity 3 and rate 3, the times 0, 0, 0, 0.5 and 0.9 all pass, but the window rule drops the last two. A leaky bucket used as a queue starts requests at a fixed spacing and makes them wait, so it smooths the output and adds delay. I choose tokens when short bursts are fine, and the leaky queue when the service behind it needs a steady rate.
2. **Out-of-order requests:** Old times must not go straight into the queues, because eviction assumes sorted times. There are three policies.
   - **Arrival order:** Stamp each request with a monotonic clock inside the lock. This is right for live limiting, and `OnlineLimiter` does it.
   - **Bounded reordering:** Hold requests in a heap and release those at or below `largest time - max_delay`. This follows event time and delays each decision. `dropped_with_reordering` does it in $O(n \log n)$ time in the worst case.
   - **Rejection:** Refuse data that is older than the bound and report it. The same function returns those requests separately.
3. **Streaming, threads and space:** `RuleLimiter` already takes one request at a time. Its memory depends on the limits and not on $n$, so it is constant for fixed rules. For many threads, put one lock around `allow`, or use `OnlineLimiter`. For less memory with large limits, use a token bucket or one counter per time block, and accept a different or approximate rule.
4. **Several servers:** Put the state in one shared store, and run the eviction, check and append as one atomic script there. Use the store's clock, so server clocks do not disagree. Partition by user key to spread the load. Give each server a small lease of quota when one network call per request costs too much. Unused leases can then deny a request that a central limiter would accept. Also decide what happens when the store is down: accept everything, or deny everything. A crash between reserve and refund leaves a reservation in place, and it ends by itself when its window passes.

**Pitfalls:**

- Appending dropped requests to the queues changes later decisions. The source calls this the most common mistake.
- Checking only the 1-second rule passes simple tests. It would allow 30 requests in 10 seconds.
- Writing `<` where `<=` belongs in the eviction keeps a request that is exactly 1 second old.
- Float subtraction breaks that edge. In Python `4.1 - 1` is slightly less than 3.1, so a valid request would be dropped. The code turns each float into the exact decimal that it prints. Integer milliseconds also solve this.
- Appending to one queue before checking the other rule charges quota for a rejected request.
- `submit` may run older handlers on the caller's thread. A real service would use a worker pool that waits on a condition variable with a timeout.
- The refund rule means that handlers that fail can start more often than the limit. If the limit protects a fragile backend, failed attempts should count too, so ask about it.

**How to say it in the interview:**

1. "I will restate it. Both limits apply together, only accepted requests count, and I return the dropped times. I treat the window as open on the left, so a request exactly one second old no longer counts."
2. "The direct way recounts all accepted requests each time, which is quadratic."
3. "Times are sorted, so old requests leave in the order they came. I keep one queue of accepted times for each rule."
4. "For each request I evict, check every rule, and only then append to every queue. A dropped request touches nothing."
5. "I test empty input, five requests at one instant, a gap of exactly one second, and three per second for seven seconds, where only the 10-second rule blocks."
6. "This is linear time, and memory is bounded by the limits. For threads, I make the check and the reservation one locked step, run the handler outside the lock, and refund by id when it fails."
