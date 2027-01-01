# j042: Rate limiter per client key, solution

**Clarifying questions:** The source suggests the first four, and I added the last three.

- Does `hit` block a request over the limit, or does it only record it? The statement says that it records, so a key can hold more hits than the limit.
- Are timestamps always positive? I accept 0 and above.
- Is the unit seconds or milliseconds? The code does not care, but the caller must use one unit.
- Does `allowed` count the request that is about to be made? I count past hits only, so the test is `count < max_requests`.
- Does a hit that is exactly one window old still count? Example 1 says no, because the hit at 2 is gone at time 12.
- How late can a timestamp be?
- How many keys are active, and how large is the limit?

**Brute force:** Store every hit in one list. On each call, scan the list and count the hits of this key that are newer than $t - W$. With $r$ calls the total time is $O(r^2)$ in the worst case, and the space is $O(r)$.

**Optimal approach:** Keep a deque of hit times for each key, in time order. Every method starts with the same cleanup.

1. Remove entries from the front while the oldest one is at most $t - W$. Delete the key from the dictionary when its deque becomes empty.
2. `allowed` compares the number of entries left with the limit.
3. `hit` adds the timestamp at its place in time order.
4. `check_and_hit` compares first and adds only when there is room.

*Part 1:* The key insight is that expired hits sit at the front of a sorted deque. An expired hit can never count again, so it is safe to drop it for good.

*Part 2:* Deleting the empty key matters, because a dictionary of empty deques still grows with every key that was ever seen. The order of steps inside `hit` matters too. The cleanup can delete the key just before the new hit is stored. So the code must look the deque up after the cleanup. If it looks up first, it appends to a deque that is no longer in the dictionary, and the hit is lost. My first test is therefore one hit on a new key, and the second is a hit after a long gap.

The cleanup on access never touches a key that stays away. `remove_idle` handles those keys. It looks only at the newest hit of each key, because all other hits are older. A background task can call it about once per window.

*Part 3:* A burst needs no special code, because equal timestamps are separate entries. A new key has no deque and counts as 0. After a long gap all old entries expire in one call.

A late hit breaks the simple version. After hits at 10 and then 8, a plain append gives the order 10, 8. At time 18 the front entry 10 still counts, so the loop stops and the expired 8 stays behind it. The fix puts the late hit in its place. The code pops the newer entries from the back, appends the late one and puts the newer ones back. An on-time hit skips this loop.

The source suggests a sorted list with a binary search for the place. That also works. The search is fast, but the insert and the removal from the front both shift entries, so one call costs up to $O(m)$ for $m$ stored hits. The deque is better when most hits are on time.

*Memory of a key over its limit:* `hit` records without a limit, so a client that ignores refusals could store millions of entries. Only the newest `max_requests` hits matter. If $c$ hits still count, the newest $L$ stored hits contain exactly $\min(c, L)$ of them, and `allowed` asks only whether $c < L$. So the code uses `deque(maxlen=max_requests)`, which drops the oldest entry by itself. This is the ring buffer idea, and the answers do not change.

*Part 4:* `check_and_hit` must be one step for every other thread. A lock around it gives that. One lock for the whole limiter would make all users wait for each other. The code uses 16 shards, and each shard has one lock and one plain `RateLimiter`. A key always maps to the same shard, so two calls for one key never run together, and calls for two keys rarely meet.

**Why it is optimal:** Reading $r$ calls and giving an answer to each `allowed` call takes $\Omega(r)$ time when the calls contain $\Omega(r)$ questions. The deque reaches $O(r)$ expected time in total when timestamps arrive in order.

The exact rule also needs real memory. Suppose $1 \le L \le W$ and a key has $L$ hits at distinct times in $[1, W]$. Take two different sets of such times, sort them, and let $i$ be the first position where they differ, with $a_i < b_i$. At time $a_i + W$ the first key still counts $L - i$ hits and the second counts $L - i + 1$. Now add $i - 1$ new hits at that moment. The first key has $L - 1$ hits and is allowed, and the second has $L$ and is refused. The two histories give different answers, so they need different stored states. An exact limiter therefore needs at least $\log_2 \binom{W}{L}$ bits for one key in the worst case.

I do not claim that the cost of a late hit is optimal. A balanced tree could lower it, but late hits are usually close to the newest one.

**Complexity:** Here $L$ is the limit, $u$ is the number of stored keys, and $d$ is the number of stored hits that are newer than a late one, so $d \le L$. A dictionary step on a short key counts as $O(1)$.

| Method | Time | Note |
|---|---|---|
| `hit`, on time | $O(1)$ amortized expected | Each entry is added once and removed once. |
| `hit`, late | $O(1 + d)$ amortized expected | The newer entries are moved and put back. |
| `allowed` | $O(1)$ amortized expected | One call after a long gap can remove up to $L$ entries. |
| `check_and_hit` | same as `hit` | |
| `remove_idle` | $O(u)$, plus the release of the removed entries | In the thread-safe class it holds one shard lock at a time. |

The space is at most $L$ timestamps for each stored key. The thread-safe class adds 16 locks.

