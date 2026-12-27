# s095: Rate limiter over a moving time window, solution

**Clarifying questions:** Ask these in the first minute, because only a title was reported and the prompt may be just as short.

- What are the window length and the limit, and can they differ by user or by API?
- Does the limit hold in every sliding window, or only in fixed blocks such as calendar minutes? Is a short burst acceptable?
- Is a request that is exactly one window old still counted? I assume it is not, so the window is $(t - W, t]$.
- Does a denied request use quota? I assume it does not.
- Do timestamps arrive in order, and who supplies them, the caller or the server?
- Is this one process or many gateways? How many active users are there?
- What should the caller get back, a boolean or also a retry time?

**Brute force:** Store every accepted request of a user and count those inside $(t - W, t]$ on each call. One call reads the user's whole history. With $r$ requests the total time is $O(r^2)$ in the worst case, and the space is $O(r)$.

**Optimal approach:** This is the sliding window log. Keep a deque of accepted timestamps for each user.

1. Remove entries from the front while the oldest one is at most $t - W$.
2. Accept if fewer than $L$ entries remain, and then append $t$. Otherwise deny and store nothing.
3. On a denial, the wait is `oldest + W - t`, because the first slot opens when the oldest entry expires.

The key insight is that timestamps never decrease. The deque is therefore sorted, and expired entries are always at the front. An expired entry can never count again, so it is safe to drop it for good.

The rule holds for every window, including those that do not end at a request. Take any interval $(s, s + W]$ and let $t$ be the last accepted request in it. All accepted requests in the interval lie in $(t - W, t]$, and the check at $t$ kept that count at $L$ or below.

**Why it is optimal:** The program must output $r$ decisions, so $\Omega(r)$ total time is needed, and the deque version reaches $O(r)$ expected time with hash maps.

The exact rule also needs real memory. Suppose $L \le W$ and a user has $L$ accepted requests at distinct times in $[1, W]$. Take two different sets of such times. Let $i$ be the first position where the sorted sets differ, with $a_i < b_i$. At time $a_i + W$ the first user has $i$ free slots and the second has only $i - 1$. Sending $L$ requests at that moment gives different answers, so the two histories need different stored states. An exact limiter thus needs at least $\log_2 \binom{W}{L}$ bits for a user in the worst case. Any rule with constant memory per user must give up this exact guarantee when $L$ and $W$ grow.

**Complexity:** Each accepted timestamp enters and leaves the deque once. The total time is $O(r)$ expected, or $O(1)$ amortized per call. A single call can remove up to $L$ entries. The space is $O(u + a)$ for $u$ stored users and $a$ stored timestamps, and one user holds at most $L$ timestamps. `forget_idle` takes $O(u)$ time plus the memory release.

**Variants:**

| Class | Common name | State per user | Main property |
|---|---|---|---|
| `RateLimiter` | Sliding window log | up to $L$ timestamps | Exact |
| `CalendarRateLimiter` | Fixed window counter | block and count | Allows up to $2L$ around a block boundary |
| `EstimatingRateLimiter` | Sliding window counter | block and two counts | Approximate |
| `BurstRateLimiter` | Token bucket | credit and last time | Burst of `capacity`, then a steady rate |
| `CompactBurstRateLimiter` | GCRA | one integer | Same decisions as the token bucket |
| `PacedScheduler` | Leaky bucket as a queue | next free time | Steady output, with added waiting |

- **Aligned windows:** With window 10 and limit 2, requests at 9, 9, 10 and 10 are all accepted. Four requests pass within two time units.
- **Weighted estimate:** Do not promise a fixed error rate, because the error depends on the traffic. With window 10 and limit 10, ten requests at time 9 still count fully at time 14. The estimate weighs them as $10 \cdot 6/10 = 6$ and lets four more through. It can also be too strict: ten requests at time 0 have expired at time 10, but the estimate is still 10 and denies. The code multiplies both sides by the window, so no float rounding enters.
- **Token bucket:** Credit is stored in units of $1/\text{interval}$ of a token, which keeps refills exact. A denied call stores nothing. With capacity $L$ and interval $W/L$ the average rate matches the exact rule, but a window can hold more than $L$ requests. For $L = 2$ and $W = 10$, requests at 0, 0 and 5 all pass.
- **GCRA:** The state is the theoretical arrival time (TAT). Compute `new_tat = max(now, tat) + interval` and accept when `new_tat - now <= capacity * interval`. Store `new_tat` only on acceptance. It equals the token bucket because the credit is always `capacity * interval - max(0, tat - now)`.
- **Smooth output:** Token bucket limits what enters. The leaky bucket spaces out what leaves, so it suits a downstream service that cannot take bursts.
- **Single-node class design:** `RequestGate` is the facade, `Limiter` is the interface, each rule is one strategy class, and `RateLimitResult` is the return type. Offer this structure only as far as the interviewer asks, because too many classes cost time in a short round.
- **Several gateways:** See follow-ups 5 to 8.

