# x008: Thread-safe key-value store with expiry, solution

**Clarifying questions:**

- Does "no lost data" cover only `set`, or do callers also read a value, change it and write it back? The second case needs an atomic `update`.
- Is the time to live per entry, and does a read extend it? I assume per entry, and a read does not extend it.
- Is an entry gone at exactly `t + ttl`? I assume yes.
- May expired entries stay in memory for a while if no reader can see them?
- Do most calls read, and are there a few very hot keys? The answer decides whether splitting the lock helps.
- Is one process enough, or do several servers share the data?

**Brute force:** Put one lock around a dict of `(value, deadline)`, and scan the whole dict for expired entries on every call. This is correct. Each call costs $O(n)$ for $n$ entries, and every other thread waits during the scan.

**Optimal approach:** Keep the one lock and drop the scan.

The key insight is that an expired entry only has to be invisible. It does not have to be gone. A `get` can compare the deadline of its own entry with the clock, so correctness needs no scan. Freeing memory becomes a separate job.

The lock must cover the whole decision and not only the dict access. `get` looks up the entry, sees that it has expired and deletes it. Without a lock, another thread could store a fresh value between the check and the delete, and the delete would then remove the fresh value. The same reasoning covers `update`, which reads a value and writes a new one.

The clock is read under the lock. A thread that reads the time first and then waits for the lock could return a value that has expired in the meantime.

Memory cleanup uses a min-heap of `(deadline, ticket, key)`. The entry that expires first is on top, so `remove_expired` touches only entries that are due. A rewrite or delete leaves an old item in the heap. Each write gets a unique ticket, and a heap item counts only if its ticket matches the entry in the dict. When more than half of the heap is stale, the code rebuilds it from the dict.

**Why it is optimal:** Any `get` or `set` must at least look at its key, so constant expected time cannot be improved by more than a constant factor. The `get` here reaches that, apart from an occasional heap rebuild that is paid for by earlier writes. Lazy removal alone would also make `set` constant, but unread entries would then stay in memory. The heap adds $O(\log n)$ to a `set` with a `ttl` and avoids a full scan in the cleanup. I do not claim that the heap is the best structure. A timing wheel gives constant time per write if deadlines are rounded to ticks.

**Complexity:** Let $n$ be the number of entries held and $k$ the number of heap items popped.

| Call | Time |
|---|---|
| `get`, `delete` | $O(1)$ amortized, expected |
| `set`, `update` with an expiry time | $O(\log n)$ amortized, expected, plus the function |
| `set`, `update` without an expiry time | $O(1)$ amortized, expected, plus the function |
| `remove_expired`, `len` | $O(k \log n)$ |

The heap holds at most $2n + 16$ items after a write or a delete, so memory is $O(n)$. Each rebuild removes at least about half of the heap items, and each stale item was pushed once. The rebuild cost is therefore $O(1)$ amortized per write, as long as the store still holds a constant share of its peak $n$. The amortized bounds in the table need the same condition. After a large cleanup the dict keeps its old size until a later write resizes it, and each rebuild until then scans $O(n)$ slots. One single call can still take $O(n)$ when it triggers the rebuild. Right after a large cleanup the heap can briefly exceed that bound, and the next write or delete restores it.

**Variants:**

1. **No expiry:** `KeyValueStore` is one lock around a dict. The solution shown on the source page has the same form. Two details of that page fall short. It uses one global lock although the candidate describes a fine-grained one. Its demo runs only 10 writes on 10 different keys, so it covers neither the 1000 operations nor the writes to a shared key that the page itself asks for.
2. **Cleanup:** `get` removes the expired entry that it finds. `remove_expired(limit)` pops due items from the heap. The limit keeps each hold of the lock short. Stale items do not count toward the limit, so a call can pop more items than it frees.
3. **Background cleanup:** `PeriodicCleaner` waits on an event with a timeout, so `stop` wakes it at once. It frees small batches and gives up the lock between them. An exception from the store would end the thread, so a production version needs a log line and an alert there.
4. **Capacity:** `BoundedTimedStore` keeps its entries in an `OrderedDict` ordered by last use. A new key that finds no free slot first purges expired entries. It evicts the least recently used key only when the purge freed nothing. A `get` now changes the order, so it is a write as well.
5. **Less waiting:** `PartitionedTimedStore` holds several independent stores, each with its own lock. The hash of a key picks the part. No method holds two locks at once, so the parts cannot deadlock with each other. The code hashes the tuple `(key,)`, because small ints hash to themselves in CPython. With 16 parts, the keys 0, 16, 32 and so on would otherwise all share one lock.

**Follow-ups:**

