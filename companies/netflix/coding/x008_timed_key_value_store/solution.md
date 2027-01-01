# x008: Thread-safe key-value store with expiry, solution

**Clarifying questions:**

- Does the whole cache share one expiry time, or does each entry have its own? The answer changes the data structure, as Variant 2 shows. When the choice is mine, I use one per entry.
- Who frees expired entries? I assume that `get` frees nothing and that a sidecar calls `delete_expired(now)`.
- Is an entry gone at exactly `t + ttl`? I assume yes.
- Does a read extend the life? I assume no. A new `put` starts a new life.
- Does `now` come from the same clock that the cache uses? I assume yes.
- In the print version, does a new value for the same key print at once? I assume no, so only the key decides.
- Do several threads call the cache? Is there a limit on memory? May the content be lost in a crash?
- For the version without expiry, does "no lost data" cover only `set`? If callers read a value, change it and write it back, they need an atomic `update`.

**Brute force:** Free all expired entries at the start of every `get`. This is correct, and no expired entry stays behind a read. Each `get` then costs $O(n)$ for $n$ entries, which breaks the rule about the hot path.

**Optimal approach:** An expired entry only has to be invisible. It does not have to be gone. This splits the task into two separate jobs, and `TimedCache` in `solution.py` does them in about 25 lines.

1. A dict maps each key to `(value, expiry time)`. `put` stores `clock() + ttl` as the expiry time.
2. `get` looks up one entry and compares its expiry time with the clock. That makes the answer correct, and it frees nothing.
3. `delete_expired(now)` walks over all entries, collects the expired keys and deletes them. That gives the memory back.
4. One lock covers each method, so the calls run one at a time.

The price must be said aloud. Expired entries stay in memory until the next sweep, so the cache can hold more entries than there are live keys.

The sweep must decide and delete under the same lock hold. Without that, another thread could store a fresh value between the check and the delete, and the delete would remove the fresh value. `put` and `get` read the clock under the lock for a similar reason. A thread that reads the time first and then waits could return a value that has expired in the meantime.

`now` is an argument, so the sidecar reads the clock before it waits for the lock. A time that is slightly old is harmless, because the sweep then only frees fewer entries.

Here is the dry run of Example 1.

| Time | Call | What happens | Dict afterwards |
|---|---|---|---|
| 0 | `put("a", "x", 10)` | the expiry time is 10 | `a: (x, 10)` |
| 0 | `put("b", "y", 30)` | the expiry time is 30 | `a: (x, 10)`, `b: (y, 30)` |
| 9 | `get("a")` | 10 is later than 9, so the result is `x` | unchanged |
| 10 | `get("a")` | 10 is not later than 10, so the result is `None` | unchanged, and `a` is still held |
| 10 | `delete_expired(10)` | only `a` has an expiry time of at most 10 | `b: (y, 30)` |
| 10 | `get("b")` | 30 is later than 10, so the result is `y` | unchanged |

**Why it is optimal:** Every `get` and `put` must at least look at its key. Both take constant expected time here, so only the constant factor could improve.

The full scan in the sweep is a choice. Let $T$ be the life of an entry and $S$ the time between two sweeps. A sweep frees an entry at the first visit after it expires, so about $T/S + 1$ sweeps visit it. With $S = T$ that is at most two visits per entry, and the code stays short. A min-heap of expiry times finds the due entries without a visit to the live ones, but it costs $O(\log n)$ on each `put` and needs extra bookkeeping for rewritten keys. The heap is the better choice when lives are much longer than the sweep interval. The practice store in Variant 6 shows it. I do not claim that either one is best for every load.

I measured both in processor time on one Mac with Python 3.14, while other programs ran. Ten runs wrote 300,000 new keys into each class. A `put` into `TimedCache` took about 0.4 to 0.6 microseconds, and a `set` with a `ttl` into `TimedKeyValueStore` took about 1.4 to 1.8. A repeat under heavier load gave 0.6 to 0.7 and 1.6 to 1.7. The heap is not the only extra work in that `set`.

**Complexity:** Let $n$ be the largest number of entries held so far, because a Python dict does not shrink right after deletions. Let $k$ be the number of entries that a call frees, and $p$ the number of parts. Hashing and comparing a key counts as one step. For a string key of length $L$ that step can cost $O(L)$.

