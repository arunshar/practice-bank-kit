# s001: LRU cache, with thread safety, expiry, LFU and sharding extensions (solution)

**Clarifying questions:** The source says to rehearse these for two minutes, because some interviewers give no specification at all.

1. What does the capacity count, entries or bytes? Can it be 0? Here it counts entries, and a cache of capacity 0 stores nothing.
2. What counts as a use? Here a successful `get` and every `put` do.
3. What happens when `put` receives a key that exists? Here the value is replaced and nothing is evicted.
4. What does `get` return for a missing key? Here it is `-1`. If `-1` can be a real value, I would return `None` or raise.
5. May I use a library ordered map, or do you want the structure written by hand?
6. Will several threads or several machines use it, and do entries expire?

**Brute force:** Keep a plain list of pairs in recency order. Each call scans the list for the key, moves the pair to the end, and drops the front pair when the list is too long. Each call takes $O(n)$ time for $n$ stored pairs, and the space is $O(n)$. The tests use this version as the reference model.

**Optimal approach:** The cache has to answer two questions fast. The first is "where is this key?", and a hash map answers it. The second is "which key was used longest ago?", and a list in recency order answers it. The key insight is to let the map point directly at the list node, so that no call has to search the list.

- The list is doubly linked, so a node knows both neighbors and can be taken out in a fixed number of pointer writes.
- The front holds the least recent key, and the back holds the most recent key.
- Two dummy (sentinel) nodes sit at the ends. Each real node then has two neighbors, and the code has no special case for an empty list.
- Each node stores its key as well as its value. When the front node is removed, the key tells us which map entry to delete.

The invariant is that the map and the list hold the same keys, and the list is sorted by last use. Four small steps build everything: unlink a node, append a node, take the oldest node, and delete a map entry.

```text
map: 2 -> *, 1 -> *            (capacity 2, after get(1))
[head] <-> [2] <-> [1] <-> [tail]
            ^ least recent
put(3, 3): unlink node 2, delete map[2], append node 3
[head] <-> [1] <-> [3] <-> [tail]
```

**Why it is optimal:** Any call needs at least a constant amount of work, so $O(1)$ time can only be improved in the constant. The space also matches a lower bound. A cache of $n$ pairs must be able to return any of the $n$ values, so it stores $n$ values. It must also remember the order, because two different orders lead to different removals later. There are $n!$ orders, so the order alone needs $\log_2 n! = \Theta(n \log n)$ bits. The $2n$ pointers of $\Theta(\log n)$ bits each match that.

**Complexity:** Here $C$ is the capacity, $n \le C$ is the number of stored entries, $S$ is the number of servers and $V$ is the number of ring points for each server. "Average" refers to the hash map.

| Structure | get | put | Space |
|---|---|---|---|
| `LRUCache` | $O(1)$ average | $O(1)$ average | $O(n)$ |
| `TTLCache` | $O(1)$ average | $O(\log C)$ amortized, average | $O(C)$ |
| `LFUCache` | $O(1)$ average | $O(1)$ average | $O(n)$ |
| `ClusterCache` | $O(\log SV)$ average | $O(\log SV)$ average | $O(SV)$ plus the entries |

**Variants:**

1. **Expiry on use (`TTLCache`):** `get` checks the expiry time of its own node and removes the node if it is dead. This lazy check is the part to write first. It is not enough alone, because a dead entry that nobody reads still takes a slot. A min-heap ordered by expiry time fixes that. When a new key arrives and the cache is full, `put` first removes the dead entries from the top of the heap. It evicts by recency only if the cache is still full. An update leaves an old heap record behind, so a record counts only when its node is still in the cache with the same expiry time. A write rebuilds the heap when old records are the majority, so the heap never holds more than $2C + 16$ records between calls.
2. **Expiry in the background (`SweptTTLCache`):** A daemon thread wakes at a fixed interval and calls `sweep` under the lock. It waits on an event, so `close` wakes it at once. The lazy check stays in `get`, because an entry can expire between two sweeps.
3. **LFU (`LFUCache`):** Keep one recency list for each use count, and remember the lowest count. A use moves the node from list $c$ to the back of list $c + 1$. The victim is the front of the list for the lowest count. If the lowest list $c$ becomes empty after a use, the moved node has count $c + 1$ and every other key already had at least that. The new lowest count is therefore $c + 1$. A new key has count 1, so the lowest count becomes 1.
4. **One lock (`LockedLRUCache`):** Each call holds one lock. `get` needs it too, because it moves a node. `put_if_absent` holds the lock across its check and its write. It calls `get` and `put` inside, so the lock must be reentrant (`RLock`). A plain `Lock` would make the thread wait for itself.
5. **Stripes (`StripedLRUCache`):** The hash of the key picks one of several independent locked caches.
6. **Machines (`ClusterCache`):** This uses consistent hashing. Each server name is hashed to 100 points on a circle of $2^{64}$ positions. A key belongs to the first server point at or after its own position, and the search wraps around at the end.
   - A new server only adds points, so a key either keeps its first point or finds a new one that belongs to the new server.
   - Many points for each server make the shares more even.
   - The hash is SHA-256, because Python's built-in `hash` of a string differs between processes and every client must agree on the owner.

**Follow-ups:**

1. **Strict $O(1)$:** "Each call does one map operation and a fixed number of pointer writes. The pointer part is $O(1)$ in the worst case. The map part is $O(1)$ on average, because keys can collide and the table sometimes grows."
   - A table that is allocated once for the full capacity avoids the growth step. A design with a bounded number of probes for each lookup, such as cuckoo hashing, gives a worst-case bound for reads.
   - Some interviewers say that `OrderedDict.move_to_end` takes $O(\log N)$ time. That claim does not match CPython. There, `OrderedDict` is itself a hash table plus a doubly linked list, and `move_to_end` takes $O(1)$ average time.
   - Do not spend the round on that argument. Say in one sentence that the library class uses the same design, and then write the list by hand.
