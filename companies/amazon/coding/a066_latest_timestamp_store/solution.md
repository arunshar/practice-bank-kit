# a066: solution

**Clarifying questions:**

1. If two writes to one key have equal timestamps, which one wins? I assume that the later call wins.
2. What should `get` return for a key that was never written? I assume `None`.
3. Can timestamps arrive out of order? I assume that they can, and this is the point that makes the problem more than a plain dictionary.
4. Does any read ask about a past time? The prompt says no, so I do not need to keep old values.
5. Are timestamps integers? I assume that they are.

**Brute force:** Append every write to one list, and let `get` scan the list for the largest timestamp of its key. With $N$ writes, `set` takes amortized $O(1)$ time, `get` takes $O(N)$ time, and the space is $O(N)$. The tests use this version as the reference.

**Optimal approach:** Keep one pair for each key: the largest timestamp seen so far and its value. The key insight is that a write can never matter again once a newer write to the same key has arrived. Later calls only compare against the largest timestamp, so everything older can be dropped.

- `set` looks up the pair. If the new timestamp is smaller, it returns without a change. If the timestamps are equal, it follows the tie rule. Otherwise it stores the new pair.
- `get` returns the value in the pair, or the default when the key has no pair.

The invariant is short. After every call, the pair for a key holds the largest timestamp written to that key, together with the value that the tie rule picks. The first write creates it, and each case of `set` keeps it true.

Here is a hand check on the first example. `set(5, "a", "x")` stores `(5, "x")`. `set(3, "a", "y")` sees $3 < 5$ and changes nothing. `set(9, "a", "z")` sees $9 > 5$ and stores `(9, "z")`, so `get("a")` returns `"z"`.

**Why it is optimal:** Every call must do at least constant work, so expected $O(1)$ time cannot be improved by more than a constant factor. The space has the same kind of argument.

- **The values are needed:** Any of the $K$ keys may be read next, so the store must be able to produce $K$ independent values.
- **The timestamps are needed:** Suppose that two histories leave the same value with largest timestamps $t_1 < t_2$. A new write with a different value at time $t_2$ and the rule "the earlier call wins" must replace the value in the first history and must not replace it in the second. Under the rule "the later call wins", a write at time $t_1$ separates them in the same way. A correct store therefore has to tell the two histories apart.

One value and one timestamp for each key are both necessary and enough.

**Complexity:** Let $K$ be the number of distinct keys and $n$ the number of stored versions of one key. Hash costs are expected, and a hash map write is also amortized because the table sometimes resizes.

| Class | `set` | `get` | Other | Space |
|---|---|---|---|---|
| `LatestStore` | $O(1)$ | $O(1)$ | none | $O(K)$ |
| `HistoryStore` | $O(\log n)$ amortized at the end, $O(n)$ for a late write | $O(1)$ | `get_at` is $O(\log n)$ | all distinct versions |
| `DeletableStore` | $O(1)$ | $O(1)$ | `delete` is $O(1)$ | live and deleted keys |

**Variants:**

1. **The earlier call wins a tie:** Only the comparison changes. The store replaces the pair when the new timestamp is strictly larger, where the default also replaces it on equality.
2. **Reads at a past time:** Old versions now matter, so `HistoryStore` keeps a sorted list of timestamps for each key and a parallel list of values. `get_at` uses `bisect_right` to count the writes at or before the given time, and the answer is the last of them. A count of zero needs its own test, because index `-1` would read the newest value. A late write shifts list elements, which costs $O(n)$. If late writes are common and one key has very many versions, a balanced search tree makes both operations $O(\log n)$. LeetCode 981 is this variant with increasing timestamps.
3. **Deletes with timestamps:** `DeletableStore` keeps a marker with the time of the delete, which is often called a tombstone. If the code removed the pair instead, a late write from before the delete would find no pair and would bring the key back.

**Follow-ups:**

1. **Threads:** `set` reads the pair, compares and then writes. Two threads can both read the old pair, and the older write can then land last and overwrite the newer one. The fix is to hold a lock over the whole read, compare and write. If one lock becomes a bottleneck, I split the keys over several locks by hash. In Java, `ConcurrentHashMap.compute` runs the update atomically for one key. The global interpreter lock in Python does not protect the three steps together.
2. **Replicas:** With distinct timestamps, the result is the maximum, and the maximum does not depend on the order of arrival. All replicas that see the same writes agree. A tie breaks this property, because "the later call wins" depends on the arrival order. I would compare pairs `(timestamp, writer_id)`, where each writer never reuses a timestamp for one key, so that every replica picks the same winner. This is the last-writer-wins rule, and it silently drops one of two concurrent writes. If both writes must survive, the store needs version vectors or another merge rule.
3. **Broken clock:** A timestamp far in the future blocks every correct write to that key until real time catches up. The server can reject a timestamp that is ahead of its own clock by more than an agreed bound, and it can count the rejections and raise an alarm. A repair needs an administrative overwrite, because an ordinary write loses the comparison. A sequence number from the server avoids the problem if the callers do not need their own times.
4. **More keys than one machine can hold:** I partition by a hash of the key. Each operation touches one key, so it still goes to one partition. Consistent hashing limits how many keys move when a machine joins. For durability, each partition appends its writes to a log before it answers, and replaying the log is safe because a repeated or late write cannot replace a newer one.
5. **Forgetting deleted keys:** A marker can go once no write older than the delete can still arrive. If the system guarantees a maximum delay $D$ and rejects anything older, a marker can be removed $D$ after its timestamp. Without such a bound, removing it risks bringing the key back.

**Pitfalls:**

- A plain `d[key] = value` returns the last write that arrived, which is wrong for late writes.
- A default timestamp such as `-1` or `0` for a new key loses valid writes when timestamps can be negative or zero. The code tests for a missing pair instead.
- `if value:` or `if pair[1]:` treats `0`, an empty string and `None` as missing.
- One global maximum timestamp is wrong, because each key has its own.
- Storing the full history uses memory that the base question does not need.
- A heap for each key also works, but it keeps old writes and makes `set` $O(\log n)$ for no benefit.
- A NaN timestamp makes every comparison false. The integer check rejects it.

**How to say it in the interview:**

1. "Before I code, I would like to settle three points: ties, missing keys and whether timestamps can arrive out of order."
2. "The simple version keeps every write and scans on a read. That read is linear in the number of writes."
3. "A read only needs the newest write, so I keep one timestamp and one value for each key in a hash map."
4. "On a write, I ignore an older timestamp. On an equal one, the later call wins, as we agreed."
5. "I will trace writes at times 5, 3 and 9 for one key, then an equal timestamp, a second key and a missing key."
6. "Both operations take expected constant time, and the space grows with the number of keys. If you want reads at a past time, I would keep a sorted list for each key and use binary search."

The report says that behavioral questions came first, so prepare one Ownership story and one challenge story, and expect less time for the code. The source suggests practicing this in 10 minutes.
