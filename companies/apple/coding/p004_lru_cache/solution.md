# Solution for p004: LRU cache with fewer writes and concurrent use

**Clarifying questions:**

- Does an update of an existing key count as a use? I assume yes.
- Can a stored value be -1? I assume no, because -1 means a miss.
- Is the cache used by one thread first? I assume yes, and I add threads in the follow-up.
- Does "write" in the follow-up mean a memory update or a write to durable storage? A plain in-memory cache writes nothing to disk on a hit, so I ask before I design.
- May I use the ordered dictionary of the language, or do you want the list by hand?

**Brute force:** Keep a list of pairs from oldest use to newest use. Each call scans the list for the key and moves the pair to the end. Every call costs $O(n)$ for $n$ stored pairs, and the space is $O(n)$. With 200,000 calls and 100,000 pairs, that is up to about $2 \times 10^{10}$ steps.

**Optimal approach:** The two needs are finding a key fast and changing its place in the order fast. A hash map solves the first need, and a doubly linked list solves the second.

1. The map takes a key to its list node.
2. The list keeps nodes from least recently used to most recently used.
3. A hit unlinks the node and links it again at the recent end.
4. A `put` of a new key into a full cache removes the node at the old end, and it deletes that key from the map.

The key insight is that the map hands us the node itself, so no search in the list is needed. A doubly linked node knows both neighbors, so unlinking it changes only a few links. One sentinel node closes the list into a ring, so the code has no special case for an empty list or for either end.

The invariant is that the list order equals the order of last use. A hit, an update and an insert each put their key at the recent end, and nothing else changes the order. The node at the old end is therefore the correct one to drop.

In Python, `OrderedDict` gives the same result with `move_to_end(key)` and `popitem(last=False)`. I offer it first and write the list by hand when asked.

**Why it is optimal:** Each call has to do at least a constant amount of work to read its key, so $O(1)$ average time cannot be improved by more than a constant factor. The cache must also be able to return any of its $C$ stored values later, so it has to keep $C$ values. The $O(C)$ space is therefore optimal up to a constant factor too.

**Complexity:** `get` and `put` take $O(1)$ time on average. The average comes from the hash map, whose worst case is $O(C)$ when many keys collide. The space is $O(C)$ for capacity $C$.

**Variants:**

| Class | Idea | Eviction order | Time per call |
|---|---|---|---|
| `ExactLowWriteCache` | buffer the hits and apply them in a batch | exact | $O(1)$ amortized |
| `IntervalLowWriteCache` | refresh a key at most once per gap | close to exact, with a bound | $O(1)$ |
| `RoughOrderCache` | CLOCK with one reference bit | approximate | `get` $O(1)$, `put` $O(1)$ amortized |
| `ThreadSafeLRUCache` | one mutex | exact | $O(1)$ plus waiting |
| `PartitionedCache` | one lock per shard | exact inside each shard only | $O(1)$ plus waiting |
| `OverlappingReadCache` | CLOCK under a reader-writer lock | approximate | as `RoughOrderCache`, plus waiting |

All times are averages over hashing.

- **Buffering stays exact because of one rule:** Every `put` applies the buffer before it touches the order. Within one batch only the last use of each key matters, so the code removes duplicates and applies the rest in time order.
- **The interval version has a provable bound:** The dropped key was last used at most `refresh_gap - 1` ticks after the true least recently used key. The proof is short. Let $r$ be the last refresh of a key and $a$ its last use, so $r \le a < r + g$ for gap $g$. The victim $v$ has the smallest $r$. For any other key $u$ we get $a_v < r_v + g \le r_u + g \le a_u + g$.
- **CLOCK eviction is amortized constant:** Each step that clears a bit is paid for by the earlier hit or update that set it. One single eviction can still scan all $C$ entries.

**Follow-ups:**

