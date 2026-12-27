# r011: Rate limiter with a separate limit for each user, solution

Below, $L$ is `limit`, $W$ is `window` and $q$ is the number of requests.

**Clarifying questions:**

- Does the limit hold in every sliding window, or only in fixed blocks such as calendar minutes?
- Is a request that is exactly one window old still counted? The stated range starts at $t - W + 1$, so it is not.
- Does a rejected request use quota? The stated rule says no.
- Do timestamps arrive in order, and does the caller or the server supply them?
- Do all users share one limit, or do some users get a custom one?
- Is this one process or many machines, and how many users are active?
- Should the caller get only a yes or no, or also a retry time?

**Brute force:** Store every allowed request. For each new request, scan them all and count those of the same user in $[t - W + 1, t]$. The total time is $O(q^2)$ in the worst case, and the space is $O(q)$. With $q = 2 \cdot 10^5$ that is up to about $2 \cdot 10^{10}$ steps, which is too slow in Python. The test file uses this version as its reference.

**Optimal approach:** Keep a hash map from user id to a deque of that user's allowed timestamps. This is the sliding window log.

1. Remove timestamps from the front while the oldest one is below $t - W + 1$.
2. If fewer than $L$ timestamps remain, allow the request and append $t$.
3. Otherwise reject the request and store nothing. The wait is `oldest + W - t`, because the first slot opens when the oldest entry expires.

The key insight is that timestamps never decrease. Each deque is therefore sorted, and the expired entries are at the front. An expired entry can never count again, so it is safe to drop it.

The check looks only at windows that end at a request, but the limit then holds for every window. Take any $W$ consecutive seconds, and let $t$ be the last allowed request in them. All allowed requests in those seconds lie in $[t - W + 1, t]$, and the check at $t$ kept that count at $L$ or below.

**Why it is optimal:** The program must print $q$ decisions, so it needs $\Omega(q)$ time. The deque version runs in $O(q)$ expected time with a hash map.

The exact rule also needs real memory. Suppose $L \le W$ and a user has $L$ allowed requests at distinct times in $[1, W]$. Take two different sets of such times, and let $i$ be the first position where the sorted sets differ, with $a_i < b_i$. At time $a_i + W$ the first user has $i$ free slots and the second user has $i - 1$. Sending $L$ requests at that moment gives different answers, so the two histories need different stored states. An exact limiter thus needs at least $\log_2 \binom{W}{L}$ bits for a user in the worst case. Rules with a constant number of small counters give up exactness.

**Complexity:** Each allowed timestamp enters and leaves its deque at most once. The total time is $O(q)$ expected, which is $O(1)$ amortized per request. One single call can remove up to $L$ entries. The space is $O(u + m)$ for $u$ stored users and $m$ stored timestamps, and one user holds at most $L$ timestamps. These counts treat a user id of at most 64 characters as constant size.

**Variants:**

| Class | Common name | State per user | Main property |
|---|---|---|---|
| `RateLimiter` | Sliding window log | up to $L$ timestamps | Exact |
| `CustomLimitRateLimiter` | Log with a limit per user | up to that user's limit | Exact |
| `CalendarRateLimiter` | Fixed window counter | block and count | Up to $2L$ around a block boundary |
| `EstimatingRateLimiter` | Sliding window counter | block and two counts | Approximate |
| `BurstRateLimiter` | Token bucket | credit and last time | Burst of `capacity`, then a steady rate |
| `CompactBurstRateLimiter` | GCRA | one integer | Same decisions as the token bucket |

- **A different limit for some users:** Only the lookup of the limit changes. `RateLimiter` reads the limit through one small method, and the subclass overrides that method. The state is already separate for each user, so nothing else changes.
- **Aligned windows:** With window 10 and limit 2, requests at 9, 9, 10 and 10 are all allowed. Four requests pass within two seconds.
- **Weighted estimate:** The estimate assumes that the previous block's requests were spread evenly. With window 10 and limit 10, ten requests at time 9 all count at time 14. The estimate weighs them as $10 \cdot 6/10 = 6$ and lets four more through. It can also be too strict. Ten requests at time 0 have expired at time 10, but the estimate is still 10. The code multiplies both sides by the window, so no float rounding enters.
- **Token bucket:** Credit is stored in units of $1/\text{interval}$ of a token, which keeps refills exact. With capacity 2 and interval 5, the average rate is 2 per 10 seconds. Requests at 0, 0 and 5 still all pass, so this rule does not meet the "at most $L$ per window" promise.
- **GCRA:** The state is the theoretical arrival time (TAT). Compute `new_tat = max(now, tat) + interval` and allow when `new_tat - now <= capacity * interval`. Store `new_tat` only when the request is allowed. The decisions match the token bucket because the credit equals `capacity * interval - max(0, tat - now)`.
- **Many threads:** `RequestGate` hashes each user to one of 16 shards, and each shard has one lock and one limiter. See follow-up 6.

**Follow-ups:**

