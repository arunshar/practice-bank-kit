# u036: LRU cache (solution)

**Clarifying questions:**

- Does a `get` count as a use, and does a `put` on a stored key count too? I assume that both do.
- What does `get` return on a miss? I return `-1`, so stored values must be non-negative.
- May I use a library type that keeps key order? I assume not for the main answer, and I offer the short version afterward.
- Can the capacity be zero? I reject it with an error.
- Will several threads call the cache? I start with one thread.

**Brute force:** Keep a list of (key, value) pairs in order of use. Every `get` and `put` scans the list for the key and moves its pair to the end. Eviction removes the first pair. Each call takes $O(C)$ time for capacity $C$, and the space is $O(C)$.

**Optimal approach:** The task has two needs. We must find a key quickly, and we must keep all keys in order of last use.

- A hash map finds a key in $O(1)$ expected time, but it does not give us a cheap order of use.
- A doubly linked list keeps the order. If we already hold a node, we can take it out and append it at the back by changing a few pointers.

The key insight is to let the map store a reference to the list node. The map then answers "where is this key in the order?" without a scan. The node at the front has the oldest use, so eviction takes that node. Each node also stores its own key, because eviction starts from the node and must delete the matching map entry.

Two sentinel nodes mark the ends of the list. Every real node then has two neighbors, so linking and unlinking need no special cases.

The code keeps one invariant: the map and the list hold exactly the same nodes, and the list is sorted by last use. A `get` that hits, a `put` that updates and a `put` that inserts each restore this invariant before they return.

**Why it is optimal:** Every call takes at least constant time, so $O(1)$ expected time cannot be improved by more than a constant factor. For space, suppose the cache is full with $C$ distinct keys. Reading any one stored key next must return its exact value, so the cache must keep all $C$ values. If each value has $b$ free bits, there are $2^{bC}$ different sets of answers, and the state needs at least $bC$ bits. The $O(C)$ words that we use therefore match the bound up to a constant when a value fills a word.

**Complexity:** `get` and `put` take $O(1)$ expected time. The word "expected" comes from the hash map, whose lookups can degrade when many keys collide. The list work is $O(1)$ in the worst case. The space is $O(C)$.

**Variants:**

1. **Short version:** `OrderedDict` offers `move_to_end` and `popitem(last=False)`, which are the two list operations we need. The bounds do not change. A plain `dict` also keeps insertion order, but finding its first key after many deletions at the front can be slow, so `OrderedDict` is the safer choice.
2. **Entries of different sizes:** Store a weight in each node and keep a running total. A `put` removes the old entry for that key and then evicts from the front until the new entry fits. One `put` may evict many entries, but each entry is evicted at most once per insertion. The cost is $O(1)$ amortized expected time. The check for an entry over the budget comes before the eviction loop, so a hopeless entry does not empty the cache.
3. **Entries that expire:** Add a min-heap of (expiry time, key) pairs. Each call first pops every pair whose time has come and removes the matching entry. A pair is stale if its entry was replaced or evicted, and the code skips it when the stored expiry time differs. The heap is rebuilt when it holds more than $2n + 8$ pairs for $n$ entries, so the space stays $O(C)$. Calls take $O(\log C)$ amortized expected time. If expired entries may hold room for a while, you can drop the heap and check the expiry only on `get`, which brings back $O(1)$. If every entry has the same `ttl`, a queue in write order replaces the heap.

**Follow-ups:**

1. **By hand or with a library:** Ask the interviewer before writing. The report does not say which form Uber expected, and the thread leans toward writing the list by hand to be safe. I name the library version in one sentence (`OrderedDict` in Python, `LinkedHashMap` in Java) and then write the linked list by hand. If the interviewer accepts the library version, it takes a few minutes and leaves more time for new requirements.
2. **Several threads:** Even `get` changes the list, so two readers can corrupt the pointers. The simple fix is one lock around each whole call. A reader-writer lock does not help much, because a hit is also a write. If the lock becomes a bottleneck, split the keys by hash into shards, each with its own lock, list and share of the capacity. The eviction order is then exact only within a shard. Another choice is to record hits in a buffer and apply them to the list in batches.
3. **Many misses on one key:** Keep a map from key to a load in progress. The first caller that misses registers a future and starts the load outside the cache lock. Later callers find the future and wait for it. The loader stores the value, completes the future and removes it from the map. If the load fails, it passes the error to the waiting callers and removes the future, so a later call can try again.
4. **One long scan:** Plain least recently used order trusts a single use too much. Split the list into a trial part and a protected part. A new key enters the trial part, and it moves to the protected part only on its second use. A scan then replaces only trial keys. LRU-K and 2Q are known policies built on this idea. I would replay a recorded trace to compare hit rates before choosing.
5. **Least frequently used:** Keep one linked list for each use count, a map from key to node, and the smallest count present. A use moves the node from the list for count $f$ to the list for $f + 1$. If the list for the smallest count becomes empty through that move, the smallest count goes up by one. A new key starts at count 1 and resets the smallest count to 1. Eviction takes the oldest node in the list for the smallest count, so ties go to the least recently used key.
6. **Many machines:** Place keys on machines with consistent hashing, so adding a machine moves only a small share of the keys. Each machine runs its own cache, and eviction is local. Copy very hot keys to several machines or into a small cache in the client. Agree on how writes invalidate old copies, for example by deleting the key after the database commit and setting a `ttl` as a safety net.

**Pitfalls:**

- Forgetting to store the key in the node leaves no fast way to delete the map entry on eviction.
- Evicting before checking whether the key exists removes a useful key during a plain update.
- Forgetting that a successful `get` changes the order gives first-in, first-out behavior.
- Testing `if value` or `if node.value` treats a stored `0` as a miss.
- Removing a node from the list but not from the map returns values that should be gone.
- In the weighted version, adding the new weight before dropping the old one can evict a key for no reason.

**How to say it in the interview:**

1. "I will confirm the rules first: a hit counts as a use, an update counts as a use, and a miss returns -1."
2. "A list in order of use is correct but needs a scan per call. I want to remove that scan."
3. "A hash map gives me the node, and a doubly linked list lets me move that node in constant time. The front is always the next one to evict."
4. "I will write two small helpers, append and unlink, with sentinel nodes at both ends. Then `get` and `put` are a few lines each."
5. "I will trace the given example by hand. Then I will check an update at full capacity, because the example does not cover it."
6. "Both calls are constant expected time and the space is linear in the capacity. Next I can discuss threads, expiry or entries of different sizes."

Uber reports say that added requirements often fill the second half of a coding round. Aim to finish the base version in about 15 minutes, and prepare for threads and expiry, although this report names no added requirement. Many rounds do not run the code, so trace it aloud.

**Source check:** The source example gives 1, -1, -1, 3 and 4 for its five `get` calls. A hand trace and the tests both agree with it.
