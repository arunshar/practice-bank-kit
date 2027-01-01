# Solution x009: In-memory file system with versions

**Clarifying questions:**

- Does a version number belong to one file or to the whole system? I assume one file, and I offer whole-system snapshots as an extension.
- What happens to old versions after a delete? I keep them readable, and the delete gets a version number of its own.
- If a deleted path is created again, do the numbers start over? I let them continue, so an old number never changes its meaning.
- Does `create` overwrite, and does `update` create? I assume no for both.
- Do folders matter, or is a path only a name? I start with names and add folders as an extension.
- How large are the files, and are there more reads or more writes? The answer decides whether I store full copies or differences.

**Brute force:** Copy the whole system after every change and keep all the copies. Reading an old state is then a lookup in the right copy. With $F$ files, each change copies $F$ dictionary entries, so $n$ changes cost $O(nF)$ time and space even when the text itself is shared. A per-file version number also needs a separate map from (path, version) to the right copy.

**Optimal approach:** Keep a dictionary from each path to a list of its versions. Every change adds one record to the end of one list, and no record is ever changed.

The key insight is that a change touches only one file, so only that file needs a new record. A deletion is also a record. Its content is `None`, and such a marker is often called a tombstone. The file exists now exactly when its last record has real content.

- `create` checks that the last record is absent or a tombstone, and then adds a record.
- `update` and `delete` check that the last record has content, and then add a record.
- `read` takes the last record, or the record at index `version - 1` after a range check.
- `history` walks through the list.

One helper adds every record. All checks run before it, so a failed call changes nothing.

**Why it is optimal:** The time argument uses a `read` of an existing path with $L$ characters. Suppose a method skips some character inside a name. Change that character so that the new path was never used. The method gives the same answer as before, but the right answer is now an error. A correct method therefore reads every name character, which takes $\Omega(L)$ time when the names make up most of the path. The solution does expected $O(L)$ work, so it matches this bound. The space argument uses the fact that every old version must stay readable. If the $n$ contents are arbitrary texts of $k$ bits each, there are $2^{nk}$ possible histories, and reads can tell all of them apart. Any correct system therefore needs at least $nk$ bits for some history. The solution stores each content once, so it matches this bound up to a constant factor and the bookkeeping per version.

**Complexity:** Let $L$ be the path length and $V$ the number of versions of the file.

| Operation | Expected time |
|---|---|
| `create`, `read`, `update`, `delete` | $O(L)$ |
| `history` | $O(L + V)$ |

The word "expected" is there because Python dictionaries use hashing, and appending to a list is constant time on average over many calls. These times leave out copying the content, because Python strings cannot change and the store keeps a reference. A language that copies the text adds the content length to each call. Space is the total size of the stored paths and contents, plus one record per version.

**Variants:**

1. **Snapshots:** The system counts all changes, and each record stores the count at its creation. `snapshot()` only saves the present count, so it takes $O(1)$ time on average and copies no file. `read_at` needs the last record whose count is not above the saved one. The counts in a list only increase, so a binary search finds it in $O(\log V)$ steps after the path lookup. `list_at` runs that search for each of the $F$ known paths and sorts the result. This is the idea behind the public snapshot array problem.
2. **Append:** The simple form builds the full new text, so it costs $O(C)$ for a file of $C$ characters. Many small appends then store quadratic text in total. If appends are common, each record can hold only the new piece and a link to the record before it. A read then has to join the pieces.
3. **Restore:** Read the old version and add it as a new one. The later versions stay, so the history remains honest and a restore can itself be undone. The text is shared, so this takes expected $O(L)$ time.
4. **Guarded update:** Compare the latest number with the expected one, and only then add the record. This stops a lost update, where two users read version 3 and the second write silently replaces the first one.
5. **Folders:** Keep a second structure that is a tree of the existing files only. `create` walks down and adds missing folders, and `delete` walks back up and removes empty ones. Both take expected $O(L)$ time. A conflict is visible on the walk, either as a file above the path or as a folder at the path. `list_folder` sorts the $k$ names it finds. The version lists stay in the flat dictionary, so old versions survive when a folder disappears.

**Follow-ups:**

1. **Restart or crash:** I would write each change to a log file on disk before I confirm the call. This is called a write-ahead log. A record holds a sequence number, the path, the action, the content and a checksum. After a crash, the system replays the log, and it stops at a last record that is cut off. From time to time I would save the full state, so recovery loads it and replays only later records. Flushing after each call is the safest choice and also the slowest. Flushing a group of calls together raises throughput and adds a little delay to each call.
2. **Many threads or clients:** The check and the append must happen as one step, so I would start with one lock around each write. Locks per path allow parallel writes to different files. Snapshots need more care, because the global change count must match the order in which records become visible. The simple safe choice is one short lock around taking the count and adding the record. Old records never change, so readers of old versions need little coordination. Clients over a network should send the version they read, which is the guarded update.
3. **Too many old versions:** I would agree on a retention rule, such as the last 100 versions or the last 30 days. A background job removes older records, but it always keeps the latest record of every file that exists now and every record that a saved snapshot still needs. If records are removed from the front of a list, the code must store the first remaining number, because index `version - 1` would then be wrong. A tombstone can go only when nobody may ask for that path's history.
4. **Large files with small changes:** I would split a file into chunks, name each chunk by a hash of its bytes, and store equal chunks once. A version is then a list of chunk names. An alternative stores only the differences and a full copy every so many versions. The full copies limit how many differences a read has to apply.
5. **More than one machine:** I would hash the path to choose a partition, so all versions of a file live together and its numbers are easy to assign in order. Each partition has a leader and copies on other machines. Large contents go to object storage, and the partition keeps only the metadata. Two operations become harder. A folder listing needs its own index, and a snapshot of the whole system needs one common order or timestamp across partitions.
6. **Before production:** I would add access checks, size limits and quotas per user. I would record the author and the time of each version. I would measure latency, error rates, memory and log size, and set alerts on them. Retries need a request id, because a repeated `update` would otherwise add a second version. I would also test recovery by stopping the process in the middle of writes.

**Pitfalls:**

- A version of 0 or -1 reads from the end of a Python list without an error. Check the range first.
- `True` counts as 1 in Python, so `read(path, True)` would return version 1 unless the type is checked.
- The empty string is false in Python. A test such as `if not content` treats an empty file as a deleted one. Compare with `None`.
- Removing the path from the dictionary on `delete` also loses its history.
- Restarting the numbers after a delete makes one number mean two different contents.
- A snapshot that copies the dictionary of lists by reference also shows later changes, because the lists are shared.
- In the binary search, a change with a count equal to the snapshot's count belongs to the snapshot.
- In the folder variant, `/ab` is not inside `/a`. Compare whole names and not text prefixes.

**How to say it in the interview:**

1. "I will first agree on the contract. Versions belong to one file, a delete is a version too, and old versions stay readable."
2. "I could copy everything after each change, but a change touches one file. So I will keep a list of versions per path and only add to it."
3. "A delete adds a marker, so the history survives. The file exists if its last record has content."
4. "I will write one helper that checks the path and one that adds a record. The four operations are then a few lines each."
5. "Reads and writes cost time in the path length, whatever the number of versions. I will test an empty file, version 0, a read after a delete, and a create after a delete."
6. "For a real system, I would add a log on disk first. Then I would add a version check on updates, a retention rule and partitions by path. Which of these matters most for your use?"
