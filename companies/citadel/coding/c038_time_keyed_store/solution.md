# c038: Solution

The source points to a hash map and a binary search over the sorted timestamps of each key. Everything else here is written for this bank. The source shows no example, so there is no source example to check.

**Clarifying questions:**

- Do the timestamps for one key arrive in order, and can two writes share a timestamp? This decides whether a write is a plain append.
- What should a read return when nothing matches, and can a stored value be empty?
- Is a write at time $t$ visible to a read at time $t$? The phrase "at or before" says yes.
- What is the mix of reads and writes, and do most reads ask for the current value?
- Are deletes needed, and may old history ever be thrown away?

**Brute force:** Append every write to one list. A read scans the list and keeps the matching record with the largest time that is not after the query. Let $n$ be the number of records. A write costs $O(1)$ amortized, and a read costs $O(n)$. With 100,000 writes and 100,000 reads, that is about $10^{10}$ steps.

**Optimal approach:** Keep a hash map from each key to its own history. A history is two parallel lists, one for times and one for values, sorted by time.

- The key insight is that the arrival order already sorts the times, so a write only appends to the end. No sorting step is needed.
- On a sorted list, the test "time is at or before the query" is true for a first block of records and false for the rest. A read needs the last record of the true block.
- Binary search finds the size $c$ of that block. If $c = 0$, the answer is the default. Otherwise it is `values[c - 1]`.
- The search keeps one invariant. Everything left of `low` is at or before the query, and everything from `high` on is after it. The loop stops when the two meet.
- The library call `bisect_right(times, timestamp)` returns the same $c$. The code writes the loop out, because an interviewer may ask for it.

**Why it is optimal:** Take one key with $m$ records. A read has $m + 1$ possible outcomes, one for each record and one for no match. An algorithm that learns about the times only through two-way comparisons with the query needs at least $\lceil \log_2(m+1) \rceil$ of them in the worst case, because $q$ comparisons separate at most $2^q$ outcomes. Binary search matches this bound. The bound covers the comparison model only, and structures that use the bits of an integer can do better in theory. The space is also needed in general. Every stored value is the answer to a read at its own time, so the store cannot drop any of them.

**Complexity:** Let $m$ be the number of records under the key and $n$ the number in the whole store. Hashing a key is counted as $O(1)$ expected time.

| Operation | Time | Extra memory |
|---|---|---|
| `set`, times in order | $O(1)$ amortized | one record |
| `get` | $O(\log m)$ | none |
| `history` with $r$ results | $O(\log m + r)$ | $O(r)$ |
| `set`, any order | $O(\log m)$ search plus $O(m)$ worst-case shift | one record |
| `set` and `delete` in the retention store | $O(\log m)$ search plus an append | one record |
| `discard_before` with $k$ keys | $O(k \log m + n)$ worst case | $O(k)$ |

The whole store uses $O(n)$ memory.

**Variants:**

2. **Range of history:** Run two searches. The first counts the times before `start`, and the second counts the times at or before `end`. The answer is the slice between the two counts.
3. **Deletes:** Write a deletion record, which is often called a tombstone. A read that lands on it returns the default. Removing the old records would be wrong, because reads of earlier times still need them.
4. **Retention:** For each key, find the record in force at the horizon and keep it, because reads just after the horizon still need it. Everything older goes away. If the record in force is a deletion, it can go too, since no record gives the same answer.

**Follow-ups:**

1. **Fast current reads:** Compare the query with the last time first. If the query is at or after it, return the last value in $O(1)$ after the hash lookup. If reads move forward in time, a saved position per reader also helps. A C++ version would keep the times in one contiguous array, separate from the values, so that the search touches fewer cache lines.
2. **Many threads:** A lock per key, or per group of keys, keeps writers on different keys apart. A `set` changes two lists, so a reader without a lock could see a time without its value. For lock-free reads with one writer per key, the writer fills a slot first and then publishes the new length with release ordering. The reader loads the length with acquire ordering and searches only that prefix. Growing the array needs care, so use fixed-size blocks that never move. Same-time replacement also changes a published slot, so it needs an atomic value or an extra version number.
3. **History larger than memory:** Write each record to a log for safety and buffer it in memory. Flush the buffer as a file sorted by (key, timestamp), with a small index of the first entry of each block. A read checks the buffer and then the files that can hold the key, and it takes the largest time at or before the query. Background merges keep the number of files small and apply the retention rule. This is the log-structured merge tree design.
4. **Corrected prices:** Store two times per record: the time the price refers to and the time the store learned it. A backtest passes both a market time and a knowledge time. The read ignores every record learned after the knowledge time and then picks the latest market time. A correction adds a record and never overwrites one. Without the second time, the backtest sees the future, which is look-ahead bias.
5. **Several machines:** Partition by a hash of the key, so that one machine holds a whole history and a read touches one machine. Replicate each partition for failures. A very hot key can be split further by time range. Agree on who assigns timestamps, because clocks on different machines disagree.

**Pitfalls:**

- When no record matches, the count is 0, and index `-1` silently returns the newest value in Python. Check for 0 first.
- `bisect_left` in place of `bisect_right` misses a write at exactly the query time.
- Searching a list of `(time, value)` tuples makes ties compare the values. Two separate lists avoid that.
- A `defaultdict` creates an empty history whenever an unknown key is read, so reads alone can grow memory. Use `dict.get`.
- Testing `if value` treats a stored empty string as missing. Test for `None`.
- A retention job that removes everything older than the horizon also removes the value still in force.

**How to say it in the interview:**

1. "I will confirm three rules first: whether times for a key arrive in order, what happens on equal times, and what a miss returns."
2. "The simple version scans all writes on each read, which is linear in the history."
3. "Writes for one key arrive in time order, so I keep a hash map from key to two lists, times and values, and a write is an append."
4. "A read needs the last time at or before the query, so I binary search for the count of times that qualify. If the count is zero I return the default, and otherwise I return the value just before that position."
5. "Writes are constant amortized, reads are logarithmic in that key's history, and memory is linear."
6. "I will test before the first write, exactly on a write, between two writes, after the last one, and two writes at the same time. Then I can handle late writes, deletes or old data that must be freed."