| Class | `get` | `put` | `delete_expired` |
|---|---|---|---|
| `TimedCache` | $O(1)$ expected | $O(1)$ expected, amortized | $O(n)$ expected |
| `SharedExpiryCache` | $O(1)$ expected | $O(1)$ expected, amortized | $O(k + 1)$ expected |
| `ConcurrentTimedCache` | $O(1)$ expected | $O(1)$ expected, amortized | $O(n + p)$ expected, with one part locked at a time |

All three use $O(n)$ space, and the cache with parts adds $O(p)$. Its bounds assume that the hash spreads the keys evenly at all times, because each part keeps the size of its own peak. `stored_count` and the setup take $O(1)$, or $O(p)$ with parts. `PrintDeduper.print_value` takes $O(1)$ expected, amortized time plus the time of `output`. After each call it holds only keys that were printed within the last window. `KeyValueStore` takes $O(1)$ expected time per call, plus the function of an `update`, and a write is amortized.

The practice store has these costs, where $k$ is the number of heap items popped.

| Call | Time |
|---|---|
| `get`, `delete` | $O(1)$ amortized, expected |
| `set`, `update` with an expiry time | $O(\log n)$ amortized, expected, plus the function |
| `set`, `update` without an expiry time | $O(1)$ amortized, expected, plus the function |
| `remove_expired`, `len` | $O(k \log n + 1)$ expected |

Let $m$ be the number of entries held at the moment. The heap holds at most $2m + 16$ items after a write or a successful delete, so the memory is $O(n)$ too. Each rebuild removes more than half of the heap items, and each stale item was pushed once. The rebuild cost is therefore $O(1)$ amortized per write, as long as the store still holds a constant share of its peak $n$. The amortized bounds in the table need the same condition. After a large cleanup the dict keeps its old size until a later write resizes it, and each rebuild until then scans $O(n)$ slots. One single call can still take $O(n)$ when it triggers the rebuild. Right after a large cleanup the heap can exceed that bound, and the next write or successful delete restores it. In `ConcurrentTimedStore`, the calls `remove_expired`, `len` and `stored_count` also visit all $p$ parts.

**Variants:**

1. **Print at most once in 10 seconds:** `PrintDeduper` is a timed cache with one fixed life, where only the presence of the key matters. The check and the mark must be one step. With a `get` followed by a `put`, two threads can both see that the key is absent, and both print. The class therefore holds its own lock around both calls. It prints after it gives up the lock, so slow output delays nobody else. All windows are equally long, so the oldest key always expires first. Each call can free the old keys in constant amortized time, and no sidecar is needed. A call that prints nothing must not touch the mark. Otherwise a key that is asked for every second would not print again while those calls go on.
2. **One time to live for the whole cache:** All lives are equally long and the clock never goes backwards, so the order of writing is also the order of expiry. `SharedExpiryCache` keeps its entries in an `OrderedDict` with the oldest write in front. The sweep removes entries from the front and stops at the first live one. A rewritten key must move to the end, because an `OrderedDict` leaves it in its old place. This needs neither a scan nor a heap, and that is why the first clarifying question matters.
3. **Sidecar:** `PeriodicTask` waits on an event with a timeout, so `stop` wakes it at once. The cleanup is `PeriodicTask(lambda: cache.delete_expired(time.monotonic()), 30)`. An exception from the action ends the thread, so a production version must catch it, log it and raise an alert. The sidecar here is a thread, because another process cannot reach into the memory of this one. With a shared store such as Redis it could be a separate process. The wait starts after each call, so the real period is the interval plus the time of one sweep.
4. **Less waiting:** `ConcurrentTimedCache` holds several independent caches, each with its own lock, and `concurrency` is the number of these parts. The hash of a key picks the part. A sweep locks one part at a time, so callers of the other parts go on. No method holds two locks at once, so the parts cannot deadlock with each other. The code hashes the tuple `(key,)`, because small ints hash to themselves in CPython. With 16 parts, the keys 0, 16, 32 and so on would otherwise all share one lock. I measured sweeps over one million live entries in processor time. They held the single lock for about 26 to 40 milliseconds. With 16 parts, the longest hold of a sweep had a median of 7 to 10 milliseconds. The 16 parts together took about three to four times as long as the single scan, so the split shortens the wait and adds total work. I did not look into the cause.
5. **No expiry, many threads:** `KeyValueStore` is one lock around a dict. The solution shown with the Nov 2025 report has the same form. Two details of that report fall short. It uses one global lock although the candidate describes a fine-grained one. Its demo runs only 10 writes on 10 different keys, so it covers neither the 1000 operations nor the writes to a shared key that the report itself asks for.
6. **Practice store:** `TimedKeyValueStore` adds a permanent entry, `update`, `delete` and a bounded cleanup.
   - **Cleanup:** `get` also removes the expired entry that it finds. A min-heap of `(deadline, ticket, key)` drives `remove_expired(limit)`, so it pops only items that are due. A rewrite or a delete leaves an old item in the heap. Each write gets a unique ticket, and a heap item counts only if its ticket matches the entry in the dict. When more than half of the heap is stale, the code rebuilds it from the dict. The limit keeps each hold of the lock short. Stale items do not count toward the limit, so a call can pop more items than it frees.
   - **Background cleanup:** `PeriodicCleaner` frees small batches and gives up the lock between them.
   - **Capacity:** `BoundedTimedStore` keeps its entries in an `OrderedDict` ordered by last use. A new key that finds no free slot first purges expired entries. It evicts the least recently used key only when the purge freed nothing. A `get` now changes the order, so it is a write as well.
   - **Less waiting:** `ConcurrentTimedStore` splits the keys in the same way as Variant 4.

