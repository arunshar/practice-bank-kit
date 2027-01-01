# p118: Cache whose entries each expire after their own lifetime, with an exact live count

**Clarifying questions:**

- Is an entry still readable at exactly `put time + ttl`? No, it is gone at that moment.
- Does a second `put` restart the life? Yes, and the new life can also be shorter.
- Does a `get` extend the life? No.
- Is the time passed in, and can it go backwards? It is passed in and never decreases.
- How often is `size` called compared with `put` and `get`? This decides where the cleanup cost should go.
- Is there a limit on memory or on the number of entries? The source gives none.

**Brute force:** Keep a hash map from key to (value, expiry). `get` compares the time with the expiry of its own entry. `size` scans the whole map and removes what has expired. This is correct, and `put` and `get` already meet the $O(1)$ rule. But every `size` call costs $O(n)$ for $n$ stored entries. With $5 \times 10^4$ puts of long-lived keys and then $5 \times 10^4$ size calls, that is $2.5 \times 10^9$ steps.

**Optimal approach:** Keep the hash map, and add a min-heap of (expiry, key), so that `size` touches only entries that are due.

A heap push inside `put` would cost $O(\log n)$ in the worst case, and the source wants $O(1)$. So `put` only writes the map and adds the key to a set of keys that are not in the heap yet. The next `size` call does the heap work:

1. Push (expiry, key) for each waiting key, and clear the set.
2. While the smallest expiry is at most the current time, pop it. Remove the key from the map only if its **current** expiry is also due.
3. Return the number of entries in the map.

The check in step 2 matters, because a second `put` leaves the old heap item behind. That old item can become due while the key has a newer and later expiry. This is called lazy deletion.

`get` looks up the key and compares the times. If the entry has expired, it removes the entry and returns -1.

Old heap items could pile up when one key is written and counted again and again. So when more than half of the heap is old, the code rebuilds it from the map.

**Why it is optimal:** `put` and `get` must at least read their key. They do only a constant number of map steps, so no method can beat their expected time by more than a constant factor. For `size`, I claim an amortized cost only. Each `put` causes at most one push and one pop, so all size calls together cost $O(P \log P)$ for $P$ puts, plus constant work per call. I do not claim that a heap is the best possible structure. A hierarchical timing wheel files each entry under its expiry tick and avoids the logarithm, but it is longer to write.

**Complexity:** Let $L$ be the key length, which hashing reads. Let $n$ be the number of stored entries and $P$ the number of puts so far.

| Method | Time |
|---|---|
| `put` | $O(L)$ expected, amortized over map growth |
| `get` | $O(L)$ expected |
| `size` | $O(L \log P)$ per earlier put, amortized, plus $O(1)$ per call |

The source limits $L$ to 20, so `put` and `get` meet the $O(1)$ rule. The factor $L$ in `size` covers comparing keys when two expiry times are equal. One single `size` call can take $O(P L \log P)$ when it follows many puts. The space is $O(n)$ right after a `size` call, because the heap then holds at most $2n + 16$ items. Between size calls, expired entries that nobody reads still take space.

**Variants:**

1. **Limited capacity:** Keep the map in order of use with an `OrderedDict`. A `put` and a successful `get` move their key to the newest end. When a new key finds `capacity` stored entries, first remove the expired ones with the same heap routine. If the cache is still full, drop the key at the oldest end. `get` stays $O(L)$ expected, and `put` becomes $O(L \log C)$ amortized for capacity $C$. The cache holds $O(C)$ entries and heap items. Dropping the oldest entry before the expired ones would throw away live data while dead data stays.
2. **Many threads:** Put one lock around each method, and read the clock while holding it. A thread that reads the clock first and then waits could pass an older time than the call before it. It could also return a value that expired during the wait.

**Follow-ups:**

1. **Same ttl for all:** The expiry order is then the order of the puts. An ordered map or a queue replaces the heap, and expired entries leave from the front in amortized constant time. Entry p021 in this bank uses that idea.
2. **Memory without `size` calls:** Expired entries stay until someone reads them, so memory grows with the number of different keys. I would run the cleanup from a background timer in small batches, or start it when the map has doubled since the last cleanup. A capacity limit, as in variant 1, gives a hard bound.
3. **Life extended by reads:** A successful `get` writes the new expiry and adds the key to the waiting set. It stays constant time. The entry also needs to store its ttl, because `get` does not receive one.
4. **More threads:** I would split the cache into independent parts by key hash, each with its own lock. A call then waits only for calls to the same part. `size` must ask every part, so it is no longer a picture of one moment unless it holds all the locks.
5. **Many servers:** I would first ask for the read and write rates, the value size and how stale a read may be. Then I assign keys to servers with consistent hashing, so that adding a server moves few keys. Each server runs this cache with a capacity in bytes. The client sends the remaining ttl, and the server adds it to its own monotonic clock, because clocks differ between machines. Replicas serve hot keys and cover a failure, and the data can be rebuilt from the database. An exact global `size` would need coordination, so I would report the sum of the per-server counts as approximate. I would watch the hit rate, memory, evictions of live entries and the 99th percentile of latency.
6. **Keys that expire together:** All callers miss at the same time and reload from the database at once. I add a small random amount to each ttl, and I let only one caller per key reload while the others wait or use the old value.
7. **Clock going backwards:** An expired entry could look alive again, but only if it was not removed yet, so answers would depend on cleanup. I use a monotonic clock inside one process. This code rejects an earlier time.

**Pitfalls:**

- Writing `current_time > expiry` as the test for an expired entry keeps it alive one unit too long.
- Removing a key because an old heap item is due deletes a refreshed entry.
- Returning the length of the map without cleanup counts dead entries.
- Counting live entries with a counter that only `size` lowers goes wrong when `get` also removes entries.
- Treating the value 0 as missing, for example with `if value:`, breaks a legal value.

**How to say it in the interview:**

1. "I will confirm the edge first: alive while `t < expiry`, gone at `t == expiry`."
2. "`put` and `get` need only a map from key to value and expiry. A read checks its own entry, so it never returns an expired value."
3. "`size` is the hard part. A scan is correct but costs the whole map on each call."
4. "I keep a heap ordered by expiry and pop only what is due. To keep `put` constant, I push the waiting keys when `size` runs."
5. "A refreshed key leaves an old heap item, so on each pop I check the current expiry in the map."
6. "I test the exact edge, a refresh before and after `size`, and a key that returns after it expired."
7. If time remains, add the capacity limit or the lock, and discuss many servers.
