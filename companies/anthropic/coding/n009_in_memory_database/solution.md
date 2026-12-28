# n009: Solution

**Clarifying questions:** An assessment has no interviewer, so look for these answers in the statement and the visible tests.
1. Is a field still visible at exactly `ts + ttl`? The source example says no, but other versions say yes.
2. What do `BACKUP` and `RESTORE` return, and what happens when no backup is old enough? I assume `""` for the first, and `"true"` or `"false"` for the second.
3. Does a successful `COMPARE_AND_SET` clear the lifetime? I assume yes, because it acts like a plain `SET`.
4. Does a missing field return `""` or `None`, and is a scan text or a list of tuples? I read the given signatures first.
5. What does `GET_WHEN` do with an `at_ts` of 0? It gives the current value.

**Brute force:** Keep a list of all commands that change the database, and replay it to answer each question. Let $E$ be the number of such commands. Without restores, one read costs $O(E)$, so $Q$ commands cost $O(Q \cdot E)$. The version is simple and hard to get wrong, so the test file uses it as the reference.

**Optimal approach:** Every value is visible during one time interval. If I store the end of that interval next to the value, then no timer is needed, and each read can decide by itself.

1. **Records:** A dictionary maps each key to a dictionary of its fields. Each field holds `(value, expiry)`, where the expiry is `ts + ttl`, or `None` for a value that stays.
2. **One expiry rule:** The method `_expired` is the only place that compares a time with an expiry. Reads, scans, backups and look-backs all call it. Switching to the other endpoint rule changes one comparison.
3. **Two change methods:** `SET`, `SET_WITH_TTL` and `COMPARE_AND_SET` write through `_write`, and `DELETE` and `COMPARE_AND_DELETE` remove through `_remove`. The compare commands therefore need no storage code of their own. `RESTORE` and the cleanup of expired fields in scans and backups change the dictionaries directly.
4. **Cleanup in scans:** A scan looks at every field of the record anyway, so it also drops the expired ones. This is safe because the clock never goes back.
5. **Backup:** The snapshot stores the lifetime that is left, `expiry - ts`. A restore computes `restore time + time left`. An absolute expiry would be wrong, because after a late restore the field would already be dead.
6. **Look-back:** Each `(key, field)` pair has an append-only log of changes, and a deletion is an entry with the value `None`. Timestamps only grow, so the log is sorted. Binary search finds the last entry at or before `at_ts`, and then the expiry is checked against `at_ts`.
7. **Text at the edge:** The methods return Python values. One function, `_render`, turns them into the result strings, so a version with other return types changes only that function.

The source suggests one structure for everything, which is a list of `(set time, value, expiry)` for each field. That also works, and it makes the look-back version nearly free. It needs an entry for deletions, and memory grows with every write even when no level needs the history. I keep the current value separate and add the log only in the look-back class.

**Why it is optimal:** The claims cover single-field commands, `GET_WHEN` and the output order of scans.
- `SET`, `GET`, `DELETE` and the compare commands take expected $O(1)$ time apart from handling the strings. No method can do better than a constant.
- For `GET_WHEN`, take one field with $h$ writes at distinct times after 0, each with a different value and no expiry. There are $h + 1$ possible answers, counting "nothing yet". An algorithm that only compares `at_ts` with write times is a binary decision tree with at least $h + 1$ leaves. It needs at least $\lceil \log_2(h + 1) \rceil$ comparisons in the worst case, and binary search matches this up to a constant.
- For a scan of $m$ fields that were inserted in any order, the output is a sorted list. If names can only be compared, the inserts and the scan together need $\Omega(m \log m)$ comparisons in the worst case. This solution puts that cost into the scan.
- I do not claim that the full-copy backup is optimal. Follow-up 3 gives a cheaper design.

**Complexity:** Let $F$ be the number of stored fields of one record and $r$ the number of results. Let $N$ be the number of stored fields in the whole database, $B$ the number of backups and $h$ the number of log entries of one field. String lengths count as constant.

| Command | Time |
|---|---|
| `SET`, `SET_WITH_TTL`, `GET`, `DELETE`, compare commands | $O(1)$ expected, and amortized for the log append |
| `SCAN`, `SCAN_BY_PREFIX` | $O(F + r \log r)$ |
| `BACKUP` | $O(N)$ |
| `RESTORE` | $O(\log B)$ plus the size of the chosen snapshot |
| `GET_WHEN` | $O(\log h)$ |

The records use $O(N)$ space, and $N$ includes expired values that no scan or backup has dropped yet. The snapshots use the sum of their sizes. The look-back log uses one entry for each write and each successful removal.

