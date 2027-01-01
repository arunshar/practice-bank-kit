# f008: Solution

**Clarifying questions:**

- What does a limit mean: a burst size with a steady refill, or N requests per window? I take a burst with a refill, because a tier then needs only two numbers.
- What is the default policy? I choose default-deny, and the constructor can change it. Default-allow suits a limiter that only protects against accidents, because a configuration mistake then does not cause an outage.
- What happens to existing clients when limits change? A raise adds no permits, a cut applies at once, and earlier time counts at the old rate.
- Can a broken update arrive at run time? Yes. It must not crash a request, so the tier uses the default policy and `set_tier` returns `False` to warn the operator.
- Do many threads call the service? I assume yes and use one lock.
- May I use AI in this round? The rule differs by team and by round, so ask.

**Brute force:** Store the time of every accepted request and every configuration change. On each request, replay the client's history to find the permits it holds. With $h$ past events the cost is $O(h)$ time per request and $O(h)$ memory per client, and both grow without bound. A background job that adds permits to every client each second is also wasteful, because it does $O(\text{clients})$ work per second even when nobody calls.

**Optimal approach:** Use a token bucket with a lazy refill. A bucket is a counter of permits (tokens). The key insight is that nobody needs the count between requests, so it can be computed on demand from two numbers: the tokens at the last update, and the time of that update.

$$\text{tokens}(now) = \min(\text{capacity},\ \text{tokens} + (now - \text{updated}) \cdot \text{refill\_rate})$$

The request passes when the result is at least 1, and it then spends one token. Three design choices handle the run-time changes:

1. **Limits live in one place:** The service has a map from client to tier, a map from tier to limits, and a map from client to bucket. The bucket holds no copy of the limits. Each request reads the tier's current limits, so the next request sees an update.
2. **Settle before a change:** The formula assumes that the rate and the capacity were constant since `updated`. So `set_tier` first computes the tokens of that tier's buckets under the old limits, stores them with the current time, and then installs the new limits. `set_client` does the same for one bucket.
3. **One path to the default:** A client without a tier, an unknown tier and broken settings all give `None` from one lookup. They cannot drift apart.

The settling step prevents a quiet bug. Take a free client that holds 5 tokens and stays idle for 100 seconds. The operator raises the capacity from 5 to 10. Without settling, the next request computes $\min(10, 5 + 100 \cdot 1) = 10$, so the client gets 5 tokens at once. The rule says that a raise adds nothing.

**Why it is optimal:** `allow` does a fixed number of dictionary lookups and arithmetic steps, so it takes $O(1)$ expected time, and no algorithm can do better than a constant. For memory, take $n$ clients in a tier with a capacity of 1 and a refill rate of 0. Each client has either spent its permit or not, and the next answer differs in the two cases. The service must tell $2^n$ situations apart, so it needs at least $n$ bits. Storing $O(1)$ numbers per active client matches that growth. I do not claim that the cost of `set_tier` is minimal, and the version log below lowers it.

**Why the limit holds:** While the limits stay fixed, a bucket starts any interval of length $T$ with at most `capacity` tokens and earns at most $T \cdot$ `refill_rate`. So a client gets at most $\text{capacity} + T \cdot \text{refill\_rate}$ accepted requests in it.

**Complexity:** Let $B$ be the number of buckets.

| Operation | Time | Note |
|---|---|---|
| `allow` | $O(1)$ expected | The lock covers a few steps |
| `set_client` | $O(1)$ expected | It settles one bucket |
| `set_tier` | $O(B)$ | It scans the buckets under the lock |
| Memory | $O(B + \text{clients} + \text{tiers})$ | Clients in the fallback get no bucket |

If the pause in `set_tier` is too long, keep a short list of (time, limits) versions per tier. Each bucket stores the last version that it saw and walks the newer ones at its next request. An update is then $O(1)$, and the request pays for the versions that it missed.

**Variants:**

1. **Phone screen:** Write `_parse_limits`, the bucket and `TieredRateLimiter`, and skip the shared fallback allowance. A good split of the hour is 5 minutes for questions, 15 for code, 15 for tests, 10 for algorithms and 10 for the cluster. The remaining 5 minutes are spare.
2. **AI Augmented Coding:** Ask whether tiers and run-time changes apply. Decide the rules yourself first and give them to the AI as a numbered specification. Ask for the smallest version. Then review its output against this list: elapsed time times rate, clamp at capacity, limits read on every request, broken settings, the lock around the whole step, and an injected clock. Write at least one test by hand that you expect to fail on a wrong version, and say aloud what you accepted and what you rejected.
3. **Backend onsite:** The same plan applies. Sketch the three maps before any code.
4. **Per-key sliding window:** `SlidingWindowLimiter` keeps a queue of accepted timestamps per key. It drops entries at or before $t - window$ and accepts when fewer than `limit` remain. Each timestamp enters and leaves once, so the amortized time is $O(1)$, and the memory is $O(\text{limit})$ per key.

**Follow-ups:**

1. **Why a token bucket, and what are the alternatives?** It allows a set burst, holds a steady long-term rate, stores two numbers per client, and maps a tier to two settings. Its weakness is that a full bucket plus the refill lets more than `capacity` requests through in a short window.

   | Algorithm | State per client | Strength | Weakness | Right choice when |
   |---|---|---|---|---|
   | Fixed window | Block and count | It is the simplest | Up to twice the limit can pass around a block edge | A coarse quota is enough, such as a daily cap |
   | Sliding-window log | Up to `limit` timestamps | It is exact for any window | Memory grows with the limit | Limits are small and must be exact |
   | Sliding-window counter | Two counts | It is cheap and smooths the edge | It is an estimate that assumes even traffic in the previous block | Limits are large and a small error is fine |
   | Token bucket | Tokens and time | It allows a controlled burst | A burst reaches the backend | A public API has tiers |
   | Leaky bucket (as a queue) | Next free time or a queue | Output is steady | Requests wait, or are dropped when the queue is full | A fragile service needs a constant rate |