1. **Memory growth and users who leave:** The deque of a user is cleaned only when that user sends another request, so an idle user keeps old entries. `forget_idle` removes such users in one pass over all users, and a background task would call it. `SelfCleaningRateLimiter` adds one shared queue of all allowed requests in time order. Every call drops the expired front of that queue, so no expired state survives a call. Its amortized cost stays $O(1)$, but it stores each entry twice. As a size estimate, one million full users with $L = 100$ and 8 bytes per timestamp need about 800 MB, and Python objects need more.
2. **Replacing the deque:** The user is full exactly when the $L$-th most recent allowed request is still inside the window. A circular array of the last $L$ allowed timestamps answers that with one comparison, and it needs no removal loop. `ReplacementRateLimiter` does this. The array does not shrink on its own, so idle users still need cleanup. If many requests share a second, store `(timestamp, count)` pairs instead. A user then holds at most $\min(L, W)$ pairs.
3. **Why the AI tool wrote it this way:** Defend each choice with a reason.
   - It uses a deque because a Python list needs $O(n)$ time to remove its first item.
   - It uses one deque per user because one shared log would make every user pay for the traffic of the others.
   - It cleans before it counts, so the length of the deque is the count.
   - It appends only on success, because the rule says that a rejected request is not recorded.
   - The trade is memory. The log is exact and can hold $L$ timestamps per user, while a counter is small and approximate.
   - Name something you checked yourself. The boundary at $t - W + 1$ is the best candidate, because an error of one second there is easy to miss.
4. **Timestamps out of order:** First ask whether the server clock can replace the caller's timestamp, because that removes the problem. If not, buffer requests for a short agreed delay and process them in sorted order, which adds that delay to each answer. If an immediate answer is required, keep a sorted list per user and state the rule again. A late request at $t$ also falls into windows that end after $t$, so a check of $[t - W + 1, t]$ alone can let some later window pass $L$.
5. **A new limiting rule:** Callers depend only on `check` and `allow`. Each rule is one class behind that interface, and `RequestGate` receives a function that builds the limiter. A new rule is then one new class and one changed argument.
6. **Many threads:** Cleaning, counting and appending must happen as one step. Without a lock, two threads can both see one free slot and both take it. One global lock is correct but makes unrelated users wait. A lock per shard keeps most users apart, and no per-user lock needs cleanup. The clock is read inside the lock, because otherwise two threads could enter with their times in the wrong order. Pass a clock that never goes back, such as `time.monotonic_ns`, with the window in nanoseconds.
7. **Many machines:** Routing each user to one machine keeps the state local, but a rebalance or a crash loses that user's history. The other choice is a shared store such as Redis, with the user id in the key. If a machine reads the count, decides, and then writes, two machines can both take the last slot. The whole decision has to run atomically in the store, for example as one Lua script. The script should also use the store's clock, because the machines' clocks can disagree. I did not run this sketch:

```lua
-- KEYS[1] = state key of the user; ARGV = window_ms, limit, unique request id
local c = redis.call('TIME')
local now = tonumber(c[1]) * 1000 + math.floor(tonumber(c[2]) / 1000)
local window, limit = tonumber(ARGV[1]), tonumber(ARGV[2])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
if redis.call('ZCARD', KEYS[1]) >= limit then return 0 end
redis.call('ZADD', KEYS[1], now, ARGV[3])
redis.call('PEXPIRE', KEYS[1], window)
return 1
```

   The member must be a unique request id. With the timestamp as the member, two requests in one millisecond would count once. Sorted set scores are doubles, so whole numbers are exact only up to $2^{53}$. Milliseconds fit, but the $10^{18}$ timestamps of the coding version would not.
8. **Shared store outage:** This is a product decision. For abuse protection I would allow requests, so that the limiter does not take the whole service down, and I would keep a rough local limit on each machine. For a hard paid quota or a sensitive action such as login attempts, I would reject them.
9. **Default rule:** I would choose the sliding window log when the promise is strict and $L$ is small, because it is exact and easy to explain. For many users or a large $L$, I would choose the token bucket or its GCRA form, because the state per user is constant. The fixed window fits rough daily quotas, where a double burst at midnight does no harm.

**Pitfalls:**

- Removing entries with `times[0] <= start` or starting the range at $t - W$. Both shift the boundary by one second.
- Storing rejected requests. A user who keeps retrying would then stay blocked.
- Keeping one global count, so that one busy user blocks everyone.
- Counting $t$ as a float. Timestamps up to $10^{18}$ do not fit exactly in a double.
- Forgetting that idle users stay in memory.
- Reading the clock outside the lock.
- Splitting the input with `str.splitlines`, which also breaks at some rare Unicode characters, or reading numbers with a plain `int`, which accepts `1_0` and digits of other scripts.
- Promising that a token bucket meets the "at most $L$ in any window" rule.
- Finishing in minutes with an AI tool and having nothing planned for the rest of the round. In the one report, the spare time became loose questions, and the result was a rejection.

**How to say it in the interview:**

1. "Before I write code or prompt the AI tool, I want to fix the rules: a sliding window, a separate quota per user, rejected requests are free, and a request stops counting after exactly `window` seconds."
2. "The simple version scans the whole history for each request, which is quadratic. Time only moves forward, so I can do better."
3. "Each user gets a queue of allowed timestamps. I drop expired ones from the front, compare the length with the limit, and append only when I allow the request."
4. "I will trace the example. The request at 3 is rejected, and the one at 11 passes because the range starts at 2 and the request from 1 has expired." Then run it, together with a test at the exact boundary.
5. "Each timestamp enters and leaves once, so the cost is constant amortized time per request. Memory is at most the limit per user, and idle users need cleanup."
6. "The trade is exactness against memory. Next I could add custom limits per user, make it safe for threads, or compare it with a token bucket. Which one matters most to you?"
