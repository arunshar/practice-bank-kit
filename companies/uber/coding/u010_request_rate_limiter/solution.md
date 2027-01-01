# u010: Per-user rate limiter with a thread-safe variant, solution

**Clarifying questions:** The prompt leaves these out, so ask them before you code.

- Must the limit hold in every sliding window, or is a short burst acceptable?
- Does a request that is exactly one window old still count? I assume it does not, so the window is $(t - W, t]$.
- Does a denied request use quota? I assume it does not.
- Who supplies the time, and can it arrive out of order?
- Is this one thread, many threads or many machines? How many users are active?
- Can one request cost more than one token?

**Brute force:** Store every accepted request and count those of this user inside $(t - W, t]$ on each call. With $r$ requests the total time is $O(r^2)$ in the worst case, and the space is $O(r)$.

**Optimal approach:** The base version is the sliding window log. Keep a deque of accepted timestamps for each user.

1. Remove entries from the front while the oldest one is at most $t - W$.
2. If $N$ entries remain, deny and store nothing.
3. Otherwise append $t$ and accept.

The key insight is that timestamps never decrease. The deque is therefore sorted, and all expired entries sit at the front. An expired entry can never count again, so it is safe to drop it for good.

The check at request times covers every other window too. Take any window $(s, s + W]$ and let $t$ be the last accepted request in it. All accepted requests in that window lie in $(t - W, t]$, and the check at $t$ kept that count at $N$ or below.

The token bucket keeps two numbers, the token count and the time of the last update. A call first adds `elapsed * refill_rate`, capped at `capacity`, and then compares and subtracts. No background thread is needed, because the refill is computed on demand. One lock covers all three steps.

**Why it is optimal:** The program must output $r$ decisions, so $\Omega(r)$ total time is needed. The deque version reaches $O(r)$ expected time with hash maps, and the token bucket does constant work per call.

The exact sliding rule also needs real memory. Suppose $N \le W$ and a user has $N$ accepted requests at distinct integer times in $[1, W]$. Take two different sets of such times. Let $i$ be the first position where the sorted sets differ, with $a_i < b_i$. At time $a_i + W$ the first user has $i$ free slots and the second has only $i - 1$. Sending $N$ requests at that moment gives different answers, so the two histories need different stored states. An exact limiter thus needs at least $\log_2 \binom{W}{N}$ bits for one user in the worst case. A rule with two numbers per user gives up this exact guarantee when $N$ and $W$ grow.

**Complexity:** Here $N$ is the limit and $u$ is the number of users.

| Class | Time per call | Space |
|---|---|---|
| `RateLimiter` | $O(1)$ amortized, $O(N)$ for a single call | $O(N)$ per user |
| `TokenBucket` | $O(1)$ | $O(1)$ |
| `UserTokenBuckets` | $O(1)$ expected | $O(u)$ |
| `LeakyBucketQueue`, `CalendarRateLimiter`, `EstimatingRateLimiter` | $O(1)$ expected | $O(u)$ |
| `RuleBasedLimiter` | $O(\log k)$ amortized for $k$ held slots | $O(k)$ per pair |
| `LeasedTokens` | $O(1)$, with one shared call per batch when the bucket holds a full batch, and up to two shared calls per request when it does not | $O(1)$ per worker |

These bounds treat arithmetic on the numbers as constant time.

**Variants:**

