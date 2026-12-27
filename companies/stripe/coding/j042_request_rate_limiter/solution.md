# j042: Rate limiter per client key, solution

**Clarifying questions:** The summary leaves these points open, so ask them before you code.

- Does the limit hold in every sliding window, or only in fixed blocks such as calendar minutes?
- Does a request that is exactly one window old still count? I assume it does not, so the window is $(t - W, t]$.
- Does a denied request use quota? I assume it does not.
- Who supplies the timestamp, and can it arrive out of order? If it can, how late may it be?
- How many keys are active, and how large is the limit?
- Should the caller get only a boolean, or also a retry time?

**Brute force:** Store every accepted request and count those of this key inside $(t - W, t]$ on each call. With $r$ requests the total time is $O(r^2)$ in the worst case, and the space is $O(r)$.

**Optimal approach:** Step 1 is the sliding window log. Keep a deque of accepted timestamps for each key.

1. Remove entries from the front while the oldest one is at most $t - W$.
2. Accept if fewer than $L$ entries remain, and then append $t$. Otherwise deny and store nothing.

The key insight is that timestamps never decrease in step 1. The deque is therefore sorted, and expired entries sit at the front. An expired entry can never count again, so it is safe to drop it for good.

The check at request times covers every other window too. Take any window $(s, s + W]$ and let $t$ be the last accepted request in it. All accepted requests in that window lie in $(t - W, t]$, and the check at $t$ kept that count at $L$ or below.

Step 2 fixes a leak. The lazy cleanup above runs only when a key returns, so a key that never returns stays in the map.

- `forget_idle` looks at the newest entry of each key. If that entry has expired, all entries of the key have expired. A background task would call it once per window or so.
- `SelfCleaningRateLimiter` adds one queue of all acceptances in time order. Every call drops the expired front of that queue and removes the matching entry from its key. No stale key survives a call.

Step 3 covers three edge cases.

- **Burst:** Equal timestamps need no special code, because each accepted one is a separate entry.
- **Long gap:** All old entries expire at once. One call may then remove up to $L$ entries, but each entry is removed only once. Unused quota does not add up over the gap.
- **Late timestamps:** The step 1 check is wrong here. With limit 1 and window 10, accept a request at 12 and then judge a late one at 5. The window that ends at 5 is empty, but 5 and 12 share the window $(4, 14]$. The late request must be compared with acceptances after it as well.

`LateRateLimiter` keeps a sorted list per key. A window with more than $L$ requests exists exactly when some $L + 1$ neighbors in sorted order span less than $W$. The new timestamp changes only the groups that contain it, so the code checks at most $L + 1$ groups. An in-order request has just one group to check.

The delay limit makes cleanup safe. A future request has a timestamp of at least `latest - max_delay`. An entry at or before `latest - max_delay - window` is at least one window older than that, so it can never matter again.

`ArrivalOrderRateLimiter` is the simple answer. It moves a late timestamp up to the latest one and reuses step 1. The limit then holds for arrival times. It does not hold for the true timestamps, as Example 5 shows.

**Why it is optimal:** The program must output $r$ decisions, so $\Omega(r)$ total time is needed. The deque version reaches $O(r)$ expected time with hash maps.

The exact rule also needs real memory. Suppose $L \le W$ and a key has $L$ accepted requests at distinct times in $[1, W]$. Take two different sets of such times. Let $i$ be the first position where the sorted sets differ, with $a_i < b_i$. At time $a_i + W$ the first key has $i$ free slots and the second has only $i - 1$. Sending $L$ requests at that moment gives different answers, so the two histories need different stored states. An exact limiter thus needs at least $\log_2 \binom{W}{L}$ bits for one key in the worst case.

I do not claim that `LateRateLimiter` is optimal. Its cost is fine for small limits, and a balanced tree could lower the cost of a late insert.

**Complexity:** Here $L$ is the limit, $u$ is the number of stored keys, $W$ is the window and $D$ is `max_delay`.

