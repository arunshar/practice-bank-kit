# Solution t003: Key-value store with rolling put and get QPS

**Clarifying questions:**

- Does a hit that is exactly `seconds` old count? The example says no, because the hit at 1 is dropped at 301 for a window of 300.
- What is "now" when `get_load` receives no time? The example uses the latest hit. A live store needs a clock, or an idle server reports old traffic forever.
- Is one fixed window enough, or can each call pass a different window? This decides the data structure.
- Do times arrive in order, and are they whole seconds?
- Does a get on a missing key count as load? Does delete count? I count the miss, and I leave delete out.
- Should the operations of the very first second count during startup? The stated formula drops them after one second.

**Brute force:** Append every timestamp to a list, and scan the list on each query. A hit costs $O(1)$. A query costs $O(n)$ for $n$ hits, and memory is $O(n)$ and never shrinks. At 5,000 hits per second, five minutes already hold 1.5 million timestamps. For one fixed window, a queue that drops old timestamps is a fair first answer, and a reported interviewer accepted it. Each hit enters and leaves once, but memory is still one entry per hit.

**Optimal approach:** All hits in one second expire together, so they can share one entry. The key insight is what to store in that entry. Store the number of hits recorded before that second, which is a running count.

1. Keep two parallel lists. `seconds[i]` is an active second, and `before[i]` is the number of hits recorded before it. Keep one number `total` for all hits.
2. On `hit(t)`, if `t` is a new second, append `t` and the current `total`. Then add one to `total`. A repeated second changes only `total`.
3. On `get_load(w)`, use binary search to find the first entry with a second greater than `now - w`. The answer is `total - before[i]`. It is 0 if there is no such entry.
4. When a new second arrives, move a head index past entries that are older than the largest allowed window. Cut the dead part once it fills half of the list.

The source example gives seconds `[1, 2, 3, 150, 301]`, before `[0, 1, 3, 4, 5]` and total 6. For `w = 300` the first second above 1 is 2, so the answer is $6 - 1 = 5$. For `w = 200` the first second above 101 is 150, so the answer is $6 - 4 = 2$.

The store holds one counter for puts and one for gets, each limited to 300 seconds. It reads the clock once per report. It computes the effective window and calls `get_qps(span, now)`, so the same span selects the requests and divides them.

**Why it is optimal:** A hit takes amortized constant time, which no method can beat by more than a constant factor. The memory is also justified. The answers `get_load(w)` and `get_load(w - 1)` differ by the count of exactly one second. The full set of answers therefore determines the count of every active second in the largest window, so an exact structure must hold that information. One entry per active second does this. I do not claim that $O(\log D)$ is the best query time. An array with one running count per second answers in $O(1)$, but it uses a slot for every second of the window, and it must fill the slots of a quiet gap.

**Complexity:** Let $D$ be the number of active seconds in the largest window and $W$ the window length. Then $D \le W$, and $D$ is at most the number of hits.

| Build | hit | query | Memory |
|---|---|---|---|
| `HitCounter`, any window | amortized $O(1)$ | $O(\log D)$ | $O(D)$ |
| `RecentHitCounter`, queue of (second, count) with a total | amortized $O(1)$ | amortized $O(1)$ | $O(D)$ |
| `RecentHitCounterAlternative`, $W$ slots with a total | $O(\min(g, W))$ after a gap of $g$ seconds, otherwise $O(1)$ | the same | $O(W)$ |

The head index makes the cleanup cheap. A cut moves at most as many entries as it removes, and each entry is removed once. One single hit can still take time in proportion to the whole list when the cut happens. The list holds fewer than $2D$ entries after each hit that opens a new second. During an idle period it keeps what it had.

**Variants:**

- **Bare hit counter:** Only one window exists, so a running total answers the query without a search. The queue version removes groups with a second of at most `t - 300`. The slot version keeps 300 counts and a total. When time moves forward, it clears the slot of each second that passed and subtracts its count from the total. If the gap is at least 300 seconds, it resets everything. Two commenters in the source discussed the value of such a build. One said that it is faster only when the query covers the whole window. The other said that its gain is one cleanup per second. Both points fit this version, because a shorter window would need a new count over the slots.
- **Average latency:** Keep a sum of durations next to each count, and evict both together. The average is sum divided by count. Durations are whole nanoseconds, because adding and subtracting floats for hours leaves a rounding error. The average hides slow calls, so a real service would also keep a small histogram per second and report p99.

**Follow-ups:**