1. **Shared token bucket:** The state is `tokens` and `updated`. The invariant is $0 \le$ `tokens` $\le$ `capacity`. Without a lock, two races can accept more requests than the bucket allows. Two threads can both see one token and both take it, and two threads can both add the refill for the same time span. Input checks stay outside the lock, so the locked part is a few arithmetic steps. In CPython the global interpreter lock does not help here, because a thread switch can happen between the comparison and the subtraction.
2. **One bucket per user:** A map from user to bucket gives each user a separate lock. A second lock guards the map, and only the first request of a user takes it. `setdefault` looks again inside that lock, so two threads cannot create two full buckets for one user. The lock-free first read relies on `dict.get` being safe next to a writer, which holds in CPython. In Java use `ConcurrentHashMap.computeIfAbsent`.
3. **Token bucket or leaky bucket:** The token bucket limits what enters and allows a burst of `capacity`. The leaky bucket as a queue spaces out what leaves. It suits a downstream service that cannot take bursts, and the price is added waiting. For a public API I choose the token bucket, because users do send short bursts and should not wait. The name "leaky bucket" is also used for a counter that drains at a steady rate. That form makes the same decisions as a token bucket, so ask which one the interviewer means.
4. **Aligned windows (fixed window counter):** It needs one count per user, but a burst can straddle a block edge. With limit 2 and window 10, requests at 9, 9, 10 and 10 all pass.
5. **Weighted estimate (sliding window counter):** It assumes that the previous block's requests were spread evenly. With limit 10 and window 10, ten requests at time 9 all still count at time 14. The estimate weighs them as $10 \cdot 6/10 = 6$ and lets four more through. It can also be too strict, because ten requests at time 0 have expired at time 10 and still weigh 10. The code multiplies both sides by the window, so no float rounding enters.

| Rule | Accuracy for "at most $N$ in any window" | State per user | Burst behavior |
|---|---|---|---|
| Sliding log | Exact | up to $N$ times | Never above $N$ in a window |
| Fixed window | Exact per block only | 1 count | Up to $2N$ around an edge |
| Sliding counter | Approximate | 2 counts | Can pass $N$, as shown above |
| Token bucket | Its own rule: at most `capacity + rate * T` in a span of length $T$ | 2 numbers | Set by `capacity` |
| Leaky bucket queue | Its own rule | 1 number | Output is evenly spaced |

A token bucket with capacity $N$ and rate $N/W$ has the right average, but it does not meet the sliding window rule. For $N = 2$ and $W = 10$, requests at 0, 0 and 5 all pass.

**Follow-ups:**

1. **Different limits per user:** Look up the limit when a request arrives, and keep it apart from the counting state. In practice a user maps to a tier and a tier maps to a rule, so a plan change edits one entry.
2. **Rules per endpoint and at run time:** `RuleBasedLimiter` keeps rules in one map and state in another, both keyed by user and endpoint. It checks at most four rule keys, from the most specific to the default.
   - A changed window needs a clear meaning. I store the expiry time of each slot, so an accepted request keeps the window it was accepted under. A shorter window can make a later request expire first, so the slots go into a min-heap and a deque would be wrong.
   - The simpler choice is to reset the counts on a change. That lets a user get a fresh quota with each change.
   - To mix algorithms, each rule object can carry its own strategy and state behind one `allow` interface.
   - In a service, rules come from a config store. Each instance reads an immutable snapshot and swaps the reference, so a request never sees half of an update.
3. **Several instances:** If each instance allows $N$, then $k$ instances allow $kN$. The usual answer is one shared store such as Redis, with the state sharded by user id. A `GET`, a local decision and then a `SET` has the same race as unlocked threads, so the whole decision must run as one Lua script. The source names an atomic `INCR` with `EXPIRE`, which is the fixed window rule. I did not run this script.

```lua
-- Fixed window counter. KEYS[1] = "user:block"; ARGV = limit, window in seconds
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[2]) end
return n <= tonumber(ARGV[1]) and 1 or 0
```

   The script joins the two commands, because a client that crashes between them would leave a counter that never expires. For a token bucket, store `tokens` and `updated` in one hash, run the same refill steps in Lua, and read the time from the Redis server so that instance clocks do not matter. The cost is one network call per request. If the store is down, I would accept requests for general abuse protection and keep a coarse local limit as a backstop. I would deny for paid hard quotas. Routing each user to one instance avoids the shared store, but a rebalance loses that user's state.
4. **One user at 10,000 requests per second:** First compare that rate with the limit.
   - If the limit is far below it, most requests are denied. An instance can remember "this user is denied until time $x$" and answer from memory, so the shared store sees few of them.
   - If the user is allowed that much traffic, the shared key becomes hot. Each instance can take tokens in batches, which `LeasedTokens` shows. A batch of 100 turns 10,000 calls per second into about 100.
   - The source also suggests splitting the counter into several keys. Each of $k$ keys then gets $N/k$ of the limit. An uneven spread denies some requests while other keys still have room.