**Variants:**
- **Look-back:** `LookBackDatabase` extends the level 3 class. `_write` and `_remove` end with a call to `_log`, which does nothing in `Database`. The subclass overrides it and appends one entry. An `at_ts` of 0 skips the log and reads the current value.
- **Other expiry rule:** `alive_at_expiry=True` changes `time >= expiry` to `time > expiry` inside `_expired`. Everything else stays the same, including backups. A field at its last moment is saved with 0 milliseconds left, so it is gone at the next command after the restore.
- **Other return types:** The class methods already return `None`, booleans and tuples. A harness of that kind calls them directly.
- **Other command names:** `run_commands` uses a table from the command name to a method and its argument kinds. An alias is one more line in the table.
- **No compare commands:** Leave out two table lines and two methods.

**Follow-ups:**
1. **Preparing for both level 4 versions:** I store an absolute expiry with each value, and I send all changes through two methods. A backup then needs only a loop that computes the time left. A look-back needs one append in each of the two methods. A design that counts lifetimes down, or that scatters dictionary writes over all commands, would need a rewrite.
2. **Both `RESTORE` and `GET_WHEN`:** A restore must enter the history as a normal change at the restore time. For each visible field that is not in the snapshot, log a deletion. For each field in the snapshot, log its value with the new expiry. Then `GET_WHEN` needs no change, and times before the restore still show the old values.
3. **Cheaper backups:** Use copy-on-write for each record. A backup saves its time and references to the field dictionaries, and it marks them as shared. The first later change to a shared dictionary copies it, and that includes the cleanup in a scan. The snapshot can keep absolute expiries together with the backup time, because the time left is `expiry - backup time`. This backup costs time in proportion to the number of records and not the number of fields. A restore still copies the chosen snapshot, because every expiry moves.
4. **Removing unread values:** Keep a min-heap of `(expiry, key, field)`, and pop the entries that are due at the start of each command. Before removing a field, check that it still has the same expiry, because it may have been overwritten. A restore must rebuild the heap. Each write with a lifetime then costs $O(\log H)$ for a heap of $H$ entries. Checking a few random fields now and then uses less memory, but some expired values stay longer.
5. **Large record with many prefix scans:** Keep the field names of that record in sorted order. Binary search finds the first name with the prefix, and all matches follow it in one block. With a balanced tree, a scan costs $O(\log F + r)$ plus the expired names that it passes, and each new field costs $O(\log F)$. A sorted Python list is simpler, but an insertion shifts $O(F)$ entries.
6. **Many threads:** One reentrant lock that all public methods share is correct. It must be reentrant, because `scan` calls `scan_by_prefix`. Even a read needs it, because a read moves the clock and a scan drops expired fields. To allow more parallel work, split the keys into groups with one lock each. A backup then takes all locks in a fixed order, so that it sees one consistent state. The rule that time only grows also needs one shared clock.
7. **Time plan:** The source suggests about 10 minutes for level 1, 10 for level 2, 20 for level 3 and 25 for backup and restore. The last 25 minutes are for the look-back version and for fixes. I would not start level 4 while a level 3 edge case still fails, because the source warns that unfinished level 4 work then earns nothing. I would also learn the debugging panel before the day. The source advises at least two full practice runs of 90 minutes, because the test is about speed and not about hard algorithms. Quick recall of tuple sorting and binary search in Python helps.

**Pitfalls:**
- A snapshot with absolute expiry times passes simple tests and fails when the restore comes late. The source calls this the corner case that most candidates get wrong.
- With a log for each field, "the latest entry that has not expired" is the wrong rule. Take the latest entry first, and then check its expiry. Otherwise an overwritten value comes back when the newer one expires.
- `DELETE` and the compare commands must return `"false"` on an expired field, even when the entry is still in memory.
- A plain `SET` over a value with a lifetime must clear the old expiry.
- Sort by field name before you build the text. The text `a!(1)` sorts before `a(2)`, although the name `a` sorts before `a!`.
- `if not value` treats a stored empty string as missing. Compare with `None` inside the program.
- A restore that puts the stored snapshot itself into use lets later writes change the backup. The second restore then returns wrong data.
- `bisect_left` misses a write or a backup made exactly at `at_ts`. The task needs `bisect_right` minus one.
- Timestamps arrive as strings, and `"10"` sorts before `"9"` as text. Convert them before you compare.
- Removing entries from a dictionary while looping over it raises an error in Python, so collect the names first.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a live version or a later review.
1. "I will first fix the open rules. A field is gone at exactly its write time plus its lifetime, and any later write replaces that lifetime."
2. "I store a dictionary of records, and each field holds its value and its absolute expiry. A read can then decide on its own, and I need no timer."
3. "One helper decides whether a value has expired, and the write and delete commands go through two more helpers. Those commands therefore cannot disagree about how a change is made."
4. "A backup stores the time left and not the end time. A restore adds it to the restore time, so a late restore still works."
5. "For look-backs, each field has a log in time order, with deletions as entries. A read is one binary search and one expiry check."
6. "I test the edges: the exact expiry time, a delete after expiry, two restores of the same backup, and a look-back past an expired overwrite."