1. **How do you reduce the recency writes, and what do you give up?**
   - **Buffering:** Reads append to a buffer, and a batch applies them later. This cuts lock use and list movement. Each read still writes one record, and the order is exact only if the buffer is applied before each eviction. If the buffer may drop records under load, the order becomes approximate.
   - **Interval or sampling:** A key that was refreshed a moment ago does not need another refresh. A gap gives the bound above. Refreshing a random share of hits is simpler, but it gives only a statistical guarantee.
   - **CLOCK:** A hit sets one bit, and it skips even that write when the bit is already set. Eviction loses the order among used entries, because one bit only says "used since the last pass".
   - **Durable writes:** If recency lives in a database, I keep it in memory and flush the last access time in batches. A crash then loses some recency, and it loses no values.
   - **Measured example:** I ran a small simulation of my own with 200,000 reads over 10,000 keys, Zipf exponent 1.0, seed 1 and capacity 500. A miss was followed by a `put`. The numbers describe only that trace, so I would replay a real one before I choose.

   | Version | Hit ratio | Order changes caused by hits |
   |---|---|---|
   | Exact LRU | 58.61% | 117,215 |
   | Buffer of 64 hits | 58.61% | 110,203 |
   | Interval gap 100 | 58.58% | 63,841 |
   | Interval gap 250 | 58.49% | 45,649 |
   | CLOCK | 59.80% | 0 (it sets bits) |
   | 8 shards, exact inside each | 58.58% | not counted |

   The exact buffer saved little here, because frequent misses forced early flushes. It helps most when hits are far more common than inserts. CLOCK had a slightly higher hit ratio on this trace, so "approximate" does not have to mean "worse".

2. **How do you support many threads?**
   - **One mutex:** It covers the whole of `get` and `put`, including lookup, move and eviction. The overall order stays exact, but only one thread runs at a time. I start here, and I change it only if a profile shows waiting on the lock.
   - **One lock per shard:** The key picks a shard, and each shard is a small cache with its own lock and capacity. Threads on different shards do not wait for each other. The order is exact only inside a shard, so a full shard can drop a useful key while another shard has room. A single hot key still sends all its traffic to one lock.
   - **Reader-writer lock:** It does not help exact LRU, because a hit changes the list and so needs the write lock. Upgrading from read to write can deadlock when two readers both wait to upgrade. Releasing first and then locking again means the key may be gone, so the code must look it up again.
   - **Reader-writer lock with CLOCK:** This pair fits, because a hit only sets a bit. Two readers that set the same bit cannot harm each other. In C++ or Java the bit should be an atomic with relaxed ordering. The lock itself still has a shared counter, so very short reads may gain little.
   - **Python:** The global interpreter lock does not make a sequence of steps atomic. A thread can switch between the lookup and the insert, and then two nodes can exist for one key. In a normal build that lock also keeps Python code from running in parallel, so shards help mainly when a call blocks while it holds a lock.
   - **A production shape:** Combine the ideas. Use a concurrent map for lookups, a small lossy read buffer per thread group, and one thread at a time that applies the buffers to the order.

**Pitfalls:**

- Deleting the oldest node from the list but leaving its key in the map. The node must store its key for this reason.
- Evicting on an update of an existing key when the cache is full.
- Updating the value on `put` without refreshing its place in the order.
- Testing a stored value for truth. The value 0 is valid, so compare the lookup with `None`.
- Taking a lock only in `put`. A `get` changes the order in exact LRU.
- Locking the lookup and the insert separately, which lets two threads insert the same new key.
- Starting a new CLOCK entry with its bit set. This is a legal choice, but it gives a one-time key a full extra pass. My version starts with the bit clear.
- The source example is correct. The two pages differ only in whether the constructor adds a null.

**Round tips:**

- Practice until the base version takes less than 15 minutes, because behavioral questions can use up half of the round.
- Prepare a 30-second explanation of why both calls take constant time.
- Correct code did not guarantee the next round in one report. Use the project questions to connect your work to what the team builds and to its tools.

**How to say it in the interview:**

1. "I need fast lookup by key and fast reordering, so I will pair a hash map with a doubly linked list."
2. "The list runs from oldest use to newest use. A hit moves its node to the new end, and an insert into a full cache drops the node at the old end."
3. "Each call does one hash lookup and changes a few links, so it is constant time on average, and the space grows with the capacity."
4. I write the sentinel, the unlink helper and the link helper first, and then `get` and `put`. I trace the sample and test capacity 1, an update when full, and a miss.
5. "To cut recency writes, I can batch hits, refresh a key once per interval, or use CLOCK. Batching stays exact if I flush before eviction. The other two are approximate."
6. "For threads, I start with one mutex because it is correct and exact. If it becomes a bottleneck, I shard the locks and accept that the order is exact only inside each shard."