**Variants:** All classes here use one call that decides and records.

| Class | Time per call | Space |
|---|---|---|
| `OneCallRateLimiter` | $O(1)$ amortized expected, $O(L)$ for a single call | up to $L$ timestamps per key |
| `SelfCleaningRateLimiter` | $O(1)$ amortized expected, but one call after a long gap can clear every stored entry | about twice the entries, and no stale keys |
| `LateRateLimiter` | $O(m + L)$ expected for $m$ stored entries | $m \le L \lceil (W + D) / W \rceil$ per key, where $D$ is `max_delay` |
| `ArrivalOrderRateLimiter` | same as `OneCallRateLimiter` | same as `OneCallRateLimiter` |
| `BurstRateLimiter`, `CalendarRateLimiter` | $O(1)$ expected | 2 numbers per key |
| `MultiRuleRateLimiter` | $O(k)$ amortized expected for $k$ rules | sum of the limits per key |

1. **One call with a retry time:** On a denial the key is full, and the next slot opens when its oldest entry expires. The wait is `oldest + W - t`. In an HTTP API this value goes into the `Retry-After` header of a 429 response. Clients should add random jitter, because otherwise many of them return at the same moment. The check at request times covers every other window too. Take any window $(s, s + W]$ and let $t$ be the last accepted request in it. All accepted requests in that window lie in $(t - W, t]$, and the check at $t$ kept that count at $L$ or below.
2. **No cleanup call:** One queue holds all acceptances of all keys in time order. Every call drops the expired front of that queue and removes the matching entry from its key. No stale key survives a call.
3. **Exact rules for late requests:** The base class judges a late call by everything that is stored. That is simple, but it can refuse a request that is far older than the stored hits.
   - `LateRateLimiter` keeps a sorted list per key. A window with more than $L$ requests exists exactly when some $L + 1$ neighbors in sorted order span less than $W$. The new timestamp changes only the groups that contain it, so the code checks at most $L + 1$ groups. Checking only the window that ends at the late timestamp is wrong. With limit 1 and window 10, accept a request at 12 and then judge one at 5. The window that ends at 5 is empty, but 5 and 12 share the window $(4, 14]$.
   - The delay limit makes cleanup safe. A future request has a timestamp of at least `latest - max_delay`. An entry at or before `latest - max_delay - window` is at least one window older than that, so it can never matter again. The bound on $m$ holds because the stored entries lie in a span of length $W + D$.
   - `ArrivalOrderRateLimiter` moves a late timestamp up to the latest one. The limit then holds for arrival times and not for the true timestamps.
4. **Set burst with a steady refill (token bucket):** The state is the credit and the time of the last update. Credit is stored in units of $1/\text{interval}$, so the refill is exact integer arithmetic. The bucket has its own rule. With limit 2 and window 10, the matching bucket has capacity 2 and interval 5, and requests at 0, 0 and 5 all pass.
5. **Fixed blocks (fixed window counter):** One block number and one count per key are enough. Follow-up 8 shows its weak point.
6. **Several rules at once:** Check every rule first and record the request only when all of them have room. If the code records while it checks, a request that fails the second rule still uses quota of the first. The wait is the largest wait over the rules, because time without traffic only frees slots.
7. **The limiter owns the clock:** The clock is read inside the lock. Otherwise two threads could read times 5 and 6 and enter in the order 6, 5. Pass a clock that never goes back, such as `time.monotonic_ns`.

Variants 4, 5 and 6 keep the state of idle keys. A production version also needs a cleanup pass.

**Follow-ups:**

1. **Cost:** A call takes constant amortized time, because each timestamp enters once and leaves once. One single call can be slow when it removes many old entries. The space is at most `max_requests` timestamps per active key.
2. **Removing old data:** There are three levels. Every call cleans the key that it touches. An empty key is deleted from the dictionary. A periodic task calls `remove_idle` for users who never return. The cleanup does not slow normal calls, because each entry is removed only once.
3. **Return after a long break:** The first call removes all old hits, and the key starts with its full quota. Unused quota does not add up over the break. If the periodic task already deleted the key, it is treated like a new one, and the answer is the same.
4. **Race conditions:** There are four, and the first needs no damaged data at all.
   - Two threads both see the last free slot, and both record. The count goes over the limit.
   - Two threads clean one deque. Both see an old entry, one removes it, and the other then reads or pops from an empty deque and gets `IndexError`.
   - One thread holds a deque while another thread deletes the empty key. The first thread appends to a deque that the dictionary no longer holds, so the hit is lost.
   - `remove_idle` loops over the dictionary while another thread adds a key. Python then raises `RuntimeError`.

   The global interpreter lock of standard CPython makes a single `append` safe, but it does not protect a method with several steps.
5. **Making it safe:** Put the whole method under a lock, so that cleanup, comparison and insert are one step. A lock around `allowed` and another one around `hit` is not enough, because another thread can run between the two calls. The caller needs `check_and_hit`.
6. **Locking choices:**