**Follow-ups:**

1. **How does cleanup on read compare with eager or background cleanup?** A check on read costs constant time and looks only at the requested key. It keeps the answers correct, but a key that nobody reads stays in memory. If `get` also frees what it finds, it helps a little, and the hot path becomes a write. Eager cleanup frees each entry as soon as it expires. A thread then sleeps until the earliest expiry time, which needs a heap or a timer per entry, and no reader can see the difference. Background cleanup frees unread keys too. It costs work for each sweep, and expired entries stay until it runs. A periodic scan is the shortest code. A heap finds due entries directly and adds $O(\log n)$ per write. A sample of random keys is cheap and approximate. I use the check on read for correctness and a sidecar for memory.
2. **What happens when the machine goes down?** The content is gone, because it lives in the memory of one process. I first ask whether that matters. If the cache is a copy of a database, losing it costs speed and no data. There are three tools, and they can be combined.
   - **Warm rebuild:** The server starts empty and loads the most used keys before it takes traffic. Concurrent misses on one key share a single database read, so the restart does not flood the database.
   - **Replication:** A second server holds a copy and takes over. Copying after the reply is fast, but the last writes can be lost. Waiting for the copy is safer and makes each `put` slower.
   - **Persistence:** The server writes a snapshot and a log of later writes to disk. Flushing the log on every write makes each `put` wait for the disk. Flushing once per second can lose about the last second. The file must store expiry as wall clock time, because a monotonic clock has no meaning after a restart. Entries that expired during the outage are dropped on load.
   - **My default:** I would pick a replica for quick failover and a warm rebuild behind it. I would add persistence if a rebuild would overload the database.
   - **For the print variant:** A restarted process forgets what it printed, and it can repeat a key within 10 seconds. I would keep the mark in a shared store with an atomic "set if absent, with expiry", which is `SET key 1 NX EX 10` in Redis. If the process marks first and then crashes, one print is lost. If it prints first and then crashes, the key can print twice. Printing exactly once needs a receiver that recognizes repeated ids.
3. **How can the cache run out of memory?** Let $r$ new keys arrive per second, let each live $T$ seconds, and let a sweep run every $S$ seconds. The cache then holds about $r(T + S)$ entries just before a sweep. Take 10,000 puts per second, a life of 60 seconds and a sweep every 30 seconds. That is $10{,}000 \times 90 = 900{,}000$ entries, and 600,000 of them are live. At 1 KB each they need about 900 MB. Three things can go wrong.
   - **Expired entries pile up:** The sidecar is too slow, runs too rarely or has died. I alert on the time since the last finished sweep.
   - **Live entries are too many:** Traffic grew or lives are too long. No cleanup helps here, so the cache needs a capacity and an eviction rule on `put`.
   - **Entries are too large:** A limit on the count says little about memory. I would limit bytes.
