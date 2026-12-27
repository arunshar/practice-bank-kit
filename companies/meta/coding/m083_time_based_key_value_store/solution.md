# m083 solution: Key-value store with timestamped reads

Only the title was reported. This solution covers the standard public problem and our own variants.

**Clarifying questions:**

- Do write times for one key arrive in order, and can two writes share a timestamp?
- Does a read at the exact write time see that write?
- What should a read return when nothing was written yet, and can a stored value be empty?
- Is one key likely to hold most of the history?
- Do I need deletes, late writes or a limit on memory?

**Brute force:** Append every write to one log. For a read, scan the log and keep the matching write with the largest time that is not after the query. A write costs $O(1)$ and a read costs $O(N)$, where $N$ is the number of writes in the store. With $10^5$ writes and $10^5$ reads, this is about $10^{10}$ steps.

**Optimal approach:** Keep a dictionary from each key to its own history. The history is two parallel lists, one with times and one with values. Writes for a key arrive in time order, so an append keeps the times sorted without any sorting work.

A read then asks how many times are less than or equal to the query time. `bisect_right` answers that with a binary search. If the count is $c$, the answer sits at index $c - 1$. If the count is 0, the read came before the first write and the answer is the empty string.

A write at the same time as the last one overwrites the last value. The times in a history are therefore strictly increasing, and each time has one value.

**Why it is optimal:** A write must store its data, so $O(1)$ expected time per write cannot be improved by more than a constant factor. For reads, take a method that only compares the query time with stored times. A history of $n$ writes with different values has $n + 1$ possible answers, because "no write yet" also counts. A decision tree with yes or no comparisons needs depth at least $\lceil \log_2(n + 1) \rceil$ to separate them. Binary search matches this bound up to a constant. The bound covers comparison methods only, and follow-up 6 describes other methods.

**Complexity:** Let $n$ be the number of writes for the key. String hashing and comparison are treated as constant because keys are at most 100 characters.

| Operation | Time | Notes |
|---|---|---|
| `TimeMap.set` | $O(1)$ expected and amortized | one hash lookup and one append |
| `TimeMap.get` | $O(\log n)$ expected | one hash lookup and one binary search |
| Space | $O(N)$ | one entry per distinct key and time |

**Variants:**

1. **Late writes:** Find the position with `bisect_left`. Replace the value when the time already exists there, and insert otherwise. The search is $O(\log n)$, but the list insert moves up to $n$ entries, so a write costs $O(n)$ in the worst case. An insert at the end is still cheap.
2. **Deletes:** Store the delete as an event whose value is `None`, which is often called a tombstone. A read that lands on it returns the empty string. Removing the older entries would break reads about earlier times.
3. **History:** Two binary searches find the ends of the range. The cost is $O(\log n + r)$ for $r$ returned events.
4. **Point-in-time view:** Run one lookup per key. With $K$ keys the cost is $O(K \log n)$, where $n$ is the longest history.
5. **Retention:** For each key, keep the last event at or before the cutoff, because it still answers a read at the cutoff. Everything in front of it can go. If that last event is a delete from before the cutoff, it can go too, because an absent event means the same thing. The cost is $O(K \log n + E)$, where $E$ is the number of stored events in the histories that shrink.

**Follow-ups:**

1. **Threads:** Start with one lock around each operation, because it is easy to prove correct. If the lock becomes a bottleneck, use one lock per group of keys. The two lists must change together, so a reader without a lock could see a new time before its value. A `snapshot` or `drop_before` touches all keys, so it must take every group lock in a fixed order.
2. **Many late writes:** The list insert becomes the slow step. A balanced search tree or a skip list per key gives $O(\log n)$ expected or worst-case inserts, depending on the structure. Another option is a small buffer of recent late writes that is sorted and merged into the main list from time to time. Reads then check both places and take the later event.
3. **History on disk:** Use a log-structured merge tree with the sort key (key, timestamp descending). New writes go to a write-ahead log and to a sorted table in memory, which is later flushed to sorted files. A read seeks to (key, query time) and takes the first entry for that key. Compaction applies the retention rule from variant 5.
4. **Many machines:** Partition by a hash of the key, so one key's history stays together and a read goes to one partition. Replicas can serve reads of a hot key when slightly old data is acceptable. For a key with too many writes, split its history into time ranges. A read then goes to the range that contains its time, and it may need the last event of the range before it.
5. **Clocks:** Client clocks can disagree, so a write that happened later may carry an earlier time and become hidden. The server can assign the time, or a hybrid logical clock can keep cause before effect. Ties between machines need a fixed rule, such as a sequence number or a node id. Reads near the current time can also change when a late write arrives, so a stable read should use a time slightly in the past.
6. **Faster reads:** Most real reads ask for the newest value, so check the last entry first and answer in $O(1)$. For integer times from a range of size $U$, a van Emde Boas tree answers in $O(\log \log U)$. It is much harder to write, and the gain over about 17 comparisons for $10^5$ entries is usually small.

**Pitfalls:**

- `bisect_left` on the read path misses a write at exactly the query time.
- Index $c - 1$ becomes $-1$ when the count is 0, and Python then returns the newest value without an error.
- Some solutions store `(time, value)` pairs and search for `(timestamp, "")`. That search misses an exact match, because `""` sorts before every other string.
- A `defaultdict` creates an entry when a read names an unknown key, so reads would use more memory over time.
- The order rule belongs to each key. A single global check would reject valid writes to another key.
- Retention must keep the last event at or before the cutoff. Dropping every event before the cutoff loses the live value.

**How to say it in the interview:**

1. "I will confirm the rules first: a read at the write time sees the write, and a missing value returns an empty string."
2. "The simple version scans all writes for each read. That is linear, and it is too slow for a key with a long history."
3. "Writes for a key arrive in time order, so each key's list is already sorted. I can append on write and binary search on read."
4. "I will write it with two lists per key. I count the times that are at most the query time and return the value just before that position."
5. "Now I will trace a read before the first write, a read at an exact time, a read between two writes, and two writes at one time."
6. "A write is constant time and a read is logarithmic. If writes can come late, I insert by position, and I would move to a tree if that happens often."
