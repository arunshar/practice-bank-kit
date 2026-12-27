# c012: Solution

**Clarifying questions:**

- What type are the keys, and roughly how many different keys will there be?
- Does the returned number include the current call? The source says yes.
- Must the number be exact for every caller, or is this telemetry where a small error is fine?
- How many threads call it, and do they mostly hit one hot key or many keys?
- Must counts survive a crash or a restart?
- Can a client retry a request, and must the retry count once?

**Brute force:** Append every key to a log and scan the log on each call. After $n$ calls, one more call costs $O(n)$ comparisons, so $n$ calls cost $O(n^2)$. The log takes $O(n)$ space even when there is only one key. The tests use this version as the reference answer.

**Optimal approach:** Keep a hash map from key to integer. One call reads the old count, adds one, stores the result and returns it.

The key insight for threads is that these steps must act as one indivisible step. Suppose two threads both read 4. Both then store 5 and both return 5, so one call is lost. A lock around the read, the add, the store and the choice of return value fixes this. The return value matters as much as the store. If a thread unlocks and then reads the map again to get its answer, it can return a number that belongs to another call.

**Why it is optimal:**

- **Time:** Any method must do at least a constant amount of work per call, and the hash map does expected constant work besides hashing the key. For a text key of length $L$, hashing and comparing cost $O(L)$. An exact counter must also read the whole key in the worst case, because two keys may differ only in a character that it skipped.
- **Space:** An exact counter must remember which keys it has seen, because `peek(k)` tells a seen key from a new one. If the keys come from a universe of $U$ values and $d$ of them were seen, the state must tell apart $\binom{U}{d}$ possible sets. That needs at least $\log_2 \binom{U}{d}$ bits, so memory must grow with the number of different keys as long as $d \le U/2$. The hash map stores $O(d)$ entries.
- **Concurrency:** Calls on one key return 1, 2, 3 and so on with no repeats, so each answer depends on all earlier calls on that key. These calls need a single order. Calls on different keys have no such link, and variant 2 uses that freedom.

**Complexity:** Let $d$ be the number of different keys.

| Class | Time per call | Space |
|---|---|---|
| `KeyCallCounter` | $O(1)$ expected plus hashing | $O(d)$ |
| `ThreadSafeKeyCallCounter` | the same, plus the wait for one lock | $O(d)$ |
| `ConcurrentKeyCallCounter` with $s$ parts | the same, plus the wait for one of $s$ locks | $O(d + s)$ |
| `SharedKeyCallCounter` | $O(\log d)$ index steps, or $O(\log d + \log r)$ with a request id, plus one durable commit | $O(d + r)$ for $r$ stored request ids |
| `EstimatingKeyCallCounter` with $t$ threads | $O(1)$ expected, amortized | $O(d + t \cdot \text{max\_held})$ |

An insert that makes the hash map grow costs $O(d)$ once in a while, so the constant bound for a map insert is also amortized.

**Variants:**

- **Variant 1, one lock:** One mutex guards the whole map. It is short and easy to check, so write it first.
- **Variant 2, striped locks:** The keys are split over $s$ parts by hash. Each part owns its own map and its own lock. Calls on keys in different parts do not wait for each other. Calls on one hot key still wait for each other, because they all land in one part.
- **Variant 3, several applications:** The state lives in a SQLite file on the host. `BEGIN IMMEDIATE` takes the write lock before the first read, so the whole call is one transaction across processes. The request id and its answer are saved in the same transaction as the count.
- **Variant 4, approximate:** Each thread counts in its own buffer, and it adds the buffer to the shared map when it holds more than `max_held` calls. The estimate is never too high. With $t$ recording threads it is low by at most $t \cdot \text{max\_held}$. A thread that ends without a flush loses what it held, so call `flush()` before the thread ends.

**Follow-ups:**

1. **Which synchronization options exist, and what do they cost?**

   | Option | Good at | Cost |
   |---|---|---|
   | One mutex | simple code and easy proof | every call waits in one line |
   | Striped locks | many different keys | more memory, and no help for one hot key |
   | One lock per key | the finest split | the map of locks also needs protection for inserts |
   | Atomic counters plus a lock for inserts | counts on existing keys run without an exclusive lock | the lookup must still be safe against a resize |
   | A concurrent map | least code when the language has one | the read, add and store must be one map operation |

   In Java, the last row means `merge` or `compute` on `ConcurrentHashMap`. A `get` followed by a `put` is still a race. In standard CPython, the global interpreter lock lets one thread run Python code at a time. Striping therefore gains little for such a short critical section, and the lock is still needed for correctness.

2. **When do I use a mutex, a read-write lock or atomics?** Every call here writes, so a plain read-write lock around the map gives no parallel work. It helps only when the count itself is atomic. Then the shared side covers the lookup, and the exclusive side covers the first insert of a key. This C++17 version compiles with no warnings under `-Wall -Wextra`. A small stress run with ThreadSanitizer reported no race.

   ```cpp
   class AtomicKeyCallCounter {
   public:
       std::uint64_t count(const std::string& key) {
           {
               std::shared_lock<std::shared_mutex> read(mutex_);
               auto it = counts_.find(key);
               if (it != counts_.end())
                   return it->second.fetch_add(1, std::memory_order_relaxed) + 1;
           }
           std::unique_lock<std::shared_mutex> write(mutex_);
           // Another thread may have inserted the key between the two locks.
           // try_emplace then leaves that entry alone, and we add to it.
           auto it = counts_.try_emplace(key, 0).first;
           return it->second.fetch_add(1, std::memory_order_relaxed) + 1;
       }

   private:
       std::shared_mutex mutex_;
       std::unordered_map<std::string, std::atomic<std::uint64_t>> counts_;
   };
   ```

   `fetch_add` returns the old value, so the code adds one to it. Relaxed order is enough because the number is not used to publish other data. All atomic updates of one variable still have a single order, so no two calls get the same number.

