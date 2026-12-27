# e005 solution: Timestamped key-value store with delete and restore

The source gave only a short summary. The rules here follow the Assumptions in `question.md`.

**Clarifying questions:**

- Do changes arrive in time order, and can two calls share a timestamp?
- Does a read at the exact time of a change see that change?
- Does a restore replace the present only, or does it also erase the history after the target time?
- Can a restore aim at any past time, or only at saved backup times?
- What should `get` return for an absent key, and what should `delete` return?
- Can values expire? If so, does a restored value get its remaining lifetime back?

**Brute force:** Save a full copy of the dictionary after every change. A read finds the latest copy at or before its time. A restore adds one more copy. With $K$ keys and $C$ changes, each change costs $O(K)$ time and the memory is $O(CK)$. This is correct, but $10^5$ changes on $10^5$ keys would store about $10^{10}$ entries.

**Optimal approach:** Keep a separate history for each key, and never erase from it. A history has two parallel lists, one with change times and one with values. The value `None` marks an absence, which is often called a tombstone.

- **Set:** Append the time and value. Changes arrive in time order, so the list stays sorted without extra work. A call at the same time as the last entry overwrites that entry.
- **Get:** Use `bisect_right` to count the entries at or before the query time. If the count is $c$, the answer is at index $c - 1$. If the count is 0, the key did not exist yet.
- **Delete:** Append `None`. Removing the list would break reads about earlier times.
- **Restore:** Look up each key at `restore_to`, and append that old value at the restore time when it differs from the current value.

The key insight is that a restore is only a group of ordinary writes. It copies old values forward and leaves the past alone. A second restore can then aim at any time, including a time produced by the first restore, and no special case is needed.

**Why it is optimal:** Take a read that finds its place only by comparing the query time with stored times. A key with $n$ different values has $n + 1$ possible answers, because "not yet written" also counts. A decision tree with yes or no comparisons needs depth at least $\lceil \log_2(n + 1) \rceil$ to separate them, so binary search is within a constant factor of the best. A set must store its data, so constant time is also the best up to a constant factor. The restore is not optimal in general. It visits all $K$ keys, and variant 2 shows a restore that does not depend on $K$ but makes some reads slower.

**Complexity:** Let $n$ be the length of one key's history, $K$ the number of keys ever seen, and $C$ the number of set and delete calls. Strings are at most 100 characters, so hashing them counts as constant.

| Operation | Time |
|---|---|
| `set` | $O(1)$ expected and amortized |
| `get` | $O(\log n)$ expected |
| `delete` | $O(\log n)$ expected |
| `restore` | $O(K \log n)$, where $n$ is the longest history |

The space is $O(C + D)$, where $D$ is the total number of entries that restores add. One restore adds at most one entry per key.

**Variants:**

1. **Bank account story:** `BankLedger` keeps the record times, the amounts and the balance after each record, all sorted by time. A late record goes in at its position, and every balance after it grows by the amount. An insert costs $O(n)$ in the worst case, and it is constant plus one search when the record is the newest. A balance query is one binary search, so it costs $O(\log n)$. A range of $r$ records costs $O(\log n + r)$. If late records are common, a balanced tree that stores subtree sums makes both the insert and the balance query $O(\log n)$. If all calls are known in advance, a Fenwick tree over the sorted times is shorter to write. The final reported part was cut off, so ask about it and do not guess.
2. **Any arrival order with restore:** Copying values at restore time fails here, because a late write can change what the copy should have been. `BackfillStore` therefore stores the restore itself in one shared sorted list, with its time and its target. Each event also has a call number that breaks ties.
   - A read at time $t$ finds the key's last event and the last restore at or before $t$. If the key's event is newer, that event is the answer. If the restore is newer, the read sets $t$ to the restore's target and repeats.
   - Every stored restore goes strictly back in time, so the loop ends. A restore to its own time changes nothing and is not stored.
   - Let $R$ be the number of stored restores, and let $h$ be the number of restores that one read follows. A read costs $O((h + 1)(\log n + \log R))$, and $h \le R$. A set or delete costs $O(n)$ in the worst case because of the list insert. A restore costs $O(R)$ in the worst case and $O(\log R)$ when it is the newest, and neither cost depends on $K$.

