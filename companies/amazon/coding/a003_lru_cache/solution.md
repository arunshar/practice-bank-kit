# a003: solution

**Clarifying questions:**

- Does a `get` count as a use? The source says yes.
- Does a `put` on an existing key count as a use? I assume yes, and the cache must not evict anything in that case.
- What does a missing key return, and can `-1` also be a stored value?
- Can the capacity be zero? I reject it.
- May I use a library class that keeps order, or do you want the pointers by hand?
- Will several threads call the cache, and do entries expire?

**Brute force:** Keep a list of (key, value) pairs in order of use. Each call scans the list for the key and moves the pair to the front, so each call costs $O(C)$ for capacity $C$. A dictionary with a "last used" counter makes `get` fast, but an eviction still scans all $C$ counters for the smallest one.

**Optimal approach:** The cache has two jobs, and each job needs its own structure.

- A hash map finds the entry for a key.
- A doubly linked list keeps the entries in order of use. The front is the most recent entry, and the back is the next one to evict.

The key insight is that the map stores a pointer to the list node, and the node stores its key. The map takes us straight to the middle of the list, so no scan is needed. The key inside the node takes us back from the evicted node to its map entry.

The list must be doubly linked. Removing a node changes the `next` pointer of its left neighbor, and only a `prev` pointer reaches that neighbor in one step. Two sentinel nodes stand at the ends, so every real node has two neighbors and the code needs no `None` checks.

Three facts hold after every call:

1. Each stored key has exactly one node, and that node is in the list exactly once.
2. The list runs from the most recent use to the oldest use.
3. The map and the list hold the same entries, and there are at most $C$ of them.

- `get` finds the node, detaches it, pushes it to the front and returns its value.
- `put` on an existing key changes the value in the same node and moves that node to the front.
- `put` on a new key first evicts the node before the tail sentinel if the cache is full. It then adds a new node at the front and in the map.

**Trace of the source example:** The list is written front to back. After two puts it is `2, 1`. `get(1)` makes it `1, 2`. `put(3, 3)` removes `2` at the back and gives `3, 1`. `get(2)` misses and returns `-1`. The source lists the same states in the opposite direction, from oldest to newest, and the results agree.

**Why it is optimal:** Every call must at least read its key, so each call costs $\Omega(1)$. The expected amortized cost below matches that bound, so only constant factors can improve. For space, a cache that must return any of $C$ stored entries has to keep all $C$ of them, so it needs $\Omega(C)$ entries.

**Complexity:** Each `get` and `put` takes expected amortized $O(1)$ time, and the space is $O(C)$. A pointer change is $O(1)$ in the worst case. The words "expected" and "amortized" come from the hash map, as follow-up 6 explains.

**Variants:**

- **Warm-up with a library class:** `WarmupLRUCache` uses `OrderedDict`. `move_to_end` marks a use, and `popitem(last=False)` evicts. It has the same bounds. The source warns that interviewers often want the map and the linked list by hand, so offer this version in one sentence and follow the hint. The Java counterpart is `LinkedHashMap`.
- **Open-ended cache with a TTL:** `TTLCache` keeps the same map and list, and it adds a min-heap of deadlines.
  - A read checks the deadline of its own entry, so no caller ever sees expired data.
  - When a new key needs a place, the cache removes expired entries first and evicts the oldest live entry only if it is still full.
  - LRU is the simple default when recent use predicts future use. LFU keeps items that are popular over a long time, but old counts need to decay or yesterday's popular items stay too long.
- **Median of recent comments:** This is a sliding window, and the entry that leaves is the oldest arrival. Reads do not change the order, so a ring buffer replaces the linked list. `RecentMedian` also keeps the $N$ scores in a sorted Python list.
  - An `add` finds its two positions in $O(\log N)$ comparisons, but it shifts up to $O(N)$ list slots. `median` is $O(1)$.
  - For a large $N$, two heaps with lazy deletion give amortized $O(\log N)$ per `add` if stale items are also cleared. A balanced tree with subtree sizes gives a worst-case $O(\log N)$.

