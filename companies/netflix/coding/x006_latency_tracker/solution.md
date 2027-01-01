# x006: Solution

**Clarifying questions:**

- What is `now`? It could be the largest timestamp seen or a wall clock. I default to the largest timestamp and accept a clock.
- What is the largest window that anyone will ask for? Without that limit no sample can ever be dropped safely.
- Can timestamps arrive out of order, and how late can they be?
- Must the answer be exact, or is a 1% error fine?
- Are there more reads or more writes? A metrics object usually has many writes and few reads.
- What should an empty window return?

**Brute force:** Keep every sample in one list behind one lock. A query holds the lock, filters by time, sorts and indexes. With $M$ samples ever recorded and $W$ in the window, a query costs $O(M + W \log W)$, and all of it blocks the writers. Memory grows without limit.

**Optimal approach:** The key insight is that only the copy of the window needs the lock. The slow selection can run on private data.

1. Keep the samples sorted by timestamp in two parallel lists. An in-order sample goes at the end. A late sample is placed by binary search.
2. On each write, update `now` and move a head index past every sample older than `now - retention`. Cut the dead prefix when it is more than half of the list, so the cost per sample stays constant on average.
3. On a query, take the lock, find the window start by binary search, copy that slice, and release the lock.
4. Outside the lock, run quickselect for position $\lceil 0.99 W \rceil$. Quickselect splits the values around a random pivot and keeps only the side that holds the position.

Each call takes effect at one moment while it holds the lock. A query therefore sees all the writes that finished before it, and it never sees half of a write.

**Why it is optimal:** This design stores raw samples and does no ordering by latency at write time. For such a design, a query must look at every sample in the window. If it skipped one, that sample could be moved from below the answer to above it, and in general that changes the value at the required position. So a query needs $\Omega(W)$ work, and quickselect meets this in expectation. A write needs at least constant work, and an in-order write costs that plus one binary search.

The claim covers this design only. If the window size is fixed in advance, a balanced tree that is ordered by latency and stores subtree sizes gives amortized $O(\log W)$ for both methods. Its writes then do more work under the lock.

**Complexity:** Let $n$ be the retained samples, $W$ the samples in the window, and $d$ the retained samples that are newer than a late arrival.

| Operation | Time | Time under the lock |
|---|---|---|
| Write | $O(\log n + d)$, plus amortized $O(1)$ eviction | the same |
| Query | $O(\log n + W)$ expected | $O(\log n + W)$ for a plain slice copy |

Space is $O(n)$, plus $O(W)$ for each running query. One write can evict many samples at once, so constant eviction is an average and not a worst case. When a clock is given, a query evicts old samples too, so a single query can also take $O(n)$ time under the lock.

I timed quickselect against `sorted` once on an Apple M4 Pro with Python 3.14.6 and random floats. Sorting won at 1,000 values (0.028 ms against 0.046 ms). Quickselect won at 100,000 values (2.6 ms against 8.8 ms). In an interview, `sorted(values)[rank - 1]` is a fine first version.

**Variants:**

1. **Other percentiles:** Only the position changes. Compute it with exact fractions. In floats, `0.55 * 100` is slightly above 55, so `ceil` gives 56. The product `0.99 * N` gave the right ceiling for every $N$ below two million when I checked, but `99.9 / 100 * 1000` did not.
2. **Mostly writes:** `WriteHeavyLatencyTracker` splits the samples into stripes, and each stripe has its own lock. A new thread gets the next stripe in turn, so no two writers share a lock as long as no more threads than stripes have ever written. When threads come and go, two live threads can land on one stripe, which costs waiting time but stays correct. A query takes all the locks in index order, computes the global `now`, copies each slice and releases them. The fixed order prevents deadlock, and holding all the locks gives a true snapshot. A quiet stripe can hold stale samples until the next query, but they fall outside every legal window. In standard CPython the global interpreter lock still lets only one thread run Python code at a time, so the gain appears in Java, C++ or a free-threaded Python build.
3. **Fixed memory:** `ApproxLatencyTracker` keeps counts and drops the samples. It has one small histogram for each time bucket. Bin $i$ holds the latencies in $(\gamma^{i-1}, \gamma^i]$ with $\gamma = (1 + \alpha) / (1 - \alpha)$. The reported point $2\gamma^i / (\gamma + 1)$ is within relative error $\alpha$ of everything in the bin. This is the bin rule of DDSketch. Let $B$ be the largest number of time buckets held at once, which is at most about the retention divided by the bucket width. A write is $O(1)$ while the oldest allowed bucket stays the same. When that bucket moves forward, the write scans all the held buckets to find the old ones, so that write costs $O(B)$. A query adds up the counts and walks the bins. For $\alpha = 0.01$ and the allowed range of $10^{-9}$ to $10^{12}$, there are about 2,400 possible bins per time bucket.