4. **How do you add a capacity, and which entry leaves?** When a new key finds no room, expired entries leave first. Only then does a live entry have to go. The page treats LRU as a topic for discussion. The July 2026 title names LRU next to the timed cache, so I would also be ready to code it. `BoundedTimedStore` has that code.
   - **LRU** removes the key that has gone unused the longest. It suits traffic where recent use predicts the next use, but one long scan over cold keys can push out the popular ones.
   - **LFU** removes the key with the fewest uses. It suits stable popularity, and it needs aging so that old favorites can leave.
   - **Heaviest first** frees the most space per eviction and keeps many small entries. It ignores use, so a popular large entry leaves early. It is neither LRU nor LFU, and x004 covers it.
   - **Ties:** I state one fixed rule, for example that the entry written earliest leaves first.
5. **How do you go from one lock to less waiting?** I start with one lock, because it is easy to show that it is correct. If measurements show waiting, I split the keys into parts as in Variant 4. The sweep then never stops all callers at once. Another way is a sweep in small batches. It copies the keys under the lock, and then it takes the lock once per batch. The copy still grows with $n$, but it is short. One million keys took about 5 milliseconds on one Mac. Each batch must check the expiry times again before it deletes, because a fresh `put` may have come in between.
6. **How do you scale beyond one instance?** I assign keys to servers with consistent hashing, so a new server takes over only a part of the keys. Every server then has its own limit and its own sidecar. Eviction then follows the order within one server and not the global order. A very hot key gets read replicas or a small local cache in front, and I state how stale these may be.
7. **What does clock skew do?** Inside one process, `time.monotonic()` avoids the problem, because a clock correction does not move it. If the sidecar passes a time that is ahead, the sweep frees live entries, which costs extra misses but returns no wrong value. If its time is behind, expired entries only stay longer. Between servers the wall clocks differ, so I would send the remaining life and let the receiver add it to its own clock. The entry then lives longer by the time of the transfer.
8. **How would you improve the validation?** The word can mean two things, so I would ask. For input validation, the store rejects a bad `ttl` before it changes anything. In production I would add limits on key length and value size and a maximum `ttl`. For validating the code, I would replace the 10-write demo with the tests in `test_solution.py`. They check a counter that must reach an exact total, forced overlaps of two calls, and a comparison with a slow reference store.
9. **How would this store work in production?** I would first ask whether an existing cache such as Redis or Caffeine already does the job. If we keep our own, I would add metrics for hit rate, entry count, expired entries not yet freed and lock wait time. I would also spread the expiry times with a small random offset, so that many keys do not expire together and send all their reloads to the database at once. Capacity, crashes and scale are follow-ups 2, 3, 4 and 6.
10. **What does "no data is lost" mean for two `set` calls?** One of them comes last, and its value stays. The other value was replaced, which is what `set` promises. The real danger is `store.set(k, store.get(k) + 1)`. Both calls are safe alone, but two threads can read the same old value and one increment disappears. `update` closes that gap. A compare-and-set loop is the other common answer, and it suits slow functions because no lock is held while they run.
11. **How would you write this in Java?** I would use `ConcurrentHashMap<K, Entry<V>>`, where `Entry` is an immutable pair of value and deadline. `get` is then a comparison and a lookup without a lock, and follow-up 13 explains why it reads the clock first. `compute(key, ...)` gives the atomic update. `deleteExpired(now)` walks over the map and calls `map.remove(key, entry)` for each expired entry, which removes the key only if it still maps to that entry. That protects a fresh write, and no global lock is held. The check uses `equals`. With a plain class this means the same object. With a record it compares the value and the deadline, which is also safe here, because an equal entry has the same passed deadline. It can be slow for large values, so I would use a plain class. I would take time from `System.nanoTime()` and compare differences, because its values can overflow.
12. **Does Python need a lock at all?** With the global interpreter lock, one dict read or write on built-in key types is atomic in CPython. A sequence of steps is not, because a thread switch can fall between them. Check then delete, and read then write, both need a lock. A scan over a dict also fails with a `RuntimeError` when another thread changes its size. Free-threaded builds of Python run threads in parallel, so the explicit lock matters there too.
13. **Would a reader-writer lock help?** It can help when reads are long. A dict lookup is so short that the bookkeeping of the lock often costs more than the lookup. In `TimedCache`, `get` changes nothing, so it could even run without a lock on top of a concurrent map. It must then read the clock before the entry. Suppose it reads the entry first. A fresh `put` can then replace that entry, and the old life can end, before the clock is read. `get` reports a miss although the key had a live value the whole time. The `get` of the practice store can delete an entry, and with a capacity each hit changes the order of use. Those two are not pure reads. I would measure first and try partitions before this lock.
14. **How do you test concurrent code?** I use three layers. A seeded single-thread run compares every result with a slow reference and a fake clock. Forced overlaps pause one thread inside a call and then start another, which makes a given race repeatable. Stress runs with many threads check exact totals. A passing stress run shows only that no failure occurred in those schedules. The argument about the lock is what covers the rest.

