# u111: solution

**Clarifying questions:**

- Is the range inclusive at [t - 299, t]? The first example says yes, because a hit at second 1 counts at 300 and not at 301.
- Do timestamps arrive in order across both methods? This decides whether old data can be thrown away.
- May many hits share a second, and how many? This decides whether one record per hit is acceptable.
- Should memory stay bounded when traffic grows? The stated limit of 300 calls is so small that a plain list would pass, so I ask which scale you have in mind.
- Will several threads call the class? If so, the lock is part of the base design.

**Brute force:** Append every timestamp to a list, and scan the list on each query. A hit costs amortized $O(1)$. A query costs $O(n)$ for $n$ hits so far, and memory is $O(n)$ and never shrinks. A queue that drops timestamps of age 300 or more is better, because each hit enters and leaves at most once. Its memory is still one entry per hit in the window. A burst of 100 million hits in five minutes needs about 800 MB at 8 bytes per timestamp.

**Optimal approach:** All hits in the same second expire together, so one count per second is enough. The window holds exactly 300 different seconds, so 300 slots are enough.

1. Keep two arrays of length 300. `seconds[i]` says which second slot `i` describes, and `counts[i]` holds its hits.
2. On `hit(t)`, use slot `t % 300`. If the slot already describes `t`, add one. Otherwise overwrite it with second `t` and count 1.
3. On `getHits(t)`, sum the counts of the slots whose second is at least `t - 299`.

The overwrite in step 2 is safe. Two different seconds that share a slot differ by at least 300, so the older one has already left every window that can still be asked about. The check in step 3 is needed because a quiet period leaves old slots in place.

Here is the trace of example 1:

| Call | Slot used | What happens | Result |
|---|---|---|---|
| hit(1), hit(2), hit(3) | 1, 2, 3 | Each slot gets count 1. | none |
| getHits(4) | all | Every stored second is at least -295. | 3 |
| hit(300) | 0 | Slot 0 now describes second 300. | none |
| getHits(300) | all | Every stored second is at least 1. | 4 |
| getHits(301) | all | Second 1 is below 2, so it is skipped. | 3 |

**The second build:** `HitCounterAlternative` keeps a deque of (second, count) pairs in time order and one running total. Every call first removes the pairs whose second is at most `t - 300` and subtracts their counts. A hit then adds one to the last pair, or appends a new pair. A query returns the total.

**Why it is optimal:** The time per call does not depend on the number of hits, and each call needs at least constant work. The memory is also necessary up to the size of each count. Suppose the last call was at second $T \ge 300$, and ask for `getHits(T)`, `getHits(T+1)`, up to `getHits(T+299)` with no new hits. Neighboring answers differ by the count of exactly one second, and the last answer is the count of second $T$. The stored state must therefore determine all 300 counts. If each count can be any value from 0 to $M$, there are $(M+1)^{300}$ different cases, so the state needs at least $300 \log_2(M+1)$ bits. This argument needs more calls than the 300 that the source allows, so it applies to the design question and not to the stated limits.

**Complexity:** Let $W = 300$ be the window length. The constructor of `HitCounter` also takes $O(W)$ time.

| Build | hit | getHits | Memory |
|---|---|---|---|
| 300 slots (`HitCounter`) | $O(1)$ | $O(W)$, a fixed 300 steps | $O(W)$ |
| Deque of (second, count) with a running total (`HitCounterAlternative`) | amortized $O(1)$ | amortized $O(1)$ | $O(\min(W, \text{active seconds}))$ |

One call on the deque can remove up to $W$ pairs, but each pair is added once and removed at most once. The slots fit steady writes and rare reads. The deque fits frequent reads, a long window or sparse traffic.

**Variants:**

- **The counter reads a clock:** `WallClockCounter` takes the clock as a constructor argument, so a test can move time by hand. It rounds the clock down to a second and uses the same 300 slots under a lock. The clock is read while the lock is held. Otherwise a thread could read second 5, wait, and write behind a later second.
- **A very high hit rate:** `HighRateCounter` splits the counter into eight shards. Each shard has its own lock and its own 300 slots. Each thread writes to one shard, and a read adds up the shards.

**Follow-ups:**

1. **A very high hit rate:** Counts per second keep the number of slots at 300, whatever the rate is. Only the size of each count grows. The lock then becomes the limit, and the shards of `HighRateCounter` reduce the waiting. In standard CPython the global interpreter lock still runs one thread at a time, so I would expect the speedup in Java, C++ or a free-threaded Python build. I have not measured it.
2. **No bookkeeping per hit:** A thread can gather hits in a local count and add them in one batch every few milliseconds. With whole-second counts this loses nothing in normal running, as long as each batch is added to the second in which its hits happened. A read can miss the batches that were not added yet, and a crash loses them. A read of several shards also takes the locks one after another, so it is not a snapshot of a single instant.
3. **Finer time:** With whole-second timestamps, counts per second are exact. With finer times, the answer covers the current partial second plus 299 full seconds. It can miss hits with a true age between 299 and 300 seconds. Smaller buckets reduce the error and use more memory. For an exact count, store the exact times. Hits with the same time can share one count, but the worst case is one entry per hit.
4. **Beyond one machine:** Each server keeps its own counts per second and sends (key, second, count) to an aggregator once per second. The aggregator is partitioned by key. Send the absolute count for each server and second, so that a retry overwrites the value and does not add it twice. Allow a few seconds for late data, and tell users that the number is slightly behind. If the real goal is to limit requests, entry u010 covers that problem.
5. **Map from timestamp to count:** It works, and it is also one count per second. It needs a cleanup rule, or it keeps every active second forever. The 300 slots are the same idea with cleanup built in.
6. **Late timestamps:** Agree on the largest delay $D$ in seconds, and keep $300 + D$ slots. A late hit may then add to an older slot, and a hit that is later than $D$ is dropped and counted in a metric. The order check must compare with the newest second minus $D$. The deque build fits less well, because a late hit would have to go into the middle.

**Pitfalls:**

- Writing `>= t - 300` in the query counts 301 seconds. The right test is `> t - 300`, which equals `>= t - 299`.
- Adding to a slot without checking its second mixes hits that are 300 seconds apart.
- Summing all slots without checking their seconds returns stale hits after a quiet period.
- Removing old pairs only in `getHits` lets the deque grow without bound when nobody reads.
- Using `thread_id % shards` can send every thread to one shard, because thread ids are often aligned addresses. The code deals out shards in turn.
- Calling the slot query $O(1)$ without explanation invites a challenge. Say that it is 300 steps, a constant that does not depend on traffic.

**How to say it in the interview:**

1. "I will confirm the edges first. A hit of age 299 counts and a hit of age 300 does not. Calls arrive in time order, and equal timestamps are allowed."
2. "The simple version is a queue of timestamps. Its memory grows with traffic, so a burst is a problem."
3. "All hits in one second expire together, so I keep one count per second. The window has 300 seconds, so 300 slots are enough."
4. "I index by t mod 300 and store the second beside the count. That tells me whether a slot is current or old." Then write the code.
5. "I will trace hits at 1, 2, 3 and 300, and then query at 300 and 301. I expect 4 and 3."
6. "A hit is constant time, a query is 300 steps, and memory is fixed. The second way is a deque of (second, count) with a running total, which makes the query amortized constant."
