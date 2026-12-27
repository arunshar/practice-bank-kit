# b020: Key-value store that answers queries by time (solution)

**Clarifying questions:**

- Does a read exactly at a write time see that write? I assume yes.
- Do write times rise strictly, and is that promise per key or for the whole store? I assume per key, which also covers the stricter promise.
- What should happen when a write breaks the order? I raise an error, because a silent append would break the binary search.
- What does a read return when there is no value, and can a stored value be an empty string? I return `""`, and I offer a second method that returns `None`.
- Are times integers? I assume integers of any sign.

**Brute force:** Keep an unsorted list of `(time, value)` pairs for each key. A write appends in $O(1)$ amortized time. A read scans all $m$ versions of the key and keeps the latest one that is not after the query time. The read costs $O(m)$ time, which is slow for a key that changes often.

**Optimal approach:** Keep two parallel lists for each key, one with the times and one with the values.

The key insight is that the input is already sorted. Each write to a key has a later time than the one before it, so a plain append keeps the list of times in ascending order. A read can then use binary search with no extra sorting work.

The search counts how many times are less than or equal to the query time. Call this count $c$. The times at positions $0$ to $c-1$ are not after the query, and the rest are later. The answer is therefore the value at position $c-1$. When $c = 0$, the key had no value yet and the read returns `""`.

The loop keeps one invariant. Every entry before `low` is at or before the query time, and every entry from `high` onward is after it. The range shrinks on each step, so the loop ends with `low == high`, and that number is $c$. In Python, `bisect.bisect_right(times, timestamp)` returns the same count.

**Trace of Example 1:** The times are `[10, 20]` and the query is 15.

1. The search starts with `low = 0` and `high = 2`, so `middle = 1`. The time 20 is after 15, so `high` becomes 1.
2. Now `middle = 0`. The time 10 is not after 15, so `low` becomes 1 and the loop ends.
3. The count is 1, and the value at position 0 is `"light"`.

**Why it is optimal:** Consider any read algorithm that learns about the times only by comparing them with the query. A key with $m$ versions has $m + 1$ possible answers, which are "none" and each of the $m$ versions. Each comparison has two outcomes, so $k$ comparisons can separate at most $2^k$ cases. The algorithm needs $2^k \ge m + 1$, so its worst case is at least $\lceil \log_2(m+1) \rceil$ comparisons. The binary search uses at most that many. This bound covers comparison-based reads only. Structures that use the bits of integer times fall outside it. A write needs at least constant time, so the amortized $O(1)$ append cannot be improved by more than a constant factor.

**Complexity:** Let $m$ be the number of versions of one key and $N$ the total number of writes. In this table, $\log m$ is short for $\log(m + 1)$, so a key with one version still costs one step.

| Operation | Time | Extra space |
|---|---|---|
| `set` in the base store | $O(1)$ amortized | $O(1)$ amortized |
| `get`, `find` | $O(\log m)$ | $O(1)$ |
| `set` in `OutOfOrderTimeMap` | $O(\log m)$ search plus $O(m)$ shift | $O(1)$ amortized |
| `delete` in `HistoryTimeMap` | $O(1)$ amortized | $O(1)$ amortized |
| `history` with $r$ results | $O(\log m + r)$ | $O(r)$ |
| `prune` | $O(m)$ | $O(1)$ |

The store holds $O(N)$ versions in total. Dictionary lookups are counted as expected $O(1)$, and the key length is treated as a constant.

**Variants:**

- **Writes in any order:** The same count gives the insert position. If the entry just before that position has the same time, the new value replaces it. Otherwise the pair is inserted there, and later entries move by one place. Inserting an equal time as a second entry would still give correct reads, because the count lands on the newer entry, but the replaced value would waste memory. A write with the latest time shifts nothing, so data that is almost in order stays cheap.
- **Deletes, history and retention:** A delete is stored as a normal version whose value is a marker (`None`). A history range needs two binary searches and one slice. Retention drops a prefix of the list. The follow-ups below explain the details.

**Follow-ups:**