2. **Tests that show it works:** Test one rule at a time with a fake clock: a drained burst, a partial refill, the clamp after a long idle time, a raise and a cut in mid-stream, a rate change, a moved client, an unknown client and every kind of broken settings. Then compare random operations with a slow model that moves each client forward one second at a time. A thread test checks that eight threads never spend more than the capacity. A passing test proves little until it can fail, so plant a bug such as capacity in place of the rate and confirm that a test catches it.
3. **How to test the refill:** Pass the clock in as a function. Production uses `time.monotonic`, which does not jump when the system time is corrected. A test uses `FakeClock` and calls `advance(2)`, so it is fast and exact and can reach the edge at exactly one token. Patching `time.monotonic` with a mock has no effect on this class once the module is loaded, because Python binds the default clock when it defines the class. Such a patch must be in place before the import. Sleeping works without any change to the code, but it is slow and can fail on a busy machine. I keep one short sleep test to check the default clock.
4. **From one process to a cluster:** I would walk through six points.
   - **State placement:** Gateways become stateless, and the buckets move to a shared store such as Redis, sharded by client id. All requests of one client then meet the same bucket.
   - **Atomicity:** A separate read and write lets two gateways spend the same token. The refill, the check and the decrement must run as one step in the store. This Lua script does that. I have not run it here. It leaves out key expiry, which real code needs so that idle buckets do not stay forever.

     ```lua
     -- KEYS[1] = bucket key, ARGV[1] = capacity, ARGV[2] = refill rate per second
     local capacity, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
     local t = redis.call('TIME')
     local now = tonumber(t[1]) + tonumber(t[2]) / 1000000
     local b = redis.call('HMGET', KEYS[1], 'tokens', 'updated')
     local tokens = tonumber(b[1]) or capacity
     local updated = tonumber(b[2]) or now
     tokens = math.min(capacity, tokens + math.max(0, now - updated) * rate)
     if tokens < 1 then return 0 end
     redis.call('HSET', KEYS[1], 'tokens', string.format('%.17g', tokens - 1),
                'updated', string.format('%.17g', math.max(now, updated)))
     return 1
     ```

   - **Clock skew:** The script reads the store's clock, so differences between gateways do not matter. After a failover the new primary may be slightly behind, and the `max(0, ...)` guard then earns nothing for a moment.
   - **Tier settings:** Keep them in a versioned configuration store. Gateways watch it and cache it, so an update reaches all of them within a short delay. If the very next request must see the change everywhere, each request has to read the settings from the authoritative store, which costs latency. The script applies the current limits to the whole gap since the last request. An idle client can therefore get up to one new capacity early after a change. The bucket can store the version it last saw if that matters.
   - **Slow or failed store:** Use a short timeout and a circuit breaker, which stops calling a failing store for a while. Then choose per tier or per endpoint. Fail open keeps customers working but removes protection. Fail closed protects an expensive or sensitive backend but turns a store outage into a full outage. A middle way is a local bucket in each gateway with a share of the limit, such as the limit divided by the number of gateways. Replication is usually asynchronous, so a failover can lose the last few decrements and accept a few extra requests.
   - **Hot clients and latency:** A gateway can lease a small batch of tokens and spend them locally. This cuts calls to the store. The price is that unused leased tokens sit in one gateway while another gateway rejects the same client.

**Pitfalls:**

- Multiplying the elapsed time by the capacity is a common refill bug. The rate is the right factor.
- Forgetting the clamp lets an idle client save up an unlimited burst.
- Copying the limits into the bucket at creation hides every later update from existing clients.
- Topping up the bucket on a raise or on a tier move lets a client gain permits by switching tiers.
- `True` is an `int` in Python, and `nan` fails every comparison. A check written as `if rate < 0` lets `nan` through, so check that the value lies inside the range.
- A bucket per unknown id lets a caller fill the memory with invented ids. Fallback clients share one bucket for this reason. The cost is that one noisy unknown client can use up the shared allowance. A broken tier update also sends all clients of that tier to it.
- Falling back on broken settings follows the prompt. In production I would suggest rejecting the update and keeping the last good settings, because one typo would otherwise block a whole tier.
- Buckets of idle clients stay in memory. Dropping a full one is almost free of effect, because a new bucket also starts full. The difference shows when the client's ceiling has gone up since, through a raise or a move to a larger tier. The new bucket then starts at the higher ceiling. `SlidingWindowLimiter` also keeps one queue per key that it has seen.
- One global lock is fine for this size. If it becomes a bottleneck, split the clients over several locks by hash.

**A note on the source:** Its third follow-up says that the real clock is too fast for a refill between calls. I read this as "the calls of a test are only microseconds apart, so almost nothing refills". The source gives no worked example, so the tests check only the rules above.

**How to say it in the interview:**

1. "Let me confirm the rules first. I will deny by default, and I want to agree on what a limit change does to existing clients."
2. "I will use a token bucket with a lazy refill. Each client stores a token count and a time, and each tier stores a capacity and a rate."
3. "Limits are read on every request and never copied into the bucket. Before an update I settle the buckets under the old limits, so a raise adds no tokens."
4. "The clock is a parameter. I will now write tests for the burst, the refill, a raise, a cut and an unknown client." Run them and read the results aloud.
5. "The closest alternative is a sliding-window log. It is exact, but it stores up to one timestamp per allowed request."
6. "For a cluster I would move the buckets to a shared store with one atomic script, use the store's clock, and choose fail open or fail closed per tier." Reach this step with at least 10 minutes left.