3. **How does one hot key compare with many keys?** I would measure it, because the result can surprise. This run used C++17 with `-O2` on a Mac with 14 cores, 400,000 calls per thread, 64 stripes and the median of five runs. The unit is million calls per second for all threads together.

   | Version | 1 key, 1 thread | 1 key, 8 threads | 10,000 keys, 1 thread | 10,000 keys, 8 threads |
   |---|---|---|---|---|
   | One mutex | 94.4 | 30.1 | 30.7 | 8.1 |
   | 64 stripes | 71.0 | 24.8 | 28.1 | 18.8 |
   | Read-write lock plus atomics | 55.3 | 17.1 | 23.6 | 5.4 |

   In this run, striping was more than twice as fast as one mutex for many keys at 8 threads, and it did not help the hot key. The version with atomics was the slowest at 8 threads. A likely reason is that taking the shared side also writes to a shared word, so the cores still pass one cache line around. Eight threads were slower than one thread in every row. This loop does nothing but count, so it shows the worst contention. Real callers do other work between calls, and the numbers will differ on another machine.

4. **How do several applications share the counter?** A lock inside one process means nothing to another process, so one shared authority is needed. There are three common choices.

   - **Local daemon:** One process owns the map, and the applications call it over a Unix domain socket. The owner can handle requests one by one, so the counts are exact. A crash of one client cannot damage the map. The cost is a round trip per call, and the daemon must be restarted and watched.
   - **Shared memory:** The map sits in a shared segment, with atomics or process-shared locks. This avoids the round trip. It is also the hardest to get right, because a process can die while it holds a lock or while it changes the map. On Linux, a robust mutex reports the dead owner, and then the code must repair the data. The map also needs a fixed layout with offsets, because pointers differ between processes.
   - **Embedded store:** SQLite on a local disk gives locks between processes, atomic commits and recovery. Each count pays for a durable commit, and one writer runs at a time.

   I would start with the daemon when latency of a local round trip is fine, and with the embedded store when durability matters more than speed. I would use shared memory only when measurements demand it. `SharedKeyCallCounter` implements the embedded store because it can be tested with real processes.

5. **Exact or approximate?** An exact number for each caller needs one authority per key, and calls on that key take turns. If the caller only wants totals for a dashboard, `record` can return nothing. Then each thread or process keeps a local buffer and merges it from time to time. The number is a little old, and the error has a known bound.

6. **What about crashes and restarts?** The in-memory versions start again from zero. The SQLite version keeps every committed call. If a process dies before the commit, the count is rolled back. If it dies after the commit but before the caller sees the answer, the call counts although nobody saw it. A power cut is a harder case. The code sets `synchronous = FULL`, but on macOS SQLite also needs `PRAGMA fullfsync = 1` to push the data out of the drive's own cache. A daemon can write a log before it answers. It can group many calls into one disk flush, and it can take snapshots to keep the log short.

7. **What about duplicate requests?** The client puts a unique id on each request and uses the same id for a retry. The server stores the id with the answer in the same transaction as the count. A repeat finds the id and returns the first answer. The table of ids grows, so delete ids that are older than the longest retry period. A retry that comes after that period is counted again.

8. **What if the keys never stop growing?** An exact counter for all keys needs memory that grows with them, as shown above. I would ask whether old keys can expire, for example with counts per day. If only the frequent keys matter, a Count-Min sketch or the Space-Saving method uses fixed memory. Both give approximate counts.

**Pitfalls:**

- Two separately safe steps do not make a safe pair. A `get` and then a `put` can lose a call even on a concurrent map.
- The returned number must be computed inside the lock. A second read after the unlock can return another caller's number.
- Several locks over one shared map are wrong, because an insert can resize the whole map. Each stripe needs its own map.
- A lock per key that is created on demand has its own race. Two threads can each create a lock for the same new key.
- In C++ and Java, a signed hash can make the modulo negative. Use an unsigned hash there. Python's `%` stays in range.
- In SQLite, a plain `BEGIN` with a read first can fail with a "database is locked" error when two processes both try to write. `BEGIN IMMEDIATE` avoids this upgrade.
- SQLite relies on file locks, so keep the file on a local disk. Open the file after a `fork`, because a connection must not cross it.
- A quick thread test can pass on broken code, because the race window is small. The tests here use a key whose hash gives up the processor, and they slow down each SQL statement, so that a missing lock shows up.

**How to say it in the interview:**

1. "Each call raises the count for its key and returns the new count. I will ask about key type, exactness, thread count and restarts."
2. "For one thread I use a hash map. Each call takes expected constant time." Then write it and run the short example.
3. "With threads, the read, the add, the store and the return value must be one step. I start with one lock because it is easy to prove correct."
4. "My test starts many threads on one key. The N answers must be exactly 1 to N, with no gap and no repeat."
5. "If a profile shows waiting on many keys, I split the map into stripes. That does not help one hot key. For a hot key I would ask whether approximate counts are enough."
6. "Across applications I need one authority. I would choose a local daemon or an embedded store, and then I would cover crashes, durability and request ids for retries."
