# q002: Rate limiter over a moving time window, solution

**Clarifying questions:** The statement is fairly complete, so spend one or two minutes on these points.

- Is a request that is exactly `windowLength` old still counted? The source says no, so the window is $(t - W, t]$.
- Does a denied request use capacity? The source says no.
- Can two requests share a timestamp? I assume yes, and I handle them in input order.
- Does "per user and per experience" mean two separate limits, or one limit per (user, experience) pair? The source wants two separate limits.
- When one of the two limits denies a request, does the other one still count it? It does not.
- What should happen with a cap of zero or with lists of different lengths?

I write $n$ for the number of requests, $W$ for `windowLength`, $L$ for `maxRequests` and $d$ for the number of fields.

**Brute force:** Keep a list of all accepted requests. For each new request, scan the whole list and count the ones in $(t - W, t]$ with the same user, and then the same experience. This takes $O(n^2)$ time and $O(n)$ space. The test file uses this version as its reference.

**Optimal approach:** Keep a deque of accepted timestamps.

1. While the front of the deque is at most $t - W$, remove it.
2. If fewer than $L$ timestamps remain, accept the request and append $t$.
3. Otherwise deny the request and store nothing.

The key insight is that timestamps arrive in sorted order. The deque is therefore sorted too, and the expired entries are all at the front. An entry that has expired can never count again, because later requests only move the window forward. So each entry can be thrown away once, for good.

For Part 2, keep one map from user to deque and one map from experience to deque. For each request, clean both deques, check both sizes, and only then append to both. The order matters. If you append to the user deque before you check the experience, a request that the experience denies would still use up the user's capacity.

**Why it is optimal:** The function returns $n$ decisions, so any solution needs $\Omega(n)$ time. The deque version reaches $O(n)$, so Part 1 cannot be improved by more than a constant factor. The same argument covers Part 2 with expected constant-time hash maps.

The exact rule also needs memory that grows with the cap. Suppose $L \le W$, and take two different sets of $L$ accepted times from $1$ to $W$. Let $i$ be the first position where the sorted sets differ, with $a_i < b_i$. At time $a_i + W$, the first history has $i$ free places and the second has $i - 1$. Sending $i$ requests at that time gives different answers, so the limiter must have stored different states. An exact limiter therefore needs at least $\log_2 \binom{W}{L}$ bits in the worst case. A rule with a constant number of counters gives up this exactness when $L$ and $W$ grow.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `rate_limiter` | $O(n)$ | $O(\min(n, L))$ |
| `per_entity_rate_limiter` | $O(n)$ expected | $O(n)$ worst case |
| `multi_field_rate_limiter` and the version with limits | $O(nd)$ expected | $O(nd)$ worst case |
| `StreamingRateLimiter.allow` | $O(d)$ amortized expected | $O(d \cdot a)$ in total |

- The time bound holds because each accepted timestamp enters a deque once and leaves it at most once. One single call can still remove many entries.
- The extra space does not include the list of decisions.
- For the streaming class, $a$ is the number of accepted requests in the longest window.
- The source gives the space of Part 2 as the number of accepted requests that are still active. That is too low for the two-map version. A user's deque is cleaned only when that user returns, so users who appear once keep their entries. With $n$ different users and experiences, $n$ entries stay in each map even after every window has passed. Follow-up 4 repairs this.

**Variants:**

1. **More request fields:** Replace the two maps with one map of deques for each field name. Loop over the fields to clean and check, and append only if every field has room. Adding an IP limit then changes only the input data.
2. **A separate limit for each field:** Look up `(windowLength, maxRequests)` by field name inside the same loop. The shared-limit version calls this one with equal pairs, so the rule is written once. The code rejects a field without a limit, because a spelling mistake would otherwise switch that limit off without any warning.
3. **Live stream:** `StreamingRateLimiter` keeps one time-ordered queue per field over all values, plus a count per value. Each call removes the expired front of every queue and lowers the matching counts. When a count reaches zero, its key is deleted. State therefore exists only for values with a live accepted request.

**Follow-ups:**

