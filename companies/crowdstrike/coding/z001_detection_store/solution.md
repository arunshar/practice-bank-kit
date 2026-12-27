# z001 solution: Detection store that hands out records by risk score

**Clarifying questions:**

1. Does the highest or the lowest score come out first?
2. What happens when a `put` repeats a waiting ID: replace, reject or keep both?
3. In what order do equal scores come out?
4. What does `GetNext` return on an empty store?
5. Do several threads call the store?
6. How many records wait at once, and how often is one record replaced?

**Brute force:** Keep a list of waiting records. `put` removes any record with the same ID and appends the new one. `get_next` scans for the first highest score and removes it. Both operations cost $O(n)$ for $n$ waiting records.

**Optimal approach:** Use two structures.

- A hash map (a `dict`) goes from each ID to its current version number and record. It is the only source of truth.
- A heap (a priority queue) holds `(-score, version, id)`. Python has a min-heap, so the score is negated. The version number only grows, so it breaks ties in put order.

The key insight is that a replacement does not need to find the old heap entry. `put` writes the new version into the map and pushes a new entry. The old entry becomes outdated. `get_next` pops entries until one matches the version in the map. This is called lazy deletion.

Outdated entries could pile up when one record is replaced again and again. `put` rebuilds the heap when its size exceeds $2n + 8$. The heap therefore never holds more than $2p + 8$ entries, where $p$ is the largest $n$ so far.

**Why it is optimal:** Suppose the program may only compare scores. Putting $n$ distinct scores and then taking them all out sorts $n$ numbers. Comparison sorting needs $\Omega(n \log n)$ comparisons. So `put` and `get_next` cannot both cost less than order $\log n$ amortized in that model. The argument does not cover designs that use the integer values directly, such as buckets or radix structures.

**Complexity:**

- Let $n$ be the number of waiting records and $p$ the largest $n$ so far.
- `put`: $O(\log p)$ amortized. A rebuild costs time linear in the heap size, and it happens only after more than $n + 8$ outdated entries exist.
- `get_next`: $O(\log p)$ amortized, because each outdated entry is popped at most once. One call can pop many of them.
- Space: $O(p)$ entries. Python may keep the table size from the peak after records leave.
- Hashing and comparing an ID also costs time linear in its length, at most 100 characters.

**Variants:**

1. **Cancel by ID:** Delete the ID from the map. The heap entry becomes outdated on its own. `cancel` needs no rebuild, because only `put` grows the heap, so the $2p + 8$ bound still holds.
2. **Several threads:** Guard the whole store with one condition variable (a lock that threads can wait on). `put` notifies one waiting consumer. `get_next` waits until the count is above zero, and it checks again after every wake-up.

**Follow-ups:**

1. **Lowest score first:** Push `(score, version, id)` without the minus sign, and drop the minus sign in the rebuild too. In C++, flip the score comparison.
2. **Other repeated ID rules:** To reject, raise an error when the ID is already in the map. To keep both, key the map by version and drop the ID lookup. To keep the old place in a tie, reuse the old version number when the score is unchanged, and update only the record.
3. **Memory under replacement:** Rebuild from the map when outdated entries outnumber live ones. The alternative is an ordered map with exact removal, which the C++ version uses. An indexed heap that moves an entry in place also works, but it needs more code.
4. **Many producers and consumers:** One lock is the right first answer, because every `get_next` needs the single global maximum. If the lock becomes the bottleneck, split records into shards by ID hash. A consumer then has to compare the shard tops, or the product must accept an approximate order. A shutdown also needs a closed flag and `notify_all`, so that waiting consumers can leave.
5. **At most `k` records:** The store needs both ends of the order. Keep a second heap for the least urgent record, with the same version check, or use an ordered set. Decide which record loses a tie, and whether a new record may be dropped at once.
6. **C++:** `std::map` keyed by (score, version) holds the order, and `std::unordered_map` maps each ID to a map iterator. Iterators of `std::map` stay valid when other elements are erased. The `unique_ptr` states that the store gives up ownership of the record, and a null pointer means that the store is empty. See `detection_store.hpp`. A `std::priority_queue` with lazy deletion also works, but its `top` is a const reference, so it is awkward to move a `unique_ptr` out of it.
7. **Scores from 0 to 100:** Keep 101 ordered maps, one per score, each from ID to record. A second map from ID to score finds the old bucket. `put` removes the ID from its old bucket and adds it to the new one. `get_next` takes the oldest entry in the highest non-empty bucket. The number of scores is a constant, so each operation takes constant average time. In Python, use `OrderedDict`, because taking the oldest key of a plain `dict` can slow down after many deletions.
8. **Restarts:** Write each operation to a durable log before you confirm it, and replay the log at start. Compact the log with snapshots. Also ask what happens when a consumer takes a record and then crashes. A lease with an acknowledgment covers that case, and it means a record can be delivered twice.

**Pitfalls:**

- A heap entry without a version returns a replaced record, or returns one record twice.
- Comparing only the score in the stale check fails when a replacement keeps the same score.
- A heap of `(-score, id)` breaks ties by ID and ignores put order.
- Converting scores to floating point loses precision near $2^{64}$.
- Lazy deletion without a rebuild lets memory grow with the number of puts.
- `heapq` compares the next tuple field on a tie, so the record itself should not be in the tuple.
- A waiting consumer must check the condition again after it wakes.

**How to say it in the interview:**

1. "I will confirm four rules first: the direction, repeated IDs, ties and the empty case."
2. "A scan over a list is correct, but each operation is linear."
3. "I will keep a map from ID to the current record, and a heap ordered by score and put order."
4. "A replacement leaves an outdated heap entry, and I skip it on the way out by checking its version."
5. "I rebuild the heap when most of it is outdated, so memory follows the live records."
6. "Both operations are amortized logarithmic. I will test ties, replacement, the empty store and the largest score. Then we can talk about threads."