| Design | Good | Bad | When I use it |
|---|---|---|---|
| One global lock | It is simple and easy to prove correct. | All users wait for one lock. | Low traffic or a first version |
| One lock per key | Different users never wait for each other. | It needs a dictionary of locks, which needs its own lock and grows with the keys. Deleting a lock is risky, because a thread may still wait on it while a new lock for the same key is created. | Few long-lived keys |
| A fixed set of shard locks (my choice) | The number of locks is fixed, and no lock is ever deleted. | Two busy keys can share a shard. | Many users in one process |
| Read-write lock | Many readers can run together. | `allowed` also removes old hits, so it writes. It must first become a pure count. Writers can also wait long. Python's standard library has no such lock. | Mostly questions and few hits |
| No locks | Threads never block each other. | It needs an atomic compare-and-swap, which Python's standard library does not offer, and a list of times does not fit in one atomic value. | A fixed window counter in a language with atomics |

7. **Short waits:** Keep the locked part short. The code picks the shard before it takes the lock. Split the keys over shards. Clean one shard at a time in the background. If a small error is acceptable, a thread can also reserve a few slots at once and spend them without the lock. That trades accuracy for speed.
8. **Fixed or sliding window:** A fixed window stores one count per key and block, so it is cheaper. Its weak point is the edge of a block. Take a limit of 100 per minute. A user sends 100 requests in the last second of one minute and 100 in the first second of the next minute. All 200 pass, although they arrive within two seconds. The sliding window prevents this, and it pays with one stored timestamp per counted hit.
9. **Other structures:** A ring buffer is an array of `max_requests` slots with a head position. It never grows, and it is exact for this question, because older hits cannot change the answer. Its cost is that every active key reserves the full array. A sorted list handles late hits with a binary search. Pairs of `(timestamp, count)` save space when many hits share one second.
10. **A million hits over the limit:** With a plain deque, all of them are stored until they expire. With `maxlen=max_requests` the key never stores more than `max_requests` entries, and no answer changes.
11. **Several processes or machines:** A thread lock works inside one process only. If each of $k$ servers allows $L$, the key can get $kL$. Keep the state in a shared store such as Redis, split by key. The check and the record must run there as one atomic script. I did not run this one.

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

   The request id must be unique, because two requests in the same millisecond would otherwise count once. The script reads the store's clock, so the servers' clocks do not matter. `PEXPIRE` does the job of `remove_idle`. The price is one network call per request.
12. **The shared store is down:** For general abuse protection I would accept requests, because the limiter should not take the API down with it. A coarse limit in each server's memory serves as a backstop. I would deny when the limit protects something that must not be exceeded, such as a paid hard quota. This is a product decision, so I would ask.
13. **A timestamp far in the future:** That key loses its older hits for good. The future hit then counts until time passes it, so the key has one slot less for a long time. Other keys are safe, because each key is judged alone. Compare each timestamp with the server clock and reject those that are more than a small tolerance ahead. The best protection is to stamp requests on the server.
14. **Counting denied requests:** If they count, a client that retries in a tight loop stays blocked until it slows down. That punishes abuse, but it also locks out a client with a simple retry bug. `check_and_hit` does not count them. A caller that wants the strict rule can call `hit` for every request and use `allowed` for the decision.
15. **A limit per key that can change:** Look up the limit when the request arrives, through a map from key to plan and from plan to limit. The deque must then keep as many entries as the largest limit that the key may get. A longer window is harder, because entries that already expired under the old window are gone.
16. **Testing:** Pass time in as an argument, so no test sleeps to wait for a window. Test both sides of the window edge, equal timestamps, a late hit, a zero limit and the first hit after a long gap. Then compare random call lists with a brute force that keeps every hit. For threads, count the acceptances and require exactly the limit. My thread tests use a key whose hash pauses for a moment, so a missing lock fails the test.

**Pitfalls:**

- Using `<` where the window edge needs `<=` when old entries are removed. The hit at 2 would then still count at time 12 in Example 1.
- Creating the deque before the cleanup, which loses the first hit after a long gap.
- Using `defaultdict`, where a plain question about an unknown key creates an entry.
- Appending a late hit at the end of the deque.
- Making `allowed` record the request, or making `hit` refuse one. The source keeps them separate.
- Locking `allowed` and `hit` one by one and calling the pair safe.
- Deleting from a dictionary while a loop reads it. Collect the idle keys first.

**How to say it in the interview:**

1. "Before I code, I want to fix four things: `hit` only records, `allowed` counts past hits, the units are seconds, and a hit that is exactly one window old is gone."
2. "Each key gets a deque of hit times. Old ones are at the front, so I drop them and compare the size with the limit."
3. Run Example 1 before you go on. The source suggests 15 minutes for the deque version with the empty-key cleanup.
4. "An empty key must leave the dictionary. I clean first and look the deque up afterwards, because the cleanup can delete the key just before I store the hit."
5. "A late hit breaks the order of the deque, so I put it in its place. An on-time hit still costs constant time."
6. "Two calls, `allowed` and then `hit`, can never be safe with threads, because another thread can run between them. I add `check_and_hit` and run it under one lock."
7. "One lock is correct but slow. I split the keys over 16 shards with one lock each. Across machines, the same step becomes one script in a shared store."