| Class | Time per call | Space |
|---|---|---|
| `RateLimiter` | $O(1)$ amortized expected, $O(L)$ for a single call | up to $L$ timestamps per key |
| `RateLimiter.forget_idle` | $O(u)$, plus the release of the removed entries | $O(u)$ for the list of idle keys |
| `SelfCleaningRateLimiter` | $O(1)$ amortized expected, but one call after a long gap can clear every stored entry | about twice the entries, and no stale keys |
| `LateRateLimiter` | $O(m + L)$ for $m$ stored entries | $m \le L \lceil (W + D) / W \rceil$ per key |
| `ArrivalOrderRateLimiter` | same as `RateLimiter` | same as `RateLimiter` |
| `BurstRateLimiter` | $O(1)$ expected | 2 numbers per key |
| `CalendarRateLimiter` | $O(1)$ expected | 2 numbers per key |
| `MultiRuleRateLimiter` | $O(k)$ amortized for $k$ rules | sum of the limits per key |

The bound on $m$ holds because the stored entries lie in a span of length $W + D$. That many windows cover the span, and each window holds at most $L$ entries.

**Variants:**

1. **Tell the client when to retry:** On a denial the key is full, and the next slot opens when its oldest entry expires. The wait is `oldest + W - t`. In an HTTP API this value goes into the `Retry-After` header of a 429 response. Clients should add random jitter, because otherwise many of them return at the same moment.
2. **Set burst with a steady refill (token bucket):** The state is the credit and the time of the last update. Credit is stored in units of $1/\text{interval}$, so the refill is exact integer arithmetic. The bucket has its own rule. With capacity $L$ and interval $W/L$, the average rate matches step 1, but one window can hold more than $L$ requests. For $L = 2$ and $W = 10$, requests at 0, 0 and 5 all pass.
3. **Aligned windows (fixed window counter):** One block number and one count per key are enough. A burst can straddle a block edge, so up to $2L$ requests can pass within two adjacent moments. The example passes four requests at times 9 and 10 with a limit of 2.
4. **Several rules at once:** Check every rule first and record the request only when all of them have room. If the code records while it checks, a request that fails the second rule still uses quota of the first. The wait is the largest wait over the rules, because time passing without traffic only frees slots.
5. **Many threads:** Expire, count and insert must run as one step. Without a lock, two threads can both see the last free slot and both accept. `RequestGate` hashes keys to 16 shards with one lock each (lock striping), so unrelated keys rarely wait for each other. The clock is read inside the lock, because otherwise two threads could enter with times in the wrong order. Pass a clock that never goes back, such as `time.monotonic_ns`. Idle keys then need one cleanup pass per shard, or `SelfCleaningRateLimiter` inside each shard.
6. **Many servers:** See follow-ups 5 and 6.

The classes for variants 2, 3 and 4 keep the state of idle keys, as `RateLimiter` does before `forget_idle`. A production version also needs a cleanup pass. It can drop a key once its credit is full again, its block has passed, or its newest entry is older than the longest window.

| Rule | Accuracy for "at most $L$ in any window" | State per key | Burst behavior |
|---|---|---|---|
| Sliding window log | Exact | up to $L$ timestamps | Never above $L$ |
| Token bucket | Its own rule | 2 numbers | Set by `capacity` |
| Fixed window | Exact per block only | 2 numbers | Up to $2L$ around an edge |

**Follow-ups:**