**Follow-ups:**

1. **No full scan for expired keys:** Keep a min-heap ordered by deadline. The cleanup pops from the top while the top deadline has passed, and it stops at the first live record.
   - A changed deadline leaves an old record inside the heap. Each record carries a unique ticket, and it counts only while the ticket matches the node.
   - The cost is $O(\log H)$ for each pop, where $H$ is the number of heap records. The code rebuilds the heap when $H > 2n + 16$ for $n$ stored entries, so $H$ stays $O(C)$. More than half of the records are stale at a rebuild, and each stale record is dropped once, so the rebuilds cost amortized $O(1)$ per deadline that was set.
   - A `put` with a TTL is therefore amortized $O(\log C)$, and I would say so openly. A `get` can also trigger a rebuild when it removes an expired entry, and the same argument covers that cost.
   - If every entry has the same TTL, deadlines arrive in sorted order and a plain queue replaces the heap with amortized $O(1)$ work. A timing wheel gives about $O(1)$ work when coarse expiry times are acceptable.
   - A background thread can sleep until the top deadline. A `put` must wake it when it adds an earlier deadline.
2. **peek:** Look the node up in the map and return its value without moving it. Mixing up `peek` and `get` changes which key is evicted next.
3. **expire:** Find the live node, give it a new deadline and push a new heap record. The recency order does not change.
4. **evict_if_idle:** The recency list is already sorted by last use. Store the time of the last use in each node, then remove nodes from the back until one is fresh enough. The cost is $O(1 + r)$ for $r$ removed entries, and no heap is needed. Idle time differs from a TTL, because each use resets it.
5. **Thread safety:** Put one lock around each whole method. A `get` moves a node, so it is a write, and a plain reader-writer lock does not help.
   - The Python global interpreter lock does not solve this, because a thread switch can happen between two pointer changes.
   - If the lock becomes a bottleneck, split the keys across several shards with one lock each. The eviction order is then exact only inside a shard. Another option is to record uses in a buffer and apply them in batches, which makes the order approximate.
   - "Get, and load on a miss" is two calls. Many threads can then load the same key together, so add a lock or a shared future for each key.
6. **Worst case or not:** It is not a worst-case bound. Many keys can collide in the hash map, and one lookup can then cost $O(C)$. The map also copies its entries when it grows, so a single `put` can be slow while the average stays constant. Reserving the space up front removes the growth cost in languages that allow it.

**Pitfalls:**

- Pushing a node to the front without detaching it first leaves it linked in two places.
- Adding a second node on `put` of an existing key makes the map and the list disagree. A later eviction of the old node then deletes the new entry.
- Evicting before checking for an existing key throws away an entry for no reason when the cache is full.
- Deleting the map entry first can lose the only pointer to the node, so unlink the node first or keep it in a local variable.
- Leaving the key out of the node makes the map entry of an evicted node hard to find.
- Testing `if value` treats a stored `0` or an empty string as a miss.
- In the TTL version, an old heap record must not delete a key that was written again. The tests cover this case.
- `now > deadline` and `now >= deadline` differ at one instant, so say which one you chose.

**How to say it in the interview:**

1. "I will confirm the rules first. A get counts as a use, a put on an existing key updates it and counts as a use, and a missing key returns -1."
2. "A list with a scan works, but each call is linear in the capacity. I need fast lookup by key and fast removal from the middle of an order."
3. "A hash map gives me the lookup, and a doubly linked list gives me the order. The map points to nodes, and each node stores its key so that I can evict from both."
4. "I will write two helpers, detach and push to front, with sentinels at both ends. After that, get and put are a few lines each." Then I write the code and say each pointer change aloud.
5. "I will trace the example by hand, and then capacity 1 and a repeated put on one key, because the pointer bugs show up there."
6. "Each call is constant time on average and amortized, because hash collisions and resizing are the exceptions. If you want expiry, I add a heap of deadlines. If you want threads, I start with one lock, because a get also writes."

The source suggests writing the library version in 3 minutes, then the linked-list version in under 12 minutes, and then practicing the follow-ups one at a time.
