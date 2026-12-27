# h026: Solution

**Clarifying questions:**
1. Is an attribute written at time 10 with a TTL of 5 still visible at time 15? I assume that it is gone at 15.
2. What do `set` and `update_if_match` return? I assume nothing for `set` and a boolean for the update.
3. What does `get` return for a missing or expired attribute? I assume `None`, and I treat the empty string as a normal value.
4. Does a successful update replace the TTL, or does it keep the old one? I assume that it replaces it, and that the new TTL counts from the update.
5. Can timestamps repeat or go backward? I assume that they can repeat, and that they do not go backward on level 3.

**Brute force:** Keep a list of all successful writes, and replay it to answer any question. With $E$ writes, each read, update or listing costs $O(E)$ time before sorting. This version is hard to get wrong, so the test file uses it as the reference. The real assessment scores only correct output, so a simple scan is enough there.

**Optimal approach:** Each attribute needs only its latest write. The key insight is that one stored write and the current time decide whether the value is alive, so no timer and no old versions are needed.

1. **Storage:** A dictionary maps each parcel id to a dictionary of its attributes. On levels 1 and 2 the inner dictionary holds plain values, and the timestamp is ignored.
2. **Level 3 record:** Each attribute holds `(value, written_at, ttl)`. A write replaces the whole record, so the value and the lifetime cannot get out of step.
3. **One expiry rule:** `is_alive(now)` is true when `ttl == 0` or `now < written_at + ttl`. Reads, listings and updates all use it.
4. **Conditional update:** Read the live value with the same helper that `get` uses, compare it with `expected`, and write only on a match. An expired attribute reads as missing, so the rule about expired attributes needs no extra code.
5. **Listing:** Select the live names with the prefix, sort the names, and build the text `name(value)` last. A listing looks at every attribute of the parcel anyway, so it also deletes the expired ones.

**Why it is optimal:** The claim covers single-attribute calls and the order of a full listing.
- `set`, `get` and `update_if_match` take expected $O(1)$ time apart from reading the strings. Every call does at least constant work, so only the constant can improve.
- Suppose that $m$ attributes are inserted in any order and then listed. The listing sorts the names, so the inserts and the listing together need $\Omega(m \log m)$ name comparisons in the worst case, when names are only compared. This solution puts that cost into the listing.
- The prefix listing is not optimal for many calls on a large parcel. Follow-up 3 improves it.

**Complexity:** Let $F$ be the number of stored attributes of one parcel, $N$ the number in the whole store, $B$ the number of backups and $h$ the number of writes to one attribute. String lengths count as constant.

| Operation | Time |
|---|---|
| `set`, `get`, `update_if_match` | $O(1)$ expected |
| Both listings | $O(F \log F)$, because the code sorts all names of the parcel and then filters |
| `get_at` (practice) | $O(\log h)$ |
| `backup` (practice) | $O(N)$ |
| `restore` (practice) | $O(\log B)$ plus the size of the chosen backup |

The store uses $O(N)$ space, where $N$ includes expired attributes that no listing has removed yet. The history form also keeps one entry for each successful write, and the backup form also keeps every backup. Filtering before the sort would cut a prefix listing with $r$ results to $O(F + r \log r)$.

**Variants:** Level 4 was not reported, so both forms are practice.
- **Read in the past:** All successful writes go through one private method, `_write`. `HistoryParcelStore` extends it to append the record to a log for that attribute. Calls arrive in time order, so the log is sorted, and `get_at` uses binary search for the last write at or before `at`. If that write has expired by `at`, the answer is `None`. The log is separate from the current records, so a listing can drop an expired record without losing history.
- **Backup and restore:** A backup copies the live records. A restore adds the pause between the backup and the restore to every `written_at`, which keeps the remaining lifetime the same. Restoring the old `written_at` would be wrong, because a late restore would bring back attributes that count as expired.