1. **Thousands of `get_load()` calls per second:** With a fixed window, keep a running total. A read then does eviction work only when the second changes, so almost every read is $O(1)$. With free windows, the binary search takes about 30 steps even for a billion entries. If the same few windows repeat, keep one running total for each of them. An answer may also be cached for the current second if a slightly old number is acceptable, because a new hit in that second changes it.
2. **Five minutes and one week together:** `HitCounter(604_800)` serves both, because a week has 604,800 seconds. Pass that limit, because the default of 1,000,000,000 seconds keeps every active second for more than 31 years. The limit allows at most 604,800 live entries, and expired entries that wait for the next cut can almost double that number. The live entries take about 10 MB with two 8-byte numbers per entry in a compact array. Python lists of integers need several times more. For longer windows or many counters, use tiers. Keep one-second buckets for the last five minutes, one-minute buckets for the last day, and one-hour buckets beyond that. A long window is then exact except for the one coarse bucket that its old edge cuts. The error is at most the hits in that bucket.
3. **Many threads:** Start with one lock around each method, because the update touches several fields. If that lock becomes the limit, split the counter into shards. Each thread writes to one shard with its own lock, and a read adds up the shards. `ConcurrentHitCounter` shows this with eight shards. The lock must cover the clock read too, or a thread can add an old second after a newer one. A read takes the shard locks one after another, so it is not a snapshot of one instant. In standard CPython the global interpreter lock limits the gain, and I have not measured it. The store also needs a lock around its dictionary and its start time.
4. **100 servers:** Each server counts its own hits per second and sends (server, second, count) to an aggregator about once per second. Send the full count of the second and not an increment, so a retry overwrites the value and does not add it twice. The aggregator adds the servers up for each second. Server clocks differ, so keep them synchronized and wait a few seconds before you call a second final. Do not average the QPS of the servers. Add the counts and then divide once, because the servers can have different start times.
5. **Huge window and tiny traffic:** Store only the active seconds, as `HitCounter` does. Ten hits in a year cost at most ten entries. An array with one slot per second would need a billion slots for the largest window. The opposite case is a huge window that is full. A billion active seconds need about 16 GB even in compact form, so move to coarser buckets and accept a bounded error.
6. **Very many hits per second:** A plain queue of timestamps grows with traffic. One entry per second fixes this, because a million hits in one second change one number. Threads can also gather hits locally and add them in one batch. A crash then loses the batch that was not added yet.
7. **Edge cases of the cost:** A burst after a quiet period makes one call evict up to $W$ groups, although the average stays constant. If a write must be fast every time, remove at most two old groups per write and let the next read remove the rest. The slot version does not solve this, because a write after a gap of $g$ seconds clears $\min(g, W)$ slots. Eviction must also run on writes, or a counter that nobody reads grows without limit.

**The startup formula, and what to say about it:** With the window (now - span, now], the formula has a side effect. At the start second $s$ the span is 1, and it covers second $s$. At $s + 1$ the span is still 1, and it covers only second $s + 1$. For the rest of the startup phase the span reaches back to just after $s$, so the first second never counts again. Four puts at time 0 report 4 QPS at time 0 and 0 QPS at time 1. The code and the tests follow the formula as reported. I would tell the interviewer that `min(now - start + 1, 300)` covers every second since the start, and that it can never be 0. The two versions agree from second $s + 300$ on.

**Pitfalls:**

- Always dividing by 300 understates the load of a store that has just started.
- Dropping the lower limit of 1 divides by zero when a report comes in the same second as the first operation.
- Counting over 300 seconds and dividing by a shorter span mixes two windows. Use one span for both.
- Ageing requests out only when a new request arrives leaves an idle server with a high QPS.
- Searching with the wrong side at the edge counts a hit that is exactly `seconds` old. Use `bisect_right` on `now - seconds`.
- Calling `time.time()` inside the counter makes tests slow and unstable. Pass the time in or pass a clock.
- Using system time lets the clock jump. The default here is a monotonic clock.
- Naming a report method `get_qps` next to `get` can confuse a reader. Say clearly that it is the QPS of gets.

**How to say it in the interview:**

1. "I will confirm the edges first. A hit exactly 300 seconds old does not count, and times arrive in order. I will pass the time in so that I can test."
2. "A queue of timestamps works, and its memory grows with traffic. Hits in one second expire together, so I keep one entry per active second."
3. "You want windows from one second to weeks, so I store a running count per entry. A binary search finds the window start, and one subtraction gives the load." Then write the code.
4. "I will trace hits at 1, 2, 2, 3, 150 and 301. I expect 5 for 300 seconds and 2 for 200 seconds."
5. "The store has one counter for puts and one for gets, and they share a start time. The effective window picks the requests and divides them. I will test times 0, 1 and 600, and I want to ask about the first second."
6. "A hit is amortized constant time, a query is logarithmic in the active seconds, and memory follows the active seconds. For threads I add a lock and then shards, and for many servers I add counts per second."

**Check of the source example:** The code returns 5, 2 and 5/300, as the source says. One comment in the source example describes the window as "from time 1 to 301", which could suggest that time 1 counts. Its stated answer of 5 shows that the old edge is excluded.
