# l032: Cache that evicts the lowest rank. Solution

The source gives a baseline of a hash map plus a min-heap on the rank with lazy deletion. It also sketches a tree map of linked lists for the tie-breaker, and it says how to answer the changing-rank question. The code, the proofs and the other follow-ups are this bank's own work.

**Clarifying questions:**

- Can a value's rank change while it sits in the cache? If so, why, and does someone tell the cache? This is the most important question in the round.
- When the cache is full, can the new entry be the one that leaves? This bank says no in the base problem.
- What happens when ranks tie? Does a `get` count as seeing the key?
- What should a `put` on a stored key do to the rank, and can it cause an eviction?
- Is an average bound enough for eviction, or must each call meet it?
- Is `rank()` cheap to call? If it is slow, the cache should store the number.

**Brute force:** Keep a hash map from key to value. When a new key meets a full cache, call `rank()` on every value and remove the smallest. A `get` costs $O(1)$, such a `put` costs $O(n)$ for $n$ stored entries, and memory is $O(n)$. `LiveRankCache` is this method. It is the right answer when ranks change silently.

**Optimal approach:** Keep a hash map for lookups and a min-heap ordered by rank for evictions. The heap gives the smallest rank quickly, and the map gives the value quickly. This is `RankCache`.

The difficulty is that a plain heap cannot find or remove an entry in its middle. A replacement changes the rank, and in the first follow-up a `get` changes the last-seen time. The key insight is that the heap may hold outdated records, as long as the code can recognize them when they reach the top. This is called lazy deletion.

1. Each heap record is `(rank, seen, serial, key)`. The map entry remembers the serial of its one valid record.
2. A new key that meets a full cache evicts first and is inserted afterwards.
3. A replacement with a new rank pushes a new record and stores its serial. The old record is now stale. The eviction loop throws it away when it reaches the top.
4. A `get` in `RecencyRankCache` only updates `seen` in the map entry. The heap record then shows a time that is too old. When that record reaches the top, the loop writes the correct time and lets it sink.
5. When the heap holds more than twice as many records as the map has entries, the code rebuilds it from the map. This keeps memory proportional to the number of entries.

**Why it is correct:** Every entry has one valid record, with the right rank and a time that is never too new. So each record is at or before the entry's true place in the order. When the top record is exact, it is at or before every other record, and so it is at or before every other entry's true place. It is therefore the correct victim.

**Why it is optimal:** Suppose that ranks can only be compared with each other. Fill a cache of capacity $n$ with $n$ distinct ranks, and then insert $n$ values that rank above all of them. The old entries leave in ascending order, so these $2n$ calls reveal the sorted order of $n$ numbers. A comparison method needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons for that in the worst case. So the calls need $\Omega(\log n)$ comparisons each on average, and the heap matches that bound. The bound does not hold for ranks from a small integer range, where one bucket per rank avoids comparisons.

**Complexity:** Here $n$ is the number of stored entries and $d \le n$ is the number of distinct ranks. All figures assume expected constant time for hash tables.

| Operation | `RankCache` family | `StrictRankCache` |
|---|---|---|
| `get` | $O(1)$, and `RecencyRankCache` may pay $O(\log n)$ later | $O(1)$ |
| `put` | $O(\log n)$ amortized | $O(\log d)$ in every call |
| `refresh` | $O(\log n)$ amortized | not offered |
| Memory | $O(n)$ | $O(n)$ |

The source asks for eviction at worst $O(\log N)$. The lazy heap meets this only on average. Each stale record was pushed by one earlier call, and each time correction is paid for by an earlier `get` or `put` of that key. A rebuild costs $O(n)$ and needs about $n$ pushes before it can happen again. A single eviction can still be slow. If all ranks are equal and every entry was read since its last record, one eviction corrects all $n$ records and costs $O(n \log n)$. Say this yourself before the interviewer finds it.

**Variants:**

- **The new entry competes** (`CompetingRankCache`): Insert first, and then evict if the cache is too large. The new entry can then be the victim. This protects valuable entries from a worthless newcomer. It is a poor fit for a caller that reads a value right after storing it.

**Follow-ups:**