**Pitfalls:**

- A correct and tested solution may not be enough. One candidate kept the expiry times in a min-heap, discussed the trade-offs and had passing tests. The result was still a rejection. The feedback praised how the candidate clarified and split up the task. It criticized code that was too long and indirect, and an explanation that was hard to follow. Write the shortest class that works, and explain the steps in the order of the code. Practice this against a timer with one spoken sentence per step.
- When `get` frees nothing, the cache can hold many more entries than there are live keys. Say this before the interviewer does.
- A sweep that checks outside the lock and deletes later can remove a fresh value.
- Using `time.time()` lets a clock correction shorten or extend lives. `time.monotonic()` does not have this problem.
- Using `<` where `<=` belongs keeps an entry alive at its exact expiry time. Test that moment for both `get` and `delete_expired`.
- Testing `if value:` or `if value is None` for a miss breaks stored values such as 0 or `None`.
- Building the print variant from a separate `get` and `put` lets two threads print the same key.
- With a heap, items without a ticket compare their keys on a tie, and keys such as `1` and `"a"` cannot be ordered. A heap item of an old write must also not remove a newer write of the same key.
- The function given to `update` runs under the lock. If it calls the store it can block forever, and if it is slow it delays other callers.
- One lock per key looks attractive, but removing such a lock safely when its key goes away is a hard race of its own. A fixed number of parts avoids it.
- More parts do not make pure Python code faster under the global interpreter lock. I ran 8 reader threads five times on Python 3.14 with that lock enabled. `TimedKeyValueStore` served about 4.2 to 4.8 million reads per second, and `ConcurrentTimedStore` with 16 parts served about 2.4 to 3.2 million. A repeat under heavier load gave 2.0 against 1.3 to 1.4 million. One part gave about the same speed as 16 parts, so the extra hash and call are the cost, and the split saved nothing.

**How to say it in the interview:** Keep one sentence per step, and write the code in the same order.

1. "Does the whole cache share one expiry time, or does each entry have its own? I will use one per entry, and an entry is gone at exactly its expiry time."
2. "I store each value with its expiry time in a dict, and `put` overwrites both."
3. "`get` checks only its own entry against the clock, so the hot path stays constant."
4. "`get` frees nothing, so expired entries stay in memory until the sidecar calls `delete_expired`. Memory can exceed the number of live keys, and I accept that for now."
5. "`delete_expired` scans the dict, collects the expired keys and deletes them, all under the same lock as the other methods."
6. "Now a dry run: `a` lives for 10 seconds. At 9 I get the value, at 10 I get a miss, and the sweep at 10 frees one entry."
7. "I test an overwritten key, the exact expiry time, a stored `None`, a sweep with nothing to free, and many threads at once."
8. "If the sweep holds the lock too long, I split the keys into parts. If all lives are equal, I keep the entries in write order and the sweep stops at the first live one."
9. "For production I would talk about a memory limit, an alert on a stuck sidecar, and a replica with a warm rebuild after a crash."