1. **Memory for one million keys:** With every key full at 100 entries and 8 bytes per entry, the raw timestamps alone take about 800 MB. Python objects take more. If that is too much, I would move to a token bucket with two numbers per key and accept its looser rule.
2. **A burst of 100,000 requests in one second:** Denied requests store nothing, so memory stops at $L$ entries. When the limit itself is large, store `(timestamp, count)` pairs. A key then holds at most $\min(L, W)$ pairs with integer times. Coarser time buckets save more, and the answer is then approximate.
3. **A timestamp far in the future:** The latest time jumps ahead. `LateRateLimiter` then denies correct requests of every key as too late, and `ArrivalOrderRateLimiter` counts them all at the future time. Compare each timestamp with the server clock and reject those that are more than a small tolerance ahead. The best protection is to stamp requests on the server and ignore client time.
4. **Counting denied requests:** If they count, a client that retries in a tight loop stays blocked until it slows down. That punishes abuse, but it also locks out a client with a simple retry bug. I do not count them by default, and I would expose the choice as a setting.
5. **Many servers:** If each of $k$ servers allows $L$, the key can get $kL$. Keep the state in a shared store such as Redis, sharded by client key. If a server reads the count, decides, and then writes, two servers can both read the last free slot. The whole decision must run as one atomic script. I did not run this one.

```lua
-- Sliding window log. KEYS[1] = state of one client key
-- ARGV = window_ms, limit, unique request id
local c = redis.call('TIME')
local now = tonumber(c[1]) * 1000 + math.floor(tonumber(c[2]) / 1000)
local window, limit = tonumber(ARGV[1]), tonumber(ARGV[2])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
if redis.call('ZCARD', KEYS[1]) >= limit then return 0 end
redis.call('ZADD', KEYS[1], now, ARGV[3])
redis.call('PEXPIRE', KEYS[1], window)
return 1
```

   The request id must be unique, because two requests in the same millisecond would otherwise count once. The script reads the store's clock, so the servers' clocks do not matter. `PEXPIRE` does the job of step 2, since the store drops an idle key by itself. The price is one network call per request.
6. **The shared store is down:** For general abuse protection I would accept requests, because the limiter should not take the API down with it. A coarse limit in each server's memory serves as a backstop. I would deny when the limit protects something that must not be exceeded, such as a paid hard quota. This is a product decision, so I would ask.
7. **A limit per key that can change:** Look up the limit when the request arrives, through a map from key to plan and from plan to limit. `RateLimiter` then compares the current count with the current limit, so a lower limit takes effect at once and old entries drain on their own. A longer window is harder, because entries that already expired under the old window are gone.
8. **Testing:** Pass time in as an argument, so no test sleeps. Test both sides of the window edge, equal timestamps, a zero limit and separate keys. Then compare random request lists with a brute force that rescans the full history. For cleanup, call it at random moments and require identical decisions. For threads, count the acceptances and require exactly the limit.

**Pitfalls:**

- Using `<` where the window edge needs `<=` when old entries are removed. Example 1 then fails at time 10.
- Storing denied requests. A key that keeps retrying would stay blocked.
- Checking only the window that ends at a late timestamp. Acceptances after it count too.
- Cleaning up late-request state with the step 2 cutoff. A late request could then pass, because the entry that blocks it is gone.
- Letting a zero limit reach the first entry of an empty deque.
- Deleting from a dictionary while a loop reads it. Python raises `RuntimeError`, so collect the idle keys first.
- Calling the token bucket an exact sliding window.

**How to say it in the interview:**

1. "Before I code, I want to fix the window edge, whether denied requests count, and who supplies the time." Write the answers down.
2. "Each key gets a deque of accepted times. Expired ones are at the front, so I drop them, compare the size with the limit, and append only when I accept."
3. Trace window 10 and limit 2 by hand: 0 and 3 pass, 9 is denied, and 10 passes. Run the code on that example before the next step.
4. "Each entry enters and leaves once, so a call is constant amortized time. A key that never returns would stay in the map, so I add a cleanup that looks only at each key's newest entry."
5. "For late timestamps I see two choices. I can count them at arrival, which is simple, or keep true times, which needs a delay limit and a check in both directions. Which one does the product need?"
6. "For many threads the decision goes under one lock per shard. For many servers it runs as one script in a shared store, and we choose what happens when that store is down."

**Reuse note:** Steps 1 and 2 and variants 1, 2, 3 and 5 started from an earlier answer to a per-user rate limiter question. The late-request classes, the several-rules variant and their tests were written for this entry.