**Follow-ups:**

1. **Restore with millions of keys:** Store the restore as one record, as in variant 2. The work moves from the restore to the reads that need it. This is a good trade when restores touch many keys and few of those keys are read later. Copying is better when restores are rare and reads must have a steady cost.
2. **Limit on the read cost:** One option is a persistent map, which is a search tree or trie where each write copies only the path from the root to the changed entry. The store keeps a sorted list of (time, root). A write in time order costs $O(\log K)$ time and new memory. A restore finds the old root and appends it again, which copies no entries. A read finds the root by time and then the key, so it costs $O(\log C' + \log K)$ for $C'$ stored roots, and restore chains do not matter. This design needs changes to arrive in time order.
3. **Expiry:** Store an expiry time next to each value, and treat the value as absent when the query time has reached it. A version that has expired must still hide the older versions. For a restore, agree on one rule first. One rule keeps the original expiry time. The other gives back the lifetime that was left at `restore_to`, so the new expiry is the restore time plus that remainder. The second rule is common in assessments of this type, and it needs copying or an extra time shift in the lazy design.
4. **Growing history:** Agree on a retention cutoff, and reject reads and restore targets before it. For each key, keep the last entry at or before the cutoff, because it still answers a read at the cutoff. Entries in front of it can go. If that last entry is a deletion, it can go too. When nothing is left, remove the key from the dictionary, because `restore` expects at least one entry per key. This is valid for the copying store, because its histories already contain the restored values. The lazy store must first resolve any restore whose target is before the cutoff.
5. **Threads:** Start with one lock around each operation. A restore must look like one step, so readers must not see half of the keys restored. With one lock per group of keys, a restore takes all of them in a fixed order. With persistent roots, a reader takes the current list of roots and then needs no lock, while writers still take turns.
6. **Crash safety:** Append each change call to a write-ahead log and flush it before the reply. A restore needs only one log line with its two times. On startup, load the last checkpoint and replay the log after it. The replay is deterministic, because the timestamps are part of the calls.
7. **Undo a restore:** Restore again, and aim at a time just before the first restore. This works because the history was never erased. With integer times, a change made at the same timestamp as the restore but before it cannot be reached this way. A finer target, such as a call number, would fix that.

**Pitfalls:**

- Deleting the key's list on `delete` loses the past, and a restore can no longer bring the key back.
- Truncating each history at `restore_to` also loses the past. Reads between the two times then give wrong answers.
- `bisect_left` on the read path misses a change at exactly the query time.
- Index $c - 1$ becomes $-1$ when the count is 0, and Python then returns the newest value without an error.
- A restore must also remove keys that were created after the target. Copying only the keys that existed then leaves the new ones alive.
- A test such as `if not value` treats the empty string as absent. Compare with `None`.
- The clock should move only after all checks pass, or a rejected call would block later valid calls.
- A recursive read in the lazy design can exceed Python's recursion limit on a long chain, so the code uses a loop.

**How to say it in the interview:**

1. "I will fix the rules first: a read at the change time sees the change, later calls win ties, and a restore keeps the old history readable."
2. "The simple version saves a full copy after every change. It is correct, and I will use it as the check in my tests, but it uses too much memory."
3. "I will keep a sorted history per key. A set appends, a delete appends an absence marker, and a get does a binary search."
4. "A restore reads every key at the target time and writes that value at the new time. The past stays as it was, so restores can be chained or undone."
5. "Now I will trace a read before the first write, a tie, a key created after the target, and a restore to a time made by another restore."
6. "Reads are logarithmic and a restore is linear in the number of keys. If restores must be cheap or data can arrive late, I store the restore as one record and let reads follow it."