**Follow-ups:**
1. **Old versions on levels 1 and 2:** No. A plain overwrite passes those levels, and level 3 also needs only the latest write. The unused timestamp makes people build a versioned map, which costs time and adds bugs. It is enough to send every write through one method, because a history can then be added there later.
2. **Expired attributes that nobody reads:** Keep a min-heap of `(expiry, parcel, attribute)`, and pop the due entries at the start of each call. Before deleting, check that the stored record still has that same expiry, because a later write may have replaced it. Each write with a TTL then costs $O(\log H)$ for a heap of $H$ entries. A cheaper choice is to check a few random attributes now and then, which leaves some expired data for longer.
3. **Large parcel with many prefix listings:** Keep the names of that parcel in sorted order. Binary search finds the first name with the prefix, and all matches follow it in one block. With a balanced tree, a listing costs $O(\log F + r)$ plus the expired names that it passes, and each new name costs $O(\log F)$. A sorted Python list is simpler, but each insertion can shift $O(F)$ entries.
4. **Many clients:** The compare and the write must be one atomic step. Otherwise two clients can both see the expected value, and both can write. One lock around each public method is correct. Listings need the lock too, because they delete expired attributes. For more parallel work, split the parcels into groups with one lock each. The check that time does not go back then needs its own shared rule, for example one clock per group. In a database, the same step is `UPDATE ... WHERE value = expected` with a check of the affected row count.
5. **The value returns to `A`:** This is called the ABA problem. It does no harm when only the current value matters. It is a problem when the client also relies on nothing having happened in between, for example when `packed` appears again after a return. The fix is a version number that grows with each write. The client sends the version that it read, and the store compares versions.
6. **Timestamps out of order:** First, a listing must stop deleting expired records, because a later call may ask about an earlier time. Next, the order of writes needs a rule. If the latest timestamp should win, `set` compares `written_at` before it replaces a record. If reads at an old time must return the old value, the store needs the log from the history form, with insertion in sorted position.
7. **Plan for 90 minutes:** I read the starter files first, because the tests use only the class that implements the interface. I spend about 10 minutes on level 1, 10 on level 2 and 25 on level 3, and I keep the rest for level 4. I run single tests while I work, and I run everything once per level. If level 3 stays partly broken, I still keep it, because each passing test counts. To prepare, I would build small classes with business rules against a timer, because algorithm puzzles alone are weak practice for this format.

**Pitfalls:**
- `if not value` treats the empty string as missing. Compare with `None`.
- `ttl == 0` means permanent. The check `now < written_at + ttl` alone would make such an attribute expire at once.
- An update that forgets to replace `written_at` lets the new TTL count from the old write.
- A failed update must not create an empty parcel or change the lifetime.
- Sorting the finished strings can give a different order. For example, `a!(1)` sorts before `a(1)`, although the name `a` sorts before `a!`.
- Deleting from a dictionary while looping over it raises an error in Python, so collect the names first.
- The errors for bad arguments and for time going backward are our choice. In the real assessment, follow the given text and do not raise errors that it does not mention.
- In the Go starter code, the methods must be on the implementation struct. Methods on the base struct do not make the tests pass.
- `get_at` calls `bisect_right` with a `key`, which needs Python 3.10 or newer. On an older version, keep a separate list of write times.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "The timestamp has no effect on the first two levels, so I start with a dictionary of dictionaries and a plain overwrite."
2. "The conditional update reads the current value, compares it exactly, and writes only on a match. It returns whether it wrote."
3. "For a listing I sort by name first and format after, so the bracket cannot change the order."
4. "For TTL, each attribute keeps its value, its last write time and its TTL. One `is_alive` check serves reads, listings and updates, and a TTL of 0 means permanent."
5. "An expired attribute reads as missing, so an update on it fails without extra code. A successful update replaces both the value and the lifetime."
6. "I test the exact expiry time, an update at that time, a change to TTL 0, and a failed update that must keep the old lifetime."
