# k012: Solution

The source gives only a title and keywords, so there is no source example to check. The code follows the standard form of the problem and the Assumptions in `question.md`.

**Clarifying questions:**
1. Is a value with lifetime 5 written at time 2 still visible at time 7? I assume that it is gone at 7.
2. What do I return for a missing field, and what is the exact output format of a scan? I assume `None` and a list of `(field, value)` tuples.
3. Can two calls have the same timestamp, and can timestamps go backward? I assume that they can repeat, and that the last call wins.
4. Does `restore` need the exact time of a backup, or the latest one before it? I assume the latest one at or before the given time.
5. Does the prefix apply to field names or to keys? The source keyword is only "scan", so I cover both.

**Brute force:** Keep a list of all calls that change the database, and replay it to answer any question. Let $E$ be the number of such calls. A read at any time costs $O(E)$ without restores, because the replay starts from the beginning. This version is simple and hard to get wrong, so the test file uses it as the reference.

**Optimal approach:** Every value is visible during one time interval. If I store the end of that interval next to the value, then no timer is needed, and a read can decide by itself.

1. **Records:** A dictionary maps each key to a dictionary of its fields. Each field holds `(value, expiry)`, where the expiry is `timestamp + ttl`, or `None` for a value that stays.
2. **One expiry rule:** A value is gone when `expiry <= time`. One helper holds this rule, and reads, scans, backups and historical reads all call it.
3. **Lazy cleanup:** A scan looks at every field of the key anyway, so it also deletes the expired ones. This is safe because the clock never goes back.
4. **Backup:** The snapshot stores the remaining lifetime, `expiry - timestamp`. A restore computes `restore time + remaining`. An absolute expiry would be wrong here, because a late restore would bring back values that have already expired.
5. **History:** Each `(key, field)` pair has an append-only log of `(write time, value, expiry)`. A deletion adds an entry with the value `None`. Calls arrive in time order, so the log is sorted, and `get_when` uses binary search for the last entry at or before `at`. If that entry is deleted or expired, the answer is `None`.

The log is separate from the current records. So a scan can drop an expired value from the records, and `get_when` still finds it in the log.

**Why it is optimal:** The claim here covers single-field calls, `get_when` and the output order of scans.
- `set`, `get` and `delete` take expected $O(1)$ time apart from reading the strings, and no method can do better than a constant.
- For `get_when`, take one field with $h$ writes at distinct times, each with a different value and no expiry. There are $h + 1$ possible answers, counting "nothing yet". An algorithm that only compares `at` with write times is a binary decision tree. It needs at least $\lceil \log_2(h + 1) \rceil$ comparisons in the worst case, and binary search matches this up to a constant.
- For a scan of $m$ fields that were inserted in any order, the sorted output solves the sorting problem. So the inserts and the scan together need $\Omega(m \log m)$ comparisons in the worst case. This solution puts all of that cost into the scan.
- I do not claim that the full-copy backup is optimal. Follow-up 3 gives a cheaper design.

**Complexity:** Let $F$ be the number of stored fields of one key, $r$ the number of results, $K$ the number of keys and $N$ the number of stored fields in the whole database. Let $B$ be the number of backups, and let $h$ be the number of log entries of one field. String lengths count as constant.

| Operation | Time |
|---|---|
| `set`, `set_with_ttl`, `get`, `delete` | $O(1)$ expected, and amortized for the log append |
| `scan`, `scan_by_prefix` | $O(F + r \log r)$ |
| `scan_records` | $O(K)$ to filter the keys, plus sorting the matching keys and scanning each one |
| `backup` | $O(N)$ |
| `restore` | $O(\log B)$ plus the size of the chosen snapshot |
| `get_when` | $O(\log h)$ |

The records use $O(N)$ space, where $N$ includes expired values that no scan or backup has removed yet. Snapshots use the sum of their sizes. The history uses one entry for each write and each successful deletion.

**Variants:**
- **Historical read:** `HistoryDatabase` extends the level 3 class. Each level 3 write calls the private method `_log` as its last step. That method does nothing in `TimedDatabase`, and `HistoryDatabase` overrides it to add one log entry. A rejected write raises an error before that step, so nothing is logged.
- **Scan by key prefix:** `scan_records` filters and sorts the keys, and then runs the normal scan for each key. A key whose fields have all expired is left out.
- **String output:** If the assessment wants a text such as `color(red)`, change only the last line of the scan. Sort by field before you build the text. Sorting the finished strings can give a different order when one field name is the start of another. For example, `a(1)` sorts after `a!(1)`, although `a` sorts before `a!`.