1. **Stable ties:** Order by the pair (rank, last seen). Use a counter that grows with each call, because two clock readings can be equal and a system clock can move backwards. In the lazy heap, `get` only updates the entry's time, and the heap record is corrected later.
2. **Ranks that change over time:** Push back first, because this is a design question. The cache orders its entries by a number that it does not control. A value can drop to the smallest rank without the cache knowing, and then the heap names the wrong victim. Checking the top record against a fresh `rank()` catches a rank that rose, and it never catches a rank that fell further down. Ask why the rank is mutable and who changes it. Then offer two workarounds. The first one reads the rank once at each `put` and keeps that snapshot, which `RankCache` already does. The second one updates the heap when a change is reported, which is follow-up 4. The source says that naming the problem is what the interviewer wants here, more than code. It reports that one interviewer told the candidate that nobody before had questioned the changing rank.
3. **A limit for every call** (`StrictRankCache`): Keep one bucket of keys per distinct rank. Each bucket is a linked list in last-seen order, and a `get` moves its key to the end in $O(1)$. A min-heap of the distinct ranks finds the lowest bucket. A bucket can empty in the middle of the order, so the heap stores the position of each rank and can remove any of them in $O(\log d)$. An eviction takes the first key of the lowest bucket. In Java the source's `TreeMap` of lists does the same job, and `LinkedHashSet` works as the list. Python's standard library has no balanced tree.
4. **Changes with a notice** (`RefreshableRankCache`): `refresh` reads the rank again and pushes a new record when it differs. Lower and higher ranks both work, because the old record becomes stale either way. The serial matters here. If a rank goes from 1 to 7 and back to 1, an old record has the same rank and time as the new one, and only the serial tells them apart. The bucket design is harder to use here. `refresh` does not count as seeing the key, so the key would have to enter the middle of its new list.
5. **Changes without a notice** (`LiveRankCache`): Each eviction must read every rank. Suppose an eviction skips one stored value. That value's rank may have just fallen below all the others, and the cache would then remove the wrong entry. So $n$ calls to `rank()` are needed under this rule. Practical ways out are to demand a notice, to make cached values immutable, or to accept an approximate victim. For the last one, sample a few entries and evict the lowest of the sample.
6. **Concurrency:** One lock must cover the map, the heap and the counter in each call, because an eviction changes both structures. A lock for many readers does not help directly, since `get` writes the last-seen time. To reduce waiting, split the keys over several caches, each with its own lock. The evicted entry is then the lowest in its part and may not be the lowest overall. Call `rank()` before taking the lock, because it is foreign code that may be slow or may call the cache again.
7. **Known policies:** With equal ranks, `RecencyRankCache` is exactly an LRU cache, and a test checks this. An LFU cache uses the use count as the rank, so each `get` must raise the count and refresh the rank. A new key starts with count 1 and must be stored, which the evict-first rule already does. A dedicated LFU cache does each step in $O(1)$, because its counts only grow by one. The source notes that the map of ranked lists also serves Max Stack and LFU Cache.

**Pitfalls:**

- **Evicting after the insert by accident:** The new entry then competes and may vanish at once.
- **Forgetting the old record:** After a replacement, an old low record would evict the key even though its new rank is high.
- **Comparing keys or values:** If two records tie on rank and time, Python compares the next field and may raise `TypeError`. The unique serial comes before the key and prevents this.
- **Memory growth:** Stale records with high ranks never reach the top, so repeated replacement leaks memory without the rebuild.
- **Eviction on replacement:** A `put` on a stored key adds no entry, so it must not evict.
- **Empty buckets:** In `StrictRankCache`, an empty bucket left behind would be named as the lowest and has no key to evict.
- **NaN ranks:** Every order comparison with NaN is false, which silently breaks the heap order. The code rejects NaN.
- **Half-finished changes:** `rank()` can raise an error, so the code reads it before it changes anything.
- **Capacity zero:** There is nothing to evict, so `put` must not try.

**How to say it in the interview:**

1. "I will first ask whether ranks can change, whether a new entry can be evicted, and how ties are broken."
2. "The simple version is a map with a full scan when the cache is full. That makes such a put linear."
3. "I will add a min-heap on rank. The map answers lookups and the heap names the victim."
4. "A replacement leaves an outdated record in the heap. I give each record a serial number and skip outdated ones at the top. I rebuild the heap when it is more than twice the size of the map. These costs are amortized."
5. "For the tie-breaker, or for a limit on every call, I keep one linked list per rank in last-seen order and track the lowest rank."
6. "If the rank can change on its own, I question the design first. Then I offer a snapshot at insertion or an update on each reported change."