5. **Lock contention:**
   - **One global lock:** It is correct and simple, but every user waits for every other user.
   - **One lock per bucket:** Only requests of the same user meet. A fixed array of locks indexed by a hash of the user (lock striping) uses less memory, and a few unrelated users then share a lock.
   - **Atomic update:** Store the whole bucket in one 64-bit number, the time at which it would be full again. A compare-and-swap loop then replaces the lock. This is the GCRA form of the token bucket. No thread sleeps on a lock, but threads still retry on one hot cache line.
   - **Batches:** `LeasedTokens` lowers the number of shared calls while the shared bucket can supply full batches. When it cannot, one request can make two shared calls, so batching then adds load. The total still stays within what the shared bucket released. Two effects remain. Tokens can sit unused with an idle worker, and the peak burst grows by up to `batch - 1` tokens per worker. Give a lease a short lifetime if that matters.
   - Two separate atomic variables for the tokens and the time are not enough, because another thread can act between the two updates.

I compiled this C++17 class and ran it with 8 threads against one bucket of 1,000 tokens, and exactly 1,000 calls passed. It is not part of the Python tests. Its limits are integer nanoseconds per token and values that fit in 64 bits. It is also stricter than `TokenBucket` when a thread arrives late. An older `now` makes the bucket look emptier, so the call can be denied although tokens exist.

```cpp
class AtomicBucket {
 public:
  AtomicBucket(std::int64_t capacity, std::int64_t ns_per_token)
      : ns_per_token_(ns_per_token), full_ns_(capacity * ns_per_token) {}

  bool allow(std::int64_t now_ns, std::int64_t cost = 1) {
    std::int64_t seen = full_at_.load();
    while (true) {
      std::int64_t next = std::max(seen, now_ns) + cost * ns_per_token_;
      if (next - now_ns > full_ns_) return false;
      if (full_at_.compare_exchange_weak(seen, next)) return true;
      // Another thread won. seen now holds its value, so decide again.
    }
  }

 private:
  const std::int64_t ns_per_token_;
  const std::int64_t full_ns_;
  std::atomic<std::int64_t> full_at_{0};  // when the bucket would be full again
};
```

**Pitfalls:**

- Using `<` where the window edge needs `<=` when old entries are removed. The first example then fails at time 10.
- Storing denied requests. A user who keeps retrying would stay blocked.
- Locking the refill and the use separately. Each step is then atomic, but the pair is not.
- Moving `updated` back when a late thread brings an older time. The next call would earn the same refill twice.
- Trusting floats at the exact edge. Ten additions of 0.1 give 0.9999999999999999, so a bucket that refills 0.1 per second and is asked every second denies the call that should pass at 10 seconds. The source's own code uses floats, and its judge might expect that rounding. `run_commands` uses exact fractions, so a result could differ in such a case.
- Promising that a token bucket meets "at most $N$ in any window".
- Forgetting idle users. The per-user maps here never shrink. A background task can drop a user whose newest entry has expired, or whose bucket would be full again, because a new entry behaves the same.
- Calling `time.time()` for the clock. It can jump back, so use a monotonic clock within one process, and read it inside the lock if order matters.

**How to say it in the interview:**

1. "Before I code, I want to settle the window edge, whether denied requests count, who supplies the time, and whether many threads call this." Write the answers down.
2. "The exact rule is a sliding window. Each user gets a deque of accepted times. Expired ones are at the front, so I drop them, compare the size with the limit, and append only when I accept."
3. Trace limit 2 and window 10 by hand: 0 and 1 pass, 9 is denied, and 10 passes. Then name two more tests, a second user and a limit of zero.
4. "That is constant amortized time and up to $N$ times per user. If a small burst is fine, a token bucket needs two numbers." Compare it with the leaky bucket in one sentence.
5. "For threads, refill, compare and subtract are one critical section. I use one lock per bucket, so users do not block each other. A hot bucket can move to a compare-and-swap loop or to batches."
6. "For many instances the same decision runs as one script in a shared store, and I would ask the product team whether to accept or deny when that store is down."

**Reuse note:** The sliding window, aligned window, weighted estimate and leaky bucket parts started from an earlier answer to a per-user rate limiter question. The shared bucket, the per-user locks, the run-time rules, the batching and the contention answers were added for this entry.