**Follow-ups:**
1. **History at level 4:** In my design the change is one log append in each write method, plus `get_when`. It is easy because each write already computes an absolute expiry and because all writes go through three methods. I could add the log in level 1 at almost no cost. A design that stores only a countdown, or that deletes expired values without a log, would need a rewrite.
2. **Both `restore` and `get_when`:** A restore must appear in the history as a normal change at the restore time. For each visible field that is not in the snapshot, log a deletion. For each field in the snapshot, log its value with the new expiry. Then `get_when` needs no change, and times before the restore still show the old values.
3. **Cheaper backups:** Use copy-on-write for each key. A backup saves the backup time and references to the field dictionaries, and it marks them as shared. The first later change to a shared dictionary copies it, and that includes the cleanup of expired fields in a scan. The snapshot can then hold absolute expiries together with the backup time, because the remaining lifetime is `expiry - backup time`. This backup costs $O(K)$ and not $O(N)$. A restore still copies the chosen snapshot, because every expiry moves to a new time. Two changes together would avoid copying the fields during the restore. The first keeps one time shift for the whole database, so a restore changes the shift and leaves each stored expiry alone. The second marks the dictionaries of the snapshot as shared again. In this design the restore still copies the outer map of keys and marks each key as shared, so it costs $O(K)$ for the $K$ keys in the snapshot.
4. **Removing unread values:** Keep a min-heap of `(expiry, key, field)`, and pop the entries that are due at the start of each call. Before deleting, check that the field still exists with the same expiry, because it may have been overwritten or deleted. A restore must rebuild the heap. Each write with a lifetime costs $O(\log H)$ for a heap of $H$ entries, and $H$ includes entries for overwritten values that are not due yet. Another choice is to check a few random fields now and then, which uses less memory but leaves some expired values for longer.
5. **Out-of-order writes:** The log needs an insertion at the right place. A Python list finds the place in $O(\log h)$ and then shifts $O(h)$ entries, while a balanced tree does both in $O(\log h)$. The current value must come from the entry with the latest time, so a late write may change only the past. Two writes with equal times need a rule, such as a sequence number.
6. **Large record with many prefix scans:** Keep the field names of that key in sorted order. Binary search finds the first name with the prefix, and the matches follow it in one block. With a balanced tree or a skip list, a scan costs $O(\log F + r)$ plus the expired names that it passes. Each new field then costs $O(\log F)$. A sorted Python list is simpler, but an insertion shifts $O(F)$ entries.
7. **Many threads:** One lock around each public method is correct, because even a read moves the clock and a scan deletes expired fields. To allow more parallel work, split keys into groups with one lock each. A backup must then take all locks in a fixed order, so that it sees one consistent state. The rule that time never goes back also needs one shared clock.
8. **Time plan:** I would plan about 10 minutes for level 1, 15 for level 2, 25 for level 3 and 30 for level 4. That leaves 10 minutes for edge cases. This split is my own estimate. I would write the expiry helper as soon as level 3 opens and route each read through it. I would run the tests after each method, because a late failure in an early level costs the most time. The source says that a nearly perfect score is expected, so correct levels matter more than fast code.

**Pitfalls:**
- A snapshot with absolute expiry times passes simple tests and fails when the restore comes late.
- A restore that puts the stored snapshot itself into use lets later writes change the backup. The second restore then returns wrong data.
- `if not value` treats the empty string as missing. Compare with `None`.
- A plain `set` over a value with a lifetime must clear the old expiry.
- `delete` on an expired field must return `False`, even when the entry is still in memory.
- `get_when` must not search further back when the latest entry has expired. An overwritten value never comes back.
- `bisect_left` on the write times misses a write made exactly at `at`. The task needs `bisect_right` minus one.
- Deleting from a dictionary while looping over it raises an error in Python, so collect the names first.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will first fix the open rules. A value is gone exactly at its write time plus its lifetime, and the last call wins when timestamps are equal."
2. "I store records as a dictionary of dictionaries. Each value carries its absolute expiry, so a read can decide on its own and I need no timer."
3. "One helper decides whether a value has expired. Reads, scans and backups all use it, so they cannot disagree."
4. "A backup stores the remaining lifetime and not the end time. A restore adds it to the restore time, so a late restore still works."
5. "For historical reads, each field has a log in time order, with deletions as entries. A read is one binary search, and an expired entry means that there is no value."
6. "I test the edges: the exact expiry time, a value that expired after an overwrite, two restores of the same backup, and calls with equal timestamps."
