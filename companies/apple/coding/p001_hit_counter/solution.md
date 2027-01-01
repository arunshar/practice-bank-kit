# Solution p001: Hit counter over the last five minutes

**Clarifying questions:**

- Is the range inclusive at [t - 299, t]? The examples say yes, because a hit at second 1 counts at 300 and not at 301.
- Do timestamps arrive in order across both methods? This decides whether old data can be thrown away.
- May many hits share a second, and how many? This decides whether one record per hit is acceptable.
- Would you accept a queue of timestamps, or do you want memory that does not depend on traffic? One candidate blamed a rejection on a queue-only answer, while another screen accepted either design. Ask before you code.
- Will several threads call the class? If so, the lock is part of the base design.

**Brute force:** Append every timestamp to a list, and scan the list on each query. A hit costs $O(1)$. A query costs $O(n)$ for $n$ hits so far, and memory is $O(n)$ and never shrinks. A queue that drops timestamps of age 300 or more is better, because each hit enters and leaves once. Its memory is still one entry per hit in the window. A burst of 100 million hits in five minutes needs about 800 MB at 8 bytes per timestamp.

**Optimal approach:** All hits in the same second expire together, so one count per second is enough. The window holds exactly 300 different seconds, so 300 slots are enough.

1. Keep two arrays of length 300. `seconds[i]` says which second slot `i` describes, and `counts[i]` holds its hits.
2. On `hit(t)`, use slot `t % 300`. If the slot already describes `t`, add one. Otherwise overwrite it with second `t` and count 1.
3. On `getHits(t)`, sum the counts of the slots whose second is at least `t - 299`.

The overwrite in step 2 is safe. Two different seconds that share a slot differ by at least 300, so the older one has already left every window that can still be asked about. The check in step 3 is needed because a quiet period leaves old slots in place.

**Why it is optimal:** The time per call does not depend on the number of hits, and no method can beat constant time by more than a constant factor. The memory is also necessary up to the size of each count. Suppose the last call was at second $T \ge 300$, and ask for `getHits(T)`, `getHits(T+1)`, up to `getHits(T+299)` with no new hits. Neighboring answers differ by the count of exactly one second, and the last answer is the count of second $T$. The stored state must therefore determine all 300 counts. If each count can be any value from 0 to $M$, there are $(M+1)^{300}$ different cases, so the state needs at least $300 \log_2(M+1)$ bits. The argument assumes that the number of calls is not capped below what it uses.

**Complexity:** Let $W = 300$ be the window length. The table compares the two builds.

| Build | hit | getHits | Memory |
|---|---|---|---|
| 300 slots (`HitCounter`) | $O(1)$ | $O(W)$, a fixed 300 steps | $O(W)$ |
| Deque of (second, count) with a running total (`HitCounterAlternative`) | amortized $O(1)$ | amortized $O(1)$ | $O(\min(W, \text{active seconds}))$ |

One call on the deque can evict up to $W$ groups, but each group is added once and removed once. The slots fit steady writes and rare reads. The deque fits frequent reads, a long window or sparse traffic.

**Variants:**

- **Command form:** `run_commands` checks the header, reads ASCII digits only, and sends each line to `HitCounter`.
- **Clock form:** `WallClockCounter` takes the clock as a constructor argument, so a test can move time by hand. It rounds the clock down to a second and uses the same 300 slots under a lock. The default is `time.monotonic`, because system time can jump when the machine corrects its clock.
- **Event system:** `EventWindow` must return the events themselves, so it stores one entry per event in a deque. One lock covers the clock read, the append, the eviction and the count. If a thread read the clock before it took the lock, it could append an old time behind a newer one. The old event would then hide behind the newer one and be counted after it expired.

**Follow-ups:**

1. **Hundreds of millions of calls:** The memory stays at 300 slots, so the lock becomes the limit. Split the counter into several shards. Each shard has its own lock and its own 300 slots, each thread writes to one shard, and a read adds the shards. `HighRateCounter` shows this with eight shards. In standard CPython the global interpreter lock still runs one thread at a time, so I would expect the speedup in Java, C++ or a free-threaded Python build. I have not measured it.
2. **No bookkeeping per hit:** Yes. Add to the count of the current second. A thread can also gather hits in a local count and add them in one batch every few milliseconds. Batching loses no hit in normal running, but a read misses the hits that still wait in a local batch, and a crash loses them.
3. **Cost in accuracy:** With whole-second timestamps, per-second counts are exact. With finer real times, the answer covers the current partial second plus 299 full seconds. It can miss hits with a true age between 299 and 300 seconds. In general the error is at most the number of hits in the one bucket that the window edge cuts. Smaller buckets reduce the error and use more memory. A shard read also takes the locks one after another, so it is not a snapshot of a single instant.
4. **Exact counts:** First ask what exact means. If time is counted in whole seconds, the buckets are already exact. If the window must be exact at finer times, store the exact times. Hits that share a time can share one count, but in the worst case that is one entry per hit. Under threads, a read that must match one instant has to take all shard locks together. Across machines, exact also means no lost or repeated events, so use a durable log with event ids and remove duplicates.
5. **Extreme scale:** Each server keeps its own per-second counts and sends (key, second, count) to an aggregator once per second. The aggregator is partitioned by key, and a very hot key is split into several sub-keys that a read adds up. Send the absolute count for each server and second, so that a retry overwrites the value and does not add it twice. Allow a few seconds for late data, and tell users that the number is slightly behind. If the real goal is to limit requests, a token bucket fits better. It stores a token amount and a last refill time per key. It decides whether to allow a request, and it does not report how many hits arrived.
6. **Map from timestamp to count:** It works and it is also one count per second. It needs a cleanup rule, or it keeps every active second forever. The 300 slots are the same idea with cleanup built in.

**Pitfalls:**

- Writing `>= t - 300` in the query counts 301 seconds. The right test is `> t - 300`, which equals `>= t - 299`.
- Adding to a slot without checking its second mixes hits that are 300 seconds apart.
- Summing all slots without checking their seconds returns stale hits after a quiet period.
- Evicting only in `getHits` lets the deque grow without bound when nobody reads.
- Using `thread_id % shards` can send every thread to one shard, because thread ids are often aligned addresses. The code deals out shards in turn.
- Calling the query $O(1)$ without explanation invites a challenge. Say that it is 300 steps, a constant that does not depend on traffic.

**How to say it in the interview:**

1. "I will confirm the edges first. A hit of age 299 counts and a hit of age 300 does not. Calls arrive in time order."
2. "The simple version is a queue of timestamps. Its memory grows with traffic, so a burst is a problem."
3. "All hits in one second expire together, so I keep one count per second. The window has 300 seconds, so 300 slots are enough."
4. "I index by t mod 300 and store the second beside the count. That tells me whether a slot is current or old." Then write the code.
5. "I will trace hits at 1, 2, 3 and 300, and then query at 300 and 301. I expect 4 and 3."
6. "A hit is constant time, a query is 300 steps, and memory is fixed. For threads I add a lock that covers the clock read too, and for heavy writes I split the counter into shards."

**Check of the source examples:** All four source examples agree with the inclusive range, and the tests run them on both builds.