**Follow-ups:**

1. **Replacing the deque:** First ask whether the limit is small and fixed, whether the count must be exact, whether many requests share a timestamp, and whether order is guaranteed.
   - If the limit is fixed and the rule is exact, use a circular array of the last $L$ accepted timestamps. The user is full exactly when the $L$-th most recent acceptance is still in the window. One comparison decides, and nothing is removed in a loop. `ReplacementRateLimiter` does this. Reporting `remaining` would then need a binary search over the slots. The array also never shrinks on its own.
   - If many requests share a timestamp, store `(timestamp, count)` pairs. A user then holds at most $\min(L, W)$ pairs with integer times.
   - If an estimate is enough, two counts or one GCRA integer replace the whole container.
   - If timestamps can arrive out of order, use a sorted structure and agree on a rule for late requests.
2. **Memory growth and stale state:** Active users cost up to $L$ timestamps each. With one million full users, a limit of 100 and 8 bytes per time, the raw timestamps alone take about 800 MB. An idle user keeps old entries forever, because cleanup runs only when that user returns. `forget_idle` removes such users in one pass, and a background task would call it. `SelfCleaningRateLimiter` adds one queue of all acceptances in time order. Every call drops the expired front of that queue, so no stale user survives a call. The amortized cost stays $O(1)$, but the entry memory about doubles and all users share one queue. In Redis, an expiry on each key does the same job.
3. **Pluggable rule:** Callers depend on the `Limiter` interface only. `RequestGate` takes a function that builds a limiter, so changing the rule changes one argument. Per-tier limits can use a map from tier to limiter settings.
4. **Thread safety:** Expire, count and insert must happen as one step. Without a lock, two threads can both see one free slot and both accept. One global lock is correct, but it makes unrelated users wait for each other. One lock per user avoids that. In C# that is a `lock` statement on an object kept per user in a `ConcurrentDictionary`. `RequestGate` uses lock striping. Users are hashed to a fixed number of shards, so unrelated users rarely wait for each other and no per-user lock needs cleanup. The clock is read inside the lock, because otherwise two threads could enter with times in the wrong order. Pass a clock that never goes back, such as `time.monotonic_ns`, with the window in nanoseconds.
5. **Node crash and persistence:** In-memory state is fastest, but a crash resets every quota on that node. A user can then get up to one extra limit per crash. That is fine for abuse protection and wrong for paid quotas. A shared store survives a gateway crash and adds one network call per request. Asynchronous replication can still lose the last few writes when the store fails over.
6. **Many gateways:** Keep the state in Redis and shard it by `user_id` with consistent hashing. One shard then owns each key, and adding a shard moves only a small part of the keys. If a gateway sends `GET`, decides, and then sends `SET`, two gateways can both read the last free slot and both accept. `MULTI/EXEC` alone does not fix this, because the decision happens in the client between the read and the write. `WATCH` with retries can fix it, but it retries often on a busy key. One Lua script runs the whole decision atomically. Sticky routing by user is the alternative. It keeps state in the process, but a rebalance moves users to a node without their history.

   I did not run these scripts. They use the server clock in milliseconds, and the second one is GCRA.

```lua
-- Exact sliding window log.
-- KEYS[1] = state key of the user; ARGV = window_ms, limit, unique request id
local c = redis.call('TIME')
local now = tonumber(c[1]) * 1000 + math.floor(tonumber(c[2]) / 1000)
local window, limit = tonumber(ARGV[1]), tonumber(ARGV[2])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
local n = redis.call('ZCARD', KEYS[1])
if n < limit then
  redis.call('ZADD', KEYS[1], now, ARGV[3])
  redis.call('PEXPIRE', KEYS[1], window)
  return {1, limit - n - 1, 0}
end
local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
if #oldest == 0 then return {0, 0, -1} end  -- the limit is zero
return {0, 0, tonumber(oldest[2]) + window - now}
```

