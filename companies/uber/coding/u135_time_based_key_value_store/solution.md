# u135: Solution

**Clarifying questions:**

- Do the write times of one key strictly increase? The source says yes, and this decides the data structure.
- Does a read at the exact write time see that write? The source says yes, because it asks for the largest time at or before the query.
- What does a read return when nothing was written yet? The source asks for an empty string.
- Is one key likely to hold most of the history?
- Will late writes or deletes come later? If so, I keep the search separate from the way I insert.

**Brute force:** Append every write to one log. For a read, scan the log and keep the matching write with the largest time that is not after the query. A write costs $O(1)$ and a read costs $O(N)$, where $N$ is the number of writes in the store. With $10^5$ writes and then $10^5$ reads, this is $10^{10}$ steps.

**Optimal approach:** Keep a dictionary from each key to its own history. A history is two parallel lists, one with times and one with values. The write times of a key increase, so an append keeps the times sorted.

A read asks how many times are less than or equal to the query time. I write this search by hand:

- `low` and `high` mark the part that is still unknown. Every entry before `low` is at or before the query time. Every entry from `high` onward is after it.
- Look at the middle entry. If it is at or before the query time, set `low` to the position after it. Otherwise set `high` to the middle.
- Stop when `low` equals `high`. That number is the count.

If the count is $c$, the answer is at index $c - 1$. If the count is 0, the read came before the first write, and the answer is the empty string.

For the source example, the times after both writes are `[1, 4]`. The counts for the query times 1, 3, 4 and 5 are 1, 1, 2 and 2.

**Why it is optimal:** A write costs $O(1)$ amortized, which cannot be improved by more than a constant factor. For reads, take a method that only compares the query time with stored times. A history of $n$ writes with different values has $n + 1$ possible answers, because "no write yet" also counts. A decision tree with yes or no comparisons therefore needs depth of at least $\lceil \log_2(n + 1) \rceil$. The search above matches this bound up to a constant factor. The bound covers comparison methods only.

**Complexity:** Let $n$ be the number of events of the key and $K$ the number of keys. Hashing and comparing a key costs time in its length. I count this as constant, because keys have at most 100 characters.

| Operation | Time |
|---|---|
| `TimeMap.set` | $O(1)$ expected and amortized |
| `TimeMap.get` | $O(\log n)$ expected |
| `VersionedStore.set` and `delete` | $O(n)$ worst case, because the list insert moves entries |
| `VersionedStore.get` | $O(\log n)$ expected |
| `history` | $O(\log n + r)$ expected for $r$ returned events |
| `drop_before` | $O(K \log n + E)$, where $n$ is the longest history and $E$ is the number of events in the histories that shrink |

The space is $O(N)$ entries for $N$ stored events, plus the text of the keys and values.

**Variants:**

1. **Late writes:** Appending no longer keeps the list sorted. Find the position with the same search. If the event just before that position has the same time, replace its value. Otherwise insert there. The search takes $O(\log n)$, but the insert can move $n$ entries. An ordered map per key makes both steps $O(\log n)$. In Java that is a `TreeMap`, and `floorEntry(timestamp)` answers the read. Python has no ordered map in its standard library, so the code uses the sorted list.
2. **Deletes:** Store the delete as an event whose value is `None`, which is often called a tombstone. A read that lands on it returns the empty string. Removing older entries would break reads about earlier times.
3. **History:** Two searches find the ends of the range, and a slice returns it. Times are integers, so the events before `start` are exactly those up to `start - 1`.
4. **Retention:** For each key, keep the last event at or before the cutoff, because it still answers a read at the cutoff. Everything in front of it can go. If that last event is a delete from before the cutoff, it can go too, because a missing event means the same thing.

**Follow-ups:**

1. **The search by hand:** The guarantee is the two-part invariant above. The unknown part shrinks in every step. `low` moves past the middle, or `high` moves down to the middle, and the middle is below `high`. So the loop ends, and at that point every entry is classified.
2. **Threads:** Start with one lock around each operation, because it is easy to reason about. If the lock becomes a bottleneck, use one lock per group of keys. The two lists must change together, or a reader without a lock could see a new time before its value. `drop_before` touches all keys, so it must take every group lock in a fixed order.
3. **Many late writes:** The list insert becomes the slow step. A balanced search tree gives $O(\log n)$ inserts, and a skip list gives the same bound in expectation. Another option is a small sorted buffer of recent late writes that is merged into the main list from time to time. A read then checks both places and takes the later event.
4. **History on disk:** Use a log-structured merge tree with the sort key (key, timestamp descending). New writes go to a log on disk and to a sorted table in memory, which is later written out as a sorted file. A read seeks to (key, query time) and takes the first entry of that key. It must do this in every file that may hold the key, so files are merged in the background.
5. **Many machines:** Partition by a hash of the key, so that the history of one key stays together. Replicas can serve reads of a busy key when slightly old data is acceptable. For a key with too many writes, split its history into time ranges. A read then goes to the range that holds its time, and it may need the last event of an earlier range.
6. **Reads of the newest value:** Compare the query time with the last stored time first. If it is not earlier, return the last value at once. This takes $O(1)$ expected time, and all other reads keep the search.

**Pitfalls:**

- Using `<` in the search misses a write at exactly the query time.
- With a count of 0, the index $c - 1$ becomes $-1$. Python then returns the newest value without an error.
- Starting with `high = len(times) - 1` in this form of the loop never counts the last entry.
- Searching a list of `(time, value)` pairs for `(timestamp, "")` misses an exact match, because the empty string sorts before every other string.
- A `defaultdict` creates an entry when a read names an unknown key, so reads would use more and more memory.
- The order rule belongs to each key. One global check would reject valid writes to another key.
- Retention must keep the last event at or before the cutoff. Dropping every event before the cutoff loses the live value.

**How to say it in the interview:**

1. "A read returns the value of the latest write at or before the query time, and an empty string when there is none."
2. "Scanning all writes for each read is linear. That is too slow for a key with a long history."
3. "Write times per key only go up, so each key's list is already sorted. I append on a write and binary search on a read."
4. "I will write the search myself. Everything before low is at or before the query time, and everything from high onward is after it."
5. "I test a read before the first write, a read at an exact time, a read between two writes, and an unknown key."
6. "If writes can arrive late, appending breaks the order. Then each key gets an ordered map in place of its list, and the read stays logarithmic."