1. **How would you improve the validation?** The word can mean two things, so I would ask. For input validation, the store rejects a bad `ttl` before it changes anything. In production I would add limits on key length and value size and a maximum `ttl`. For validating the code, I would replace the 10-write demo with the tests in `test_solution.py`. They check a counter that must reach an exact total, forced overlaps of two calls, and a comparison with a slow reference store.
2. **How would this store work in production?** I would first ask whether an existing cache such as Redis or Caffeine already does the job. If we keep our own, I would add metrics for hit rate, entry count, expired entries not yet freed and lock wait time. I would set a capacity in bytes, because entries differ in size. I would also spread the expiry times with a small random offset, so that many keys do not expire together and send all their reloads to the database at once. The data is lost on a restart, so callers must be able to rebuild it.
3. **How do you clean up, and what does each choice cost?** Removal on read costs nothing extra, but keys that nobody reads stay forever. A periodic full scan needs no heap, but it holds the lock for $O(n)$ or must work in slices. A heap finds due entries directly and costs $O(\log n)$ per write. Sampling a few random keys is cheap and approximate. I combine removal on read with a heap and a small background batch.
4. **How do you add a capacity and scale?** Variant 4 gives the capacity. A partitioned store with a capacity would give each part its own share, so eviction follows the order within one part and not the global order. Beyond one machine, I would assign keys to servers with consistent hashing, add replicas for reads, and state how stale a replica may be. Each server should compute expiry from its own clock and a remaining life, because wall clocks differ between servers.
5. **What does "no data is lost" mean for two `set` calls?** One of them comes last, and its value stays. The other value was replaced, which is what `set` promises. The real danger is `store.set(k, store.get(k) + 1)`. Both calls are safe alone, but two threads can read the same old value and one increment disappears. `update` closes that gap. A compare-and-set loop is the other common answer, and it suits slow functions because no lock is held while they run.
6. **How would you write this in Java?** I would use `ConcurrentHashMap<K, Entry<V>>`, where `Entry` is an immutable pair of value and deadline. `compute(key, ...)` gives the atomic update. To remove an expired entry I would call `map.remove(key, entry)`, which removes the key only if it still maps to that entry. That protects a fresh write. The check uses `equals`. With a plain class this means the same object. With a record it compares the value and the deadline, which is also safe here, because an equal entry has the same passed deadline. It can be slow for large values, so I would use a plain class. I would take time from `System.nanoTime()` and compare differences, because its values can overflow.
7. **Does Python need a lock at all?** With the global interpreter lock, one dict read or write on built-in key types is atomic in CPython. A sequence of steps is not, because a thread switch can fall between them. Check then delete, and read then write, both need a lock. Free-threaded builds of Python run threads in parallel, so the explicit lock matters there too.
8. **Would a reader-writer lock help?** It can help when reads are long. A dict lookup is so short that the bookkeeping of the lock often costs more than the lookup. The `get` here can also delete an expired entry, so it would need the write lock in that case. With a capacity, each hit changes the order of use, so it is not a pure read. I would measure first and try partitions before this lock.
9. **How do you test concurrent code?** I use three layers. A seeded single-thread run compares every result with a slow reference and a fake clock. Forced overlaps pause one thread inside a call and then start another, which makes a given race repeatable. Stress runs with many threads check exact totals. A passing stress run shows only that no failure occurred in those schedules. The argument about the lock is what covers the rest.

**Pitfalls:**

- Checking the expiry outside the lock can delete a fresh value.
- Using `time.time()` lets a clock correction shorten or extend lives. `time.monotonic()` does not have this problem.
- Heap items without a ticket compare their keys on a tie, and keys such as `1` and `"a"` cannot be ordered.
- A heap item of an old write must not remove a newer write of the same key.
- Testing `if value:` or `if value is None` for a miss breaks stored values such as 0 or `None`.
- The function given to `update` runs under the lock. If it calls the store it can block forever, and if it is slow it delays other callers.
- One lock per key looks attractive, but removing such a lock safely when its key goes away is a hard race of its own. A fixed number of parts avoids it.
- More parts do not make pure Python code faster under the global interpreter lock. I ran 8 reader threads five times on Python 3.14 with that lock enabled. `TimedKeyValueStore` served about 4.2 to 4.8 million reads per second, and `PartitionedTimedStore` with 16 parts served about 2.4 to 3.2 million. One part gave about the same speed as 16 parts, so the extra hash and call are the cost, and the split saved nothing.

**How to say it in the interview:**

1. "Let me confirm the contract. An entry is gone at exactly its deadline, a read does not extend it, and the last `set` wins. For counters I will add an atomic `update`."
2. "I start with one lock around a dict of value and deadline. It is easy to argue that it is correct, because the calls run one at a time."
3. "The risky part is check then act. A reader sees an expired entry and deletes it, so the check and the delete must share one lock hold. I also read the clock inside the lock."
4. "Expired entries are invisible at once and freed later. I free them on read, and a heap of deadlines lets a background thread free the rest in small batches."
5. "Now I write the tests: more than 1000 operations, a shared counter with an exact total, and a fake clock for the boundary at the deadline."
6. "If lock waits show up in measurements, I split the store into parts by key hash. In Java I would start from `ConcurrentHashMap` and `compute`. For production I would discuss capacity, metrics and what happens on a restart."