1. **Limits per user and per experience:** This is Part 2. Say aloud that you check both windows before you write to either one.
2. **More fields without new code:** This is variant 1. If the interviewer wants a limit on a combination, such as a user inside one experience, add a field whose value is the tuple `(user, experience)`. The function does not change.
3. **Different limits per field:** This is variant 2. A popular experience needs a much higher cap than one user, so one shared number is rarely useful in a real service.
4. **Memory of users who never return:** The two maps keep a stale deque for every such user. They even keep an empty deque for a new user whose first request was denied. One repair is a background sweep that deletes keys whose newest entry has expired. The streaming class does the cleanup as part of each call, at constant amortized cost per field. If all fields share one window length, a single queue of `(time, user, experience)` records is enough, together with one count map per field. The counts give up one feature, because they do not show when a given user's oldest request expires.
5. **Retry time:** A user or experience that is full frees its next place when its oldest live entry expires. That happens at `oldest + windowLength`. The request needs room everywhere, so the wait is the maximum of `oldest + windowLength - t` over the full fields. This assumes that no other request takes the place first, so treat it as advice. An HTTP service would send it in the `Retry-After` header with status 429. With a cap of zero, no wait helps.
6. **Many threads:** Cleaning, checking both windows and appending must be one atomic step. Otherwise two threads can both see the last free place and both accept. One lock around the whole call is correct and simple. For more throughput, use one lock per key and take the locks in a fixed order, such as user first and experience second. The fixed order prevents a deadlock between two requests. Timestamps also need care, because each deque must receive them in order. Read the clock after taking the locks.
7. **Many servers and one very popular experience:** Keep the windows in a shared store such as Redis, and run the decision as one Lua script so that it is atomic. The difficulty is that a request touches two keys. In Redis Cluster, one script may use only keys from the same hash slot, and a user key and an experience key usually live in different slots.
   - One option is to reserve in two steps. Reserve a place in the user window first, because that stops an abusive user before the busy experience key is touched. Then reserve in the experience window, and give the user place back if that fails. The caps are never exceeded, but a short-lived reservation can cause a false denial. If a server crashes in between, the reservation stays until it expires.
   - For the popular experience, split its cap into parts and give each part to one shard or server. The sum of the parts equals the cap, so the total stays within the limit. A server can still deny a request while another one has spare capacity, so rebalance the parts from time to time.
   - If a small error is acceptable, replace the log with two counters per window or with a token bucket. A cap of 500 then costs a few numbers for each key.
   - Decide what happens when the store is down. I would accept requests with a rough local limit for ordinary traffic, and I would deny them for a strict paid quota.
8. **Hit counter:** The trend guide compares this question to LeetCode 362. That problem records every hit and reports how many fall in the last 300 seconds. It never refuses a hit. Here the decision feeds back into the state, because only accepted requests are stored. Code copied from a hit counter would store the denied requests too. The source example `[1,2,3,4]` with window 3 and cap 2 catches that mistake, because the request at time 4 would then be denied.

**Pitfalls:**

- Writing `<` instead of `<=` when you remove old entries. The example `[1, 4]` with window 3 and cap 1 catches this.
- Storing denied requests. A client that keeps retrying would then stay blocked.
- Appending to the user window before checking the experience window.
- Skipping the cleanup of the second window when the first one is full. This is harmless for the decision here, but it breaks the state guarantee of the streaming class.
- Sharing one map for both fields, so that a user and an experience with the same ID collide.
- Using `zip` on lists of different lengths. It drops the extra items without an error.
- Using `list.pop(0)`, which costs time proportional to the length of the list.

**How to say it in the interview:**

1. "Let me confirm the rules. The window is open on the left, so a request exactly one window old has expired. Denied requests do not count, and the timestamps are sorted."
2. "The simple version rescans all accepted requests each time, which is quadratic. Since time only moves forward, expired entries are always the oldest, so a deque lets me drop each one once."
3. Write Part 1, and trace `[1,2,3,4,5,6]` with window 3 and cap 2 by hand. Point out the removal at time 4.
4. "For Part 2 I keep one map of deques for users and one for experiences. I clean both, check both, and write to both only when I accept." Run the example where the experience denies a new user.
5. "The time is linear, because each entry goes in once and comes out once. The two maps can hold stale entries for users who never return, and I would fix that with one expiry queue."
6. "More fields turn the two maps into a loop over field names, and each field can carry its own window and cap." Then offer the discussion of threads and many servers.
