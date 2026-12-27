# p098 solution

**Clarifying questions:**

- Is there a `delete`? The source has none.
- What does a read return for a missing key? It returns `""`.
- Can anyone write into an old snapshot? No, snapshots are read-only.
- Are snapshot ids dense integers from 0? Yes.
- Is there one thread or many? Assume one, and discuss locking later.
- Which is more common, writes, reads or snapshots? The answer decides where the cost should go.

**Brute force:** Keep one dictionary and copy it on every `snapshot()`. Every read is then one dictionary lookup. A snapshot costs $O(K)$ time for $K$ keys, and $S$ snapshots use $O(SK)$ space. This breaks the $O(1)$ rule for `snapshot`.

**Optimal approach:** Do not copy anything. Let `snapshot()` only add one to a counter. Each key keeps its own history as two parallel lists: ids in increasing order, and the values.

- A write is stamped with the current counter. That number is the id of the first snapshot that will see the write.
- If the newest entry already has this stamp, no snapshot has seen it, so overwrite it in place. Otherwise append a new entry.
- `get` returns the last value in the list.
- `get_snapshot(snap_id, key)` needs the last entry whose stamp is at most `snap_id`. The stamps are sorted, so binary search finds it with `bisect_right`.

The key insight is that a snapshot is just a number. A key that did not change between two snapshots costs nothing for the second one.

**Why it is optimal:** `put`, `get` and `snapshot` do a constant number of dictionary and list steps. No method can do less than constant work, apart from reading the key itself. `put` is amortized and `get` is expected time, because of list growth and hashing. For `get_snapshot`, take a method that may only compare ids. There are $U+1$ possible answers ($U$ versions, or nothing). Each comparison has at most three outcomes, so it needs at least $\log_3(U+1)$ comparisons in the worst case. That is $\Omega(\log U)$. This bound covers comparison methods only. Integer structures such as a y-fast trie can beat it, and they are not worth their complexity here.

**Complexity:** Let $L \le 100$ be the key length, which hashing and checking cost.

| Method | Time | Note |
|---|---|---|
| `put` | $O(L)$ amortized | the value check adds at most 100 steps |
| `get` | $O(L)$ expected | one lookup |
| `snapshot` | $O(1)$ | one counter |
| `get_snapshot` | $O(L + \log U)$ expected | binary search |

Space is proportional to the number of versions, which is at most the number of `put` calls.

**Variants:**

- **Delete:** Record `""` as a new version. A real value is never empty, so the marker cannot be confused with data. Reads need no change. Time stays the same.
- **Release old snapshots:** Remember the oldest readable id $f$. For each key, keep the entry that snapshot $f$ reads and every newer one, and drop the rest. One call costs $O(K \log U + D)$, where $D$ is the total length of the lists that shift. $D$ is at most the number of stored versions. When releases are frequent, clean each key lazily on its next write, or use a deque or a start index.

**Follow-ups:**

1. **Why not copy?** A copy costs $O(K)$ time and space each time, even when one key changed. Take $5 \times 10^4$ puts of new keys followed by $5 \times 10^4$ snapshots. The copies then hold $2.5 \times 10^9$ entries in total. Version lists hold at most one entry per `put`.
2. **Many threads:** Start with one lock around all four methods. Then consider a reader and writer lock. `snapshot` must be ordered against every `put`, so per-key locks alone are not enough. One design lets writers hold a shared lock plus a per-key lock, and lets `snapshot` take the exclusive lock while it bumps the counter. A finished snapshot never changes, but reading it while a list is being edited still needs care, mainly with release.
3. **What to free:** A version can go when no retained snapshot and not the live state reads it. If callers release snapshots from the oldest end, variant 2 is enough. If they release any snapshot, a version is dead when no retained id falls between its stamp and the next stamp. Reference counts or a periodic sweep can find those.
4. **List a whole snapshot:** Run `get_snapshot` for every key, which costs $O(K \log U)$. If this is common, keep periodic full checkpoints plus a change log, and replay from the nearest checkpoint.
5. **Branching:** One sorted list per key is no longer enough, because history becomes a tree. Use a persistent map, for example a hash array mapped trie with path copying. A branch then copies one root pointer, and a write copies one path.
6. **Service design:** Partition keys by hash, and keep the version lists on each shard. Replicate each shard through a consensus log. A snapshot needs one consistent cut across shards. A central sequencer or hybrid logical clocks can give each write a timestamp, and a snapshot becomes a timestamp. A read at time $t$ must wait until the shard knows that no earlier write can still arrive. Persist with a write-ahead log and periodic checkpoints, and collect old versions below the oldest snapshot still in use. This is multi-version concurrency control.

**Pitfalls:**

- Copying the dictionary in `snapshot()`.
- Using `bisect_left` and then taking the entry before it. That misses a write stamped exactly `snap_id`.
- Returning the first value of a key to a snapshot that is older than the key. Position 0 means "not set".
- Letting `snap_id = -1` through. Validate the id explicitly.
- Appending on every `put`. It is still correct if you search with `bisect_right`, but memory grows without need.
- Returning the id after the increment, so the first snapshot gets 1.

**How to say it in the interview:**

1. "I will restate the four methods and confirm that snapshots are read-only."
2. "Copying the map is the simple answer, but it costs one entry per key on every snapshot."
3. "A snapshot can be only a counter. Each key keeps a sorted history of stamped values."
4. "A write overwrites the newest entry if no snapshot has seen it, and appends otherwise."
5. "An old read is a binary search for the last stamp that is at most the snapshot id." Then code it.
6. "I will trace example 1, give the costs, and discuss memory cleanup and threads."

**Note on the source:** The page carries LLM and retrieval tags and a system design label, but its content is this class. All three source examples agree with the code.
