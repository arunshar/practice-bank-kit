# w056: Rate limiter per client, solution

**Clarifying questions:** The report gives only the call `allow(client_id)`, so ask these before you code.

- Should a client be able to send a short burst, or must the limit hold in every window?
- What are the limit and the time unit, and do all clients share them?
- Does a rejected request count against the client?
- Is this one thread, many threads or many servers? How many clients are active?
- May I take a clock as an argument, so that the code can be tested?

**Brute force:** Store the time of every accepted request. On each call, scan the history and check the rule. With $r$ requests, one call costs $O(r)$, the total is $O(r^2)$, and the space is $O(r)$.

**Optimal approach:** Use a token bucket. Keep two numbers per client, the token count and the time of the last update. On each call:

1. Read the clock.
2. Add `elapsed * refill_rate` to the tokens, and cap the result at `capacity`.
3. If at least one token exists, take it and accept. Otherwise reject.

The key insight is that the refill can be computed when a request arrives. No timer or background thread is needed. A new client starts with a full bucket.

The steps must run as one unit, so each client has its own lock. A second lock guards the map and is taken only when a new client appears. `setdefault` looks again inside that lock, so two threads cannot create two full buckets for one client. The first read of the map takes no lock, which relies on `dict.get` being safe next to a writer in CPython.

**Why it is optimal:** Each call does a constant number of dictionary and arithmetic steps, and it must at least read its input and answer. A client that has spent credit needs some stored state, because forgetting it would hand out a full bucket again. The bucket stores two numbers per client, whatever the request count. These bounds treat arithmetic as constant time. Large `Fraction` values would cost more.

**Complexity:** Here $c$ is the number of clients seen and $N$ is the window limit.

| Class | Time per call | Space |
|---|---|---|
| `RateLimiter` | $O(1)$ expected | $O(c)$ |
| `AlignedWindowLimiter` | $O(1)$ expected | $O(c)$ |
| `AnyWindowLimiter` | $O(1)$ amortized expected, $O(N)$ for a single call | $O(N)$ per client |
| `RedisRateLimiter` | $O(1)$ plus one network round trip | $O(1)$ per active key |

**Variants:**

| Rule | What it promises | State per client | Bursts |
|---|---|---|---|
| Fixed window | At most $N$ per aligned block | A block number and a count | Up to $2N$ around a block edge |
| Sliding window log | At most $N$ in every window, exactly | Up to $N$ times | Never above $N$ in a window |
| Token bucket | At most $C + rT$ in any span of length $T$, with capacity $C$ and rate $r$ | Two numbers | Set by $C$ |

- **Fixed window:** It is the simplest baseline. With limit 2 and window 10, requests at 9, 9, 10 and 10 all pass.
- **Sliding window log:** Keep a deque of accepted times. Drop entries at or before `now - window`, then compare the length with the limit. The memory grows with the limit, so a limit of 10,000 per client is expensive. The source says that this rule is usually rejected for production because of memory.
- **Token bucket:** It does not meet the sliding window promise. With capacity 2 and rate 0.2, requests at 0, 0 and 5 all pass, which is three within 10 time units.
- **Distributed version:** The script reads the hash, refills, spends and writes. Redis runs one script at a time on a node, so no other command runs between the read and the write. A plain `GET`, a local decision and a `SET` would let two servers spend the same token. The script reads time from the Redis server, so server clock skew does not matter. The key expires after a full refill time, when a missing key and a full bucket mean the same thing. I did not run the Lua script, because this machine has no Redis or Lua. The tests use a Python stand-in that follows the same contract, so they check the wrapper and not the script. The script expects Redis 5 or later, since it calls `TIME` and then writes.

**Follow-ups:**

1. **Thread safety:** One global lock is correct and simple, but all clients wait for each other. One lock per client lets different clients proceed separately. In Java, use `ConcurrentHashMap.computeIfAbsent` or `compute`. An atomic update with compare-and-swap also works if both numbers change together, so a single `AtomicLong` needs them packed or replaced by one timestamp. In CPython the global interpreter lock does not make a read, compute and write sequence atomic.
2. **Many servers:** If each of $k$ servers allows $N$ on its own, a client can get $kN$. Put the state in Redis and shard the keys by client id with consistent hashing. All requests of one client then meet on one node. A very busy client makes a hot key, which a local pre-check or leasing tokens in batches can relieve. Leasing gives up some precision.
3. **Atomicity of the script:** Redis executes a script without interleaving other commands, so two callers see the bucket one after the other. This is isolation and not rollback. A script that fails halfway keeps the writes it already made. My script writes only at the end. Replication is asynchronous, so a failover can lose recent spending and let a few extra requests pass.
4. **Trade-off comparison:** I would say the table above, then pick the token bucket for an API that should tolerate short bursts. I would switch to the log when the limit is small and a strict promise matters, such as login attempts.
5. **Store unreachable:** Failing closed protects the services behind the limiter, but it turns a store outage into a full outage. Failing open keeps the service up without protection. A middle choice is to fail open with a smaller local limit. I would ask which risk matters more. The code uses a short list of error types, so a script bug is not hidden. With redis-py, pass `redis.exceptions.ConnectionError` and `redis.exceptions.TimeoutError`, because they are not the built-in classes. Set a short client timeout too.
6. **Tiers:** Look up the client's tier when the request arrives, and keep that lookup apart from the counters. Each tier maps to a capacity and a rate. After a change, the tokens are capped at the new capacity on the next call.

**Memory for idle clients:** A bucket that has had time to refill completely carries no information. A periodic sweep can delete it. The sweep must hold the map lock and the client lock, and `allow` must then recheck that its record is still in the map. The code here leaves eviction out.

**Preparation notes from the source:**

- Write the single-process token bucket from scratch in under 15 minutes, and check the refill arithmetic against the expected steady rate.
- Write the same rule as a `RedisRateLimiter` wrapper with a Lua script, and be able to explain why it is atomic.
- Practice the comparison of the three rules aloud. The interviewer in the reported round weighted the discussion heavily.
- Mention the fixed window early as the simple baseline, so that the trade-off is on record.

**Pitfalls:**

- Adding the refill without the cap lets an idle client save unlimited credit.
- Moving the update time without adding the refill loses partial credit.
- Storing whole tokens only loses the fraction on every call.
- A wall clock can jump. Use a monotonic clock in one process.
- Reading the clock before taking the lock lets an older time arrive late. Move time forward only.
- Float rounding can leave 0.9999999 where you expect 1. Use integer time units, such as microseconds, when the exact edge matters.
- Creating the per-client lock without a guard can create two buckets.

**How to say it in the interview:**

1. "Let me confirm the rule: should short bursts pass, and is the limit per client?"
2. "There are three common rules. A fixed window is simplest but doubles at edges. A log is exact but stores every time. A token bucket stores two numbers and allows a set burst. I will use the bucket."
3. "I will refill on demand from an injected clock, so there is no timer and I can test it."
4. "The refill, check and spend must be one step, so I lock per client."
5. "Let me test a burst, a refill, a partial refill and two clients."
6. "Across servers I move the same step into a Redis script, shard by client, and choose with you between failing open and closed."