```lua
-- GCRA. KEYS[1] = state key of the user; ARGV = interval_ms, capacity
local c = redis.call('TIME')
local now = tonumber(c[1]) * 1000 + math.floor(tonumber(c[2]) / 1000)
local interval = tonumber(ARGV[1])
local tolerance = interval * tonumber(ARGV[2])
local tat = tonumber(redis.call('GET', KEYS[1]) or now)
tat = math.max(tat, now) + interval
if tat - now > tolerance then return {0, tat - now - tolerance} end
redis.call('SET', KEYS[1], string.format('%.0f', tat), 'PX', tat - now)
return {1, 0}
```

   The sorted set needs a unique request id as its member. With the timestamp as the member, two requests in the same millisecond would count once. Sorted set scores are doubles, so whole numbers are exact only up to $2^{53}$. Milliseconds fit, but the $10^{18}$ timestamps of the coding version would not.
7. **Clock skew:** A gateway with a fast clock writes entries from the future. The same user then gets false denials through the other gateways. Use one clock per key. The scripts read the Redis server clock with `TIME`. That clock can still jump at a failover, so the retry time should be treated as advice.
8. **Shared store outage:** This is a product decision. Accepting requests (fail-open) keeps the limiter from taking the whole service down, and I would choose it for general abuse protection. I would add a coarse in-memory limit on each gateway as a backstop. Denying requests (fail-closed) is right for hard paid quotas.
9. **Comparison:** My default is the token bucket or its GCRA form.

| Rule | Accuracy | Memory per user | Latency per call | Burst behavior |
|---|---|---|---|---|
| Fixed window | Exact per block only | $O(1)$ | $O(1)$ | Up to $2L$ at a boundary |
| Sliding log | Exact | $O(L)$ | $O(1)$ amortized | Never above $L$ |
| Sliding counter | Approximate | $O(1)$ | $O(1)$ | Can pass $L$, as the trace above shows |
| Token bucket, GCRA | Exact for its own rule | $O(1)$ | $O(1)$ | Set by `capacity` |
| Leaky bucket queue | Exact for its own rule | $O(1)$ | $O(1)$ plus waiting | Output is smooth |

   I would switch to the sliding log when a strict limit per second is promised and there are few keys. The log holds at most $L$ entries per user, because denied requests are not stored.
10. **100,000 requests per second:** The decision itself is cheap, so the shared store becomes the busy part. I would take three steps in this order.
   - Shard the state by user, so the load spreads over several store nodes and each decision still touches one key.
   - Use GCRA when its burst rule is acceptable. It reads and writes one number per decision, while the log can hold $L$ entries.
   - Let each gateway lease several slots at a time. With $k$ slots per lease, a busy user needs about $1/k$ of the store calls. A lease must expire after a short time $T$, and the store must count it for $W + T$ instead of $W$. A slot used in $(t - W, t]$ was then leased in $(t - W - T, t]$, so the limit still holds, given that the clocks agree. The cost is that unused leased slots are wasted, so some allowed requests are denied.

   One very busy user still lands on one shard. A local deny cache helps there, because after a denial the gateway can reject that user by itself until `retry_after` has passed. The full service design is question s103.

**Pitfalls:**

- Using `<` where the boundary needs `<=` when removing old entries. The first example fails at time 10 with that bug.
- Storing denied requests. A user who keeps retrying would then stay blocked.
- Reading the clock outside the lock.
- Letting a zero limit reach `times[0]` on an empty deque.
- Promising that the token bucket meets the "at most $L$ in any window" rule.
- Forgetting that lazy cleanup leaves idle users in memory.
- Writing GCRA state on a denial, which pushes the user further away with each retry.

**Plan for a 30-minute code version:**

1. Spend about 4 minutes on the questions above, and write the boundary rule down.
2. Write `RateLimiter.allow` with a deque per user in about 8 minutes. Leave `check` for later if time is short.
3. Trace the first example and the equal-timestamp case in about 5 minutes.
4. Use the remaining time for idle users, one lock, and the comparison with a token bucket.

**How to say it in the interview:**

1. "Before I code, I would like to fix the window, the limit, whether the window slides, and what happens at the boundary." Write the agreed answers down.
2. "I will start with an exact sliding window in one process. Each user has a deque of accepted timestamps."
3. "Time only moves forward, so expired entries are at the front. I drop them, compare the size with the limit, and append only when I accept."
4. Trace the first example by hand: 0 and 1 pass, 9 is denied with a wait of 1, and 10 passes because the entry at 0 has expired.
5. "Each timestamp enters and leaves once, so a call is constant amortized time. Memory is at most the limit per user, and idle users need cleanup."
6. "For many users I would move to a token bucket with constant memory. For many gateways I would run the decision in one Redis script, and I would ask the product team whether to fail open."