1. **Out-of-order writes and equal times:** I would insert by binary search, as `OutOfOrderTimeMap` does. The search is $O(\log m)$, but shifting a Python list is $O(m)$. If late writes are common and $m$ is large, I would use a balanced tree or a skip list, which gives $O(\log m)$ expected or worst-case writes. Another choice is a small unsorted buffer that is merged into the sorted list from time to time, and reads must then check both. For equal times I need a rule from the caller. I use "the last call wins", and a system with many writers would add a sequence number to break ties.
2. **Stored empty string or missing value:** The return value `""` cannot separate the two cases. I keep `get` as the question states it and add `find`, which returns `None` when there is no value.
3. **Deletes:** I append a delete marker at the delete time. A read that lands on the marker reports that the key is absent, and a read at an earlier time still sees the old value. Removing the old versions would give wrong answers about the past.
4. **Changes between two times:** One search finds the first time that is not before `start`, and another finds the end of the entries that are not after `end`. The slice between them is the answer in time order. This costs $O(\log m + r)$ for $r$ results.
5. **Limiting the history:** I choose a cutoff and drop what no read at or after the cutoff can need. The newest version at or before the cutoff must stay, because it is still the current value at the cutoff. For writes at 10 and 20 with a cutoff of 15, dropping the write at 10 would make a read at 15 return nothing. Reads before the cutoff must fail with an error, because an empty answer would be false. If the version that stays is a delete marker, reads would not need it, because the key is absent either way. The code still keeps it, so that the check for rising times has a last time to compare with. A list prefix costs $O(m)$ to delete, so I would prune in batches. A chunked list, such as one block per day, can drop whole blocks.
6. **Many threads:** The write changes two lists, so a reader could see a new time with no matching value yet. The simplest fix is one lock around both operations. If that lock becomes a bottleneck, I would split the keys over several locks by hash, because operations on different keys do not need each other. The order check and the append must happen under the same lock. Otherwise two writers can both pass the check and then append in the wrong order.
7. **More data than one machine can hold in memory:** I would write each change to a log first for recovery, keep recent writes in a sorted table in memory, and flush it to sorted files on disk. The sort key is `(key, time)`, so a read is a seek to the last entry at or before `(key, t)`. This is the log-structured merge tree design. Across machines I would partition by a hash of the key, so that one key's history stays together, and a very hot key may need a further split by time. Clocks on different machines disagree, so I would let the partition leader assign the times or use a hybrid logical clock.

**Pitfalls:**

- **Index minus one:** When every write is later than the query, the count is 0. In Python, `values[-1]` is the newest value, so a missing check returns a wrong answer with no error.
- **Wrong side of the search:** A search that counts only times strictly before the query (`bisect_left`) misses a write at exactly the query time.
- **Searching pairs:** `bisect_right(pairs, (t, ""))` puts the search before a pair `(t, "x")`, because tuples compare the value next. Separate lists of times avoid this. The `key` argument of `bisect` also works from Python 3.10.
- **Reads that create keys:** `defaultdict(list)[key]` in `get` adds an empty list for each unknown key, so reads alone can grow memory.
- **Copying in the read:** Building `[t for t, _ in pairs]` before the search makes the read $O(m)$ again.
- **Odd time types:** A float NaN compares false with everything and breaks the sorted order. A bool is an integer in Python. The code rejects both.

The search uses a loop, so there is no recursion limit to worry about. The source shows no example, so there was none to check for errors.

**How to say it in the interview:**

1. "I will confirm three rules first. A read at the exact write time sees that write, times rise strictly for each key, and a missing value is an empty string."
2. "The simple version scans all versions of a key, which is linear in the number of versions."
3. "Writes arrive in time order, so appending keeps each key's list sorted, and I can use binary search for reads."
4. "I count the times that are not after the query, and the answer sits just before that position. A count of zero means that there is no value, and I handle it first because index minus one is valid in Python."
5. "Now I will test an unknown key and query times before, on, between and after the writes. Writes cost constant amortized time, reads cost logarithmic time, and storage is linear in the number of writes."
6. "If writes can come late, I insert by binary search instead of appending. For a large history with many late writes, I would move to a balanced tree or a buffer that I merge."

**Time plan:** The reported round had 25 minutes for coding. The source suggests about 20 minutes to implement and 10 minutes to test, which is slightly longer. Aim to finish the base code in about 12 minutes, so that time remains for tests and one follow-up.