2. **Thread safety:** "I start with one lock around each call. A read-write lock does not help, because `get` changes the order." The source suggests this split: a reentrant lock for correctness, and shards for throughput.
   - **One lock:** The work under it is $O(1)$, but the waiting time grows with the number of waiting threads.
   - **Stripes:** Threads on different parts do not wait for each other. The order is LRU only inside a part, so a busy part can evict a key while an older one lives elsewhere.
   - **Fewer moves:** Record reads in a small buffer and apply them in batches, or replace the list with CLOCK. CLOCK keeps one "used" bit for each entry, so a read only sets a bit. Both make the order approximate.
   - **Python detail:** The global interpreter lock does not make `get` safe, because a thread can be paused between two pointer writes. In the standard build it also limits the gain from stripes, since one thread runs Python code at a time.
3. **LFU:** "I group the nodes by use count, with one recency list for each count, and I track the lowest count. Each use moves a node up by exactly one, so the lowest count never needs a search." Then name the weakness. A key that was popular last week keeps a high count and blocks new keys. Halving all counts from time to time reduces this, and each halving takes $O(n)$ time.
4. **Expiry:** "I store an expiry time in each node and check it inside `get`."
   - **Lazy clean-up:** It needs no thread, and a read never returns a dead value. Dead entries that nobody reads keep using memory.
   - **Background sweeper:** It frees that memory without any call. It costs a thread and lock time, and a large sweep can block callers. A real sweeper should remove a limited batch each time and release the lock between batches.
   - **My choice:** I use both, and I also remove dead entries before I evict a live one.
   - **Keeping $O(1)$:** If all entries share one lifetime, the write order is also the expiry order. A second linked list in write order then replaces the heap, and the clean-up is $O(1)$ amortized. With many lifetimes, time buckets give the same speed when a slightly late clean-up is acceptable.
   - **Many keys at once:** A small random addition to each lifetime stops many keys from expiring in the same second.
5. **Several machines:** "I split the keys over servers with consistent hashing, and each server runs its own LRU cache."
   - **Why not `hash(key) % S`:** Going from 3 to 4 servers with an even hash keeps a key only when both remainders agree. That happens for 3 of every 12 hash values, so three quarters of the keys move. The ring moves about one quarter, which is the share of the new server.
   - **Who finds the owner:** A client library can hold the server list, or a proxy can do it. All clients need the same list, so a small coordination service should publish it with a version number.
   - **A server dies:** Its keys become misses, and the database sees that load. Limit the number of loads that run at once. Keep a second copy on the next server of the ring if the database cannot take the load.
   - **Stale data:** On a write, update the database first and then delete the cached key. A lifetime on each entry limits how long a missed delete can matter.
   - **Order:** LRU holds for each server alone. A single global order would need a message for every read, and that would cost more than it saves.
6. **Many misses on one key:** Keep a map from key to a pending result. The first thread registers the pending result and loads the value outside the cache lock. The other threads wait for that result. If the load fails, remove the pending result and pass the error to the waiters. `put_if_absent` makes all threads agree on one value, but each of them may still have done the load.
7. **Hot key:** More servers do not help, because one key has one owner. Keep a small cache with a short lifetime inside each client, or store copies of the key on several servers and read a random one. A write must then clear every copy.

**Pitfalls:**

- Forgetting to store the key in the node makes it hard to delete the map entry of the victim.
- Evicting before checking whether the key exists removes a pair during a plain update.
- Testing `if not value` treats a stored 0 as a miss. Test for a missing node.
- Updating a value without moving the node leaves the recency order wrong.
- With expiry, `now <= expires_at` and `now < expires_at` differ at one instant. State the rule and test that instant.
- With a wall clock, a time correction can revive or kill entries. A monotonic clock avoids that.
- With LFU, resetting the lowest count to 1 before the eviction picks the wrong list. The source says that this bucket bookkeeping is where candidates lose time.
- With threads, "get, then put if absent" is two calls, and another thread can run between them.
- With several machines, an old copy can come back. A key moves to a new server and changes there. If that server leaves, the first owner would serve the old value again. `add_server` deletes the copies that lost their owner, and a test covers this case.

**How to say it in the interview:** The source suggests writing the base version with sentinel nodes in under 12 minutes.

1. "I will confirm the rules first. Both `get` and `put` count as a use, a miss returns -1, an update evicts nothing, and the capacity counts entries."
2. "A list in recency order is correct but takes $O(n)$ per call, because I have to search it."
3. "I remove the search with a hash map from key to list node. The list is doubly linked, so I can unlink a node in constant time. Two sentinel nodes remove the edge cases."
4. "My invariant is that the map and the list hold the same keys, and the list runs from least to most recent." Write `unlink` and `append` first, and then write `get` and `put` on top of them.
5. "I will trace capacity 2 with one eviction." Draw the list after `get(1)` and after `put(3, 3)`, and point at the deleted map entry.
6. "Each call is $O(1)$ on average with $O(n)$ space. For threads I would add one lock and then shards. For expiry I would add a time to each node, and for more machines I would add a hash ring in front."

**Notes on the source and the tests:** The source gave the base statement, the follow-up titles and some advice, and its own solution was not available. The tests compare the LRU, expiry, LFU, striped and cluster caches with slow models. The thread tests look for races, and passing them does not prove that no race exists.