**Follow-ups:**

1. **Reads or writes:** The base version favors writes, because a write does little work and a query does the selection. For a load that is mostly reads, agree on a few fixed windows and keep each one ordered by latency at write time. Another option is a background thread that computes the P99 every second and publishes it through one atomic reference. Readers then never block, and the answer can be about one second old.
2. **ReadWriteLock or ReentrantLock:** I start with a `ReentrantLock`. Writes are frequent here, and the locked part of a query is a short copy. A `ReadWriteLock` lets readers share the lock, but it has more bookkeeping, and writers still need exclusive access. It pays off when queries are frequent and copy large windows. A query under the read lock must not evict, because eviction changes shared state. It can skip old samples and leave the removal to writers. I would measure both under the real mix before choosing.
3. **Out-of-order and future timestamps:** A slightly late sample costs a small shift near the end of the list. A sample older than the retention is ignored. A timestamp far in the future is worse when `now` is the largest timestamp, because it pushes every real sample out of the window. I would use a trusted clock for `now` and reject samples that are too far ahead of it, and I would count the rejections.
4. **One million samples per second:** A 60-second window would hold 60 million raw samples, so exact storage is the wrong choice. I use the histogram version with one-second buckets, and each thread writes to its own histogram. A query merges them. Memory then depends on the number of threads, buckets and bins.
5. **P99 of a fleet:** Percentiles cannot be averaged. Suppose server A has 99 requests at 1 ms and server B has one request at 1000 ms. The average of the two P99 values is 500.5 ms, but the P99 of all 100 requests is 1 ms. Each server sends its histogram counts instead. Counts with the same bins add exactly, so the merged answer keeps the same error bound.
6. **Testing thread safety:** I check facts that hold under every schedule. After all writers join, the answers must equal a brute force over all the samples. A thread must see its own write, and `now` must never move back. The tests start all threads at a barrier and set a very short switch interval so that races are likely. When I replaced a lock with a dummy in a copy, these tests failed in each of three runs. Passing tests still do not prove safety, so I also state which lock guards which field.

**Pitfalls:**

- Sorting while holding the lock blocks every writer for the whole query.
- Using position $\lfloor 0.99 N \rfloor$, or forgetting that positions start at 1, gives a wrong answer for most sizes.
- Evicting by the window size of the current query destroys samples that a later, larger window needs. Evict by the retention.
- Evicting with `<=` drops the sample that sits exactly on the edge.
- Accepting NaN as a latency breaks every comparison in the selection. A huge Python int such as `10**400` makes `math.isfinite` raise `OverflowError`, so the check must catch that too.
- A `ConcurrentLinkedQueue` or similar container does not make the class safe by itself. Reading `now`, evicting and copying must act as one step.
- Calling the tracker again from inside `clock` would deadlock, because the clock runs while the lock is held.

**How to say it in the interview:**

1. "First I want to fix what `now` means, the largest window you will ask for, and the value for an empty window."
2. "The simple version sorts under a lock. It is correct, but a query blocks every writer, and memory never shrinks."
3. "I keep the samples in time order. A write appends and drops what is older than the retention."
4. "A query copies its slice under the lock, and it selects the P99 outside the lock. The locked part is one binary search and one copy."
5. "Let me test the edges: an empty window, one sample, 100 against 101 samples, a sample exactly on the boundary, and threads that read and write together."
6. "If writes dominate, I split the lock into stripes. If the traffic is very high, I keep histogram counts per second and accept a 1% error."
